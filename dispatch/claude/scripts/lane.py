#!/usr/bin/env python3
"""lane.py - the mechanical half of /dispatch:codex, /dispatch:omp, /dispatch:agy and /dispatch:claude.

The same file ships in every executor skill (dispatch/sync-engine.sh keeps the copies identical). Everything that
depends on the agent running in a lane lives in the EXECUTORS table; a lane's executor is read from the
agent herdr reports in its worktree, else from the bookkeeping.

Every subcommand prints exactly one JSON object and never raises. Inside a dispatched lane (DISPATCH_LANE set)
only `list` and a read-only `forge` run.
Exit code: 0 = done, 1 = refused or failed (see "error"), 2 = usage.

  plan [<change> ...] [--executor E] [--strict]
                                which changes can be dispatched, and under which names (read-only)
  create <change> --executor E         worktree + lane branch; an uncommitted change becomes its first commit
  launch <change> --executor E [--strict] [--reviewed-config]
                                start the executor in the lane's pane; report ready / dialog / exited
  prompt <change> --goal|--plain|--continue|--resume|--correct TEXT
                                send one prompt, after checking identity and that no dialog is parked
  list [--table] [--no-remote]  overview of every lane, derived from git + herdr + openspec
  note <change> escalate REASON | clear | review-url URL
  record-verify <change>        write verify.md from a JSON report on stdin and commit it
  publish <change> --title T [--body-file F] [--ready] [--no-pr] [--via gh|glab|handoff] [--ack-remote]
                                push the lane branch, then open the review request (PR / MR) with the
                                tool that matches the remote, or hand the pieces over when it cannot
  forge [--set gh|glab|handoff|none [--tool NAME]] [--forget]
                                which tool opens review requests for this remote's host; remembered per host

Work state lives only in OpenSpec (tasks.md). The bookkeeping file holds what cannot
be derived (session id, posture, PR base, nudges, escalations, publish attempts) and is
disposable: delete it and `list` still reports every lane's progress correctly.

Standard library only.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shlex
import sqlite3
import subprocess
import sys
import tempfile
import time
import unicodedata

LANE_BRANCH_PREFIX = "change/"
AGENT_NAME_MAX = 32
START_TIMEOUT_MS = 120000
SETTLE_S = 90
START_REFUSED = "agent_start_input_failed"  # herdr typed nothing: the pane was not reading a long line yet
MAX_PUBLISH_ATTEMPTS = 3
LANE_MARK = "DISPATCH_LANE"  # set in a claude lane's environment; the engine refuses to act from inside a lane

# {skill} is how the executor names the OpenSpec apply skill (EXECUTORS[...]["skill"]).
GOAL_TEXT = (
    "Apply the OpenSpec change {c} by using {skill}. "
    "Work only inside this directory; never cd to another checkout and never touch files outside it. "
    "After completing each task: tick it in openspec/changes/{c}/tasks.md, then make one git commit "
    "(Conventional Commits) containing that task's files plus the tasks.md tick. "
    "Stage only the paths that belong to the task; never use git add -A. "
    "Do not amend or rebase commits you already made. "
    "If reality contradicts the plan, record the deviation in the commit message body instead of silently redesigning. "
    "Never push, never merge, never open a pull request: committing is where your job ends. "
    "You are done when every task is ticked and git status is clean."
)
CONTINUE_TEXT = (
    "Continue applying the OpenSpec change {c} with {skill}: pick up at the first "
    "unticked task in openspec/changes/{c}/tasks.md. Same rules as before: one commit per task, "
    "never push, never merge, never open a pull request."
)
CORRECT_TEXT = (
    "Verification failed for the OpenSpec change {c}: {detail} "
    "Fix it, keep tasks.md accurate (untick a task that is not actually done), commit, "
    "and stop when git status is clean. Never push."
)


# ---------- plumbing ----------

def run(cmd, cwd=None, timeout=90, stdin=None):
    try:
        p = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except FileNotFoundError:
        return 127, "", "{}: not found".format(cmd[0])
    except subprocess.TimeoutExpired:
        return 124, "", "{}: timed out after {}s".format(cmd[0], timeout)


def jrun(cmd, cwd=None, timeout=90):
    rc, out, _ = run(cmd, cwd=cwd, timeout=timeout)
    try:
        return rc, json.loads(out)
    except ValueError:
        return rc, None


def real(path):
    return os.path.realpath(path) if path else path


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def emit(obj, code=0):
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    sys.exit(code)


def fail(msg, **extra):
    out = {"ok": False, "error": msg}
    out.update(extra)
    emit(out, 1)


def git(args, cwd, timeout=90):
    # A lane's files are read here, outside its sandbox: never let a repository config start a program.
    return run(["git", "-c", "core.fsmonitor=false"] + args, cwd=cwd, timeout=timeout)


def git_out(args, cwd):
    rc, out, _ = git(args, cwd)
    return out.strip() if rc == 0 else ""


# ---------- repository ----------

def main_root():
    """Main checkout of the repository family the cwd belongs to (works from a lane too)."""
    rc, out, _ = git(["rev-parse", "--path-format=absolute", "--git-common-dir"], os.getcwd())
    if rc != 0:
        fail("not inside a git repository")
    common = real(out.strip())
    if os.path.basename(common) != ".git":
        fail("unsupported repository layout (bare or non-standard git dir): " + common)
    return os.path.dirname(common)


def in_main_checkout():
    a = git_out(["rev-parse", "--path-format=absolute", "--git-dir"], os.getcwd())
    b = git_out(["rev-parse", "--path-format=absolute", "--git-common-dir"], os.getcwd())
    return bool(a) and real(a) == real(b)


def lanes_dir(root):
    return root + ".lanes"


def bookkeeping_path(root):
    rid = "{}-{}".format(os.path.basename(root), hashlib.sha1(root.encode()).hexdigest()[:8])
    return os.path.join(os.path.expanduser("~/.claude/dispatch"), rid, "bookkeeping.json")


def book_load(root):
    try:
        with open(bookkeeping_path(root)) as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def book_update(root, change, **fields):
    data = book_load(root)
    lane = data.setdefault("lanes", {}).setdefault(change, {})
    for k, v in fields.items():
        if v is None:
            lane.pop(k, None)
        else:
            lane[k] = v
    path = bookkeeping_path(root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
    with os.fdopen(fd, "w") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
    return lane


# ---------- discovery: git + herdr + openspec ----------

def git_worktrees(root):
    out = git_out(["worktree", "list", "--porcelain"], root)
    items, cur = [], {}
    for line in out.splitlines() + [""]:
        if line.startswith("worktree "):
            cur = {"path": line[9:]}
        elif line.startswith("branch refs/heads/"):
            cur["branch"] = line[18:]
        elif not line and cur:
            items.append(cur)
            cur = {}
    return items


def find_lanes(root):
    """Linked worktrees on change/* whose directory name is a change that exists inside them."""
    lanes = []
    for wt in git_worktrees(root):
        path, branch = wt.get("path", ""), wt.get("branch", "")
        if real(path) == real(root) or not branch.startswith(LANE_BRANCH_PREFIX):
            continue
        change = os.path.basename(path)
        if os.path.isdir(os.path.join(path, "openspec", "changes", change)):
            lanes.append({"change": change, "branch": branch, "worktree": path})
    return lanes


def find_lane(root, change):
    for lane in find_lanes(root):
        if lane["change"] == change:
            return lane
    return None


def herdr_agents():
    rc, data = jrun(["herdr", "agent", "list"])
    if rc != 0 or not data:
        return None
    return (data.get("result") or {}).get("agents") or []


def agents_in(agents, worktree):
    target = real(worktree)
    return [a for a in (agents or []) if real(a.get("cwd")) == target or real(a.get("foreground_cwd")) == target]


def agent_ref(agent):
    return agent.get("name") or agent.get("pane_id")


def lane_pane(root, worktree):
    """Workspace and pane herdr opened for this worktree."""
    rc, data = jrun(["herdr", "worktree", "list", "--cwd", root])
    ws = None
    for wt in ((data or {}).get("result") or {}).get("worktrees") or []:
        if real(wt.get("path")) == real(worktree):
            ws = wt.get("open_workspace_id")
    if not ws:
        return None, None
    rc, data = jrun(["herdr", "pane", "list", "--workspace", ws])
    for pane in ((data or {}).get("result") or {}).get("panes") or []:
        if real(pane.get("cwd")) == real(worktree):
            return ws, pane.get("pane_id")
    return ws, None


def apply_status(cwd, change):
    """The change's apply status, or {"error": why} when it could not be read: that says nothing about the work."""
    rc, out, err = run(["openspec", "instructions", "apply", "--change", change, "--json"], cwd=cwd)
    try:
        data = json.loads(out)
    except ValueError:
        data = None
    if rc != 0 or not isinstance(data, dict) or not data.get("state"):
        told = data.get("status") if isinstance(data, dict) else None
        told = [m.get("message") for m in told if isinstance(m, dict)] if isinstance(told, list) else []
        why = next((m.strip() for m in told if isinstance(m, str) and m.strip()), None) or err.strip() or (
            "openspec exited with {}".format(rc) if rc else "openspec printed no apply status")
        return {"error": why.splitlines()[0][:300]}
    return {
        "state": data.get("state"),
        "progress": data.get("progress") or {},
        "missing": data.get("missingArtifacts") or [],
        "tasks": data.get("tasks") or [],
    }


def lane_commits(worktree):
    """Commits on the lane that no non-lane branch has."""
    refs = git_out(["for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes"], worktree).splitlines()
    others = [r for r in refs if "/" + LANE_BRANCH_PREFIX not in r + "/" and not r.endswith("/HEAD")]
    out = git_out(["rev-list", "--count", "HEAD", "--not"] + others, worktree)
    return int(out) if out.isdigit() else 0


def lane_touched(worktree):
    """Paths changed by the lane's own commits or present but uncommitted in its worktree, ignored ones included."""
    refs = git_out(["for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes"], worktree).splitlines()
    others = [r for r in refs if "/" + LANE_BRANCH_PREFIX not in r + "/" and not r.endswith("/HEAD")]
    paths = git_out(["log", "--name-only", "--format=", "HEAD", "--not"] + others, worktree).splitlines()
    for extra in (["--untracked-files=all"], ["--untracked-files=normal", "--ignored=matching"]):
        paths += [ln[3:].split(" -> ")[-1] for ln in git_out(["status", "--porcelain"] + extra,
                                                             worktree).splitlines() if len(ln) > 3]
    return sorted({p.strip('"') for p in paths if p.strip()})


def project_config_hits(paths, names, exempt=()):
    """The paths that are, or lie under, one of `names` but under none of `exempt`; compared case-insensitively
    (an executor finds .Claude on a case-insensitive disk)."""
    def under(p, n):
        return p == n or p.startswith(n + "/")
    hits = []
    for path in paths:
        p = path.lower().rstrip("/")
        if any(under(p, n.lower()) for n in names) and not any(under(p, e.lower()) for e in exempt):
            hits.append(path)
    return hits


ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text):
    return ANSI.sub("", text or "")


def read_pane(target, ansi=False):
    """The visible screen; with colour codes when an executor tells typed text from a dimmed hint by them."""
    extra = ["--ansi"] if ansi else []
    rc, out, _ = run(["herdr", "agent", "read", target, "--source", "visible"] + extra)
    if rc != 0 or out.lstrip().startswith('{"error"'):
        rc, out, _ = run(["herdr", "pane", "read", target, "--source", "visible"] + extra)
    return out if rc == 0 else ""


def screen_of(ex, target):
    """The screen as the executor's pane_state reads it."""
    return read_pane(target, ansi=bool(ex.get("pane_ansi")))


def pane_tail(text, n=24):
    return "\n".join([ln.rstrip() for ln in strip_ansi(text).splitlines() if ln.strip()][-n:])


def first_line(cmd, cwd=None):
    rc, out, _ = run(cmd, cwd=cwd, timeout=30)
    lines = out.strip().splitlines() if rc == 0 else []
    return lines[0] if lines else None


# ---------- executors ----------

def codex_goal_probe(session):
    """Authoritative codex goal state. <CODEX_HOME>/sqlite/goals_1.sqlite is an empty decoy; not used."""
    if not session:
        return {"probe": "unavailable", "reason": "no session id yet"}
    db = os.path.join(os.path.expanduser(os.environ.get("CODEX_HOME", "~/.codex")), "goals_1.sqlite")
    if not os.path.isfile(db):
        return {"probe": "unavailable", "reason": "goal database not found"}
    try:
        conn = sqlite3.connect("file:{}?mode=ro".format(db), uri=True, timeout=2)
        try:
            row = conn.execute(
                "SELECT status, tokens_used, time_used_seconds FROM thread_goals WHERE thread_id = ?",
                (session,)).fetchone()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return {"probe": "unavailable", "reason": str(exc)}
    if row is None:
        return {"probe": "unavailable", "reason": "no goal recorded for this session"}
    return {"probe": "ok", "goal_status": row[0], "tokens_used": row[1], "time_used_seconds": row[2]}


def codex_pane_state(text):
    """ready = composer visible and no parked list. Conservative: when unsure, not ready."""
    tail = [ln for ln in text.splitlines() if ln.strip()][-14:]
    parked = any(re.match(r"^\s*›\s*\d+\.\s", ln) for ln in tail)
    composer = any(re.match(r"^\s*›(?!\s*\d+\.\s)", ln) for ln in tail)
    shell = bool(tail) and not composer and not parked and "OpenAI Codex" not in "\n".join(tail[-6:])
    if parked:
        return "dialog"
    # The composer stays visible while a turn runs, so its presence alone does not mean idle.
    if any("esc to interrupt" in ln for ln in tail):
        return "working"
    if composer:
        return "ready"
    return "exited" if shell else "unknown"


def codex_launch_flags(strict, common_git_dir, policy_file, goal_text):
    flags = ["--no-alt-screen"]
    # auto-review implies workspace-write and conflicts with --sandbox; strict must name the sandbox
    # explicitly, because an untrusted directory defaults to read-only and then rejects --add-dir.
    flags += (["--sandbox", "workspace-write", "--ask-for-approval", "on-request"] if strict
              else ["--approve-for-me"])
    return flags + ["--add-dir", common_git_dir]  # a linked worktree commits into the main repo's .git


def codex_label():
    return first_line(["codex", "--version"]) or "codex (version unknown)"


# ---------- the lane sandbox (lane-guard), for executors that have none of their own ----------

GUARD_DIR = os.path.join(os.path.dirname(os.path.realpath(__file__)), "lane-guard")
PUBLIC_REGISTRIES = [
    "npmjs.org", "*.npmjs.org", "registry.npmjs.org", "registry.yarnpkg.com",   # npm / yarn
    "pypi.org", "*.pypi.org", "files.pythonhosted.org",                          # pip / uv
    "github.com", "*.github.com", "api.github.com", "raw.githubusercontent.com", # git deps, release assets
    "proxy.golang.org", "sum.golang.org",                                        # Go
    "repo.maven.apache.org", "repo1.maven.org",                                  # Maven Central
    "crates.io", "index.crates.io", "static.crates.io",                          # Cargo
]
SECOND_LEVEL = {"com", "net", "org", "edu", "gov", "ac", "co", "or", "ne", "go"}


def registrable_domain(host):
    """example.com for registry.example.com; example.com.cn for registry.example.com.cn. None for a bare suffix."""
    parts = host.split(".")
    n = 3 if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in SECOND_LEVEL else 2
    return ".".join(parts[-n:]) if len(parts) > n else None


def url_host(url):
    m = re.match(r"^(?:[a-z+]+://)?(?:[^@/]+@)?([^/:\s\"]+)", (url or "").strip())
    host = m.group(1).lower() if m else ""
    return host if "." in host and host != "0.0.0.0" else None


def maven_settings():
    try:
        with open(os.path.expanduser("~/.m2/settings.xml"), errors="replace") as fh:
            return re.sub(r"<!--.*?-->", "", fh.read(), flags=re.S)
    except OSError:
        return ""


def cargo_home():
    return os.environ.get("CARGO_HOME") or os.path.expanduser("~/.cargo")


def registry_hosts(cwd):
    """Registries and mirrors the user configured (npm, pip, Go, Maven, Cargo), so a lane installs from the
    same places the user does. Read here, outside the sandbox; the lane cannot change them."""
    hosts = []
    npm = url_host(first_line(["npm", "config", "get", "registry"], cwd))
    if npm:
        # A mirror may serve tarballs from a sibling host (registry.npmmirror.com -> cdn.npmmirror.com).
        site = registrable_domain(npm)
        hosts += [npm] + (["*." + site] if site and site != npm else [])
    for cmd in (["pip3", "config", "get", "global.index-url"], ["pip", "config", "get", "global.index-url"]):
        hosts.append(url_host(first_line(cmd, cwd)))
    rc, out, _ = run(["go", "env", "GOPROXY", "GOSUMDB"], cwd=cwd, timeout=30)
    if rc == 0:
        lines = out.splitlines() + ["", ""]
        hosts += [url_host(p) for p in re.split(r"[,|]", lines[0]) if p.strip() not in ("direct", "off", "")]
        sumdb = lines[1].split()
        hosts.append(url_host(sumdb[-1]) if sumdb and sumdb[0] != "off" else None)
    hosts += [url_host(u) for u in re.findall(r"<url>\s*([^<\s]+)\s*</url>", maven_settings())]
    for name in ("config.toml", "config"):
        try:
            with open(os.path.join(cargo_home(), name), errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        hosts += [url_host(u.replace("sparse+", "", 1)) for u in re.findall(r'(?:registry|index)\s*=\s*"([^"]+)"', text)]
    return [h for h in hosts if h]


def pnpm_store(cwd):
    """The user's pnpm store, as pnpm reports it outside the sandbox (inside, pnpm would pick one in the worktree)."""
    store = first_line(["pnpm", "store", "path"], cwd)
    if store and os.path.isabs(store):
        # pnpm appends its store layout version to the configured store dir: .../pnpm/store/v11 -> .../pnpm/store
        return os.path.dirname(store) if re.match(r"^v\d+$", os.path.basename(store)) else store
    home = os.path.expanduser("~")
    return store or (os.path.join(home, "Library", "pnpm", "store") if sys.platform == "darwin"
                     else os.path.join(home, ".local", "share", "pnpm", "store"))


def guard_cache_dirs(cwd, store):
    """Package-manager caches a lane may write, so it can install dependencies (known-behaviors P18, P21).
    Where the tool can say where its cache lives, ask it."""
    home = os.path.expanduser("~")
    dirs = [os.path.join(home, d) for d in (".npm", ".cache", os.path.join(".bun", "install", "cache"))]
    if sys.platform == "darwin":
        dirs.append(os.path.join(home, "Library", "Caches"))
    dirs.append(store)
    gopath = (first_line(["go", "env", "GOPATH"], cwd) or os.path.join(home, "go")).split(os.pathsep)[0]
    dirs.append(os.path.join(gopath, "pkg"))  # module cache and checksum database
    m = re.search(r"<localRepository>\s*([^<\s]+)\s*</localRepository>", maven_settings())
    local_repo = m.group(1) if m else os.path.join(home, ".m2", "repository")
    local_repo = re.sub(r"\$\{env\.([A-Za-z_][A-Za-z0-9_]*)\}", lambda e: os.environ.get(e.group(1), ""),
                        local_repo.replace("${user.home}", home))
    dirs.append(os.path.expanduser(local_repo))
    dirs += [os.path.join(cargo_home(), "registry"), os.path.join(cargo_home(), "git")]
    return dirs


GUARD_DENY_READ = (".ssh", ".aws", ".gnupg", ".netrc", ".docker", ".kube", ".azure", ".config/gcloud",
                   ".config/gh", ".config/glab-cli", ".codex", ".omp/agent", ".pi/agent")


def system_tmp(root, worktree, common_git_dir):
    """(real /tmp, None) when a lane may write the system temp directory, else (None, why not). Opening /tmp
    would also open a repository that lives under it, its .git included: the sandbox's denies cannot carve the
    lane's own worktree back out (design D2)."""
    tmp = real("/tmp")
    for label, path in (("main checkout", root), ("lane worktree", worktree), ("common git directory", common_git_dir)):
        if path and (real(path) == tmp or real(path).startswith(tmp + os.sep)):
            return None, "the {} {} is under {}".format(label, real(path), tmp)
    return tmp, None


def guard_policy(root, change, worktree, common_git_dir, strict):
    """Write the lane's sandbox policy outside the repository and return its path."""
    if not os.path.isdir(os.path.join(GUARD_DIR, "node_modules", "@anthropic-ai", "sandbox-runtime")):
        fail("the lane-guard is not installed next to this script; run the setup sub-command",
             lane_guard=GUARD_DIR)
    home = os.path.expanduser("~")
    domains = []
    for d in PUBLIC_REGISTRIES + registry_hosts(worktree):
        if d not in domains:
            domains.append(d)
    lane_dir = os.path.dirname(bookkeeping_path(root))
    # The lane's own TMPDIR lives outside the worktree, which must stay clean.
    tmp_dir = os.path.join(lane_dir, change + "-tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    store = pnpm_store(worktree)
    caches = guard_cache_dirs(worktree, store)
    shared_tmp = system_tmp(root, worktree, common_git_dir)[0]
    admin = real(git_out(["rev-parse", "--path-format=absolute", "--git-dir"], worktree))
    if not admin or real(admin) == real(common_git_dir):
        fail("cannot find this lane's worktree admin directory", worktree=worktree)
    policy = {
        "version": 1,
        "posture": "strict" if strict else "block",
        "tmpDir": tmp_dir,
        # Exported inside the sandbox before every command (known-behaviors P21).
        "env": {"pnpm_config_store_dir": store, "npm_config_store_dir": store},
        # The lane commits, but must never redirect git: whoever can rewrite a .git pointer, a commondir, a gitdir
        # or a config runs code in the next git command outside the sandbox. So of the shared git directory only
        # what a commit writes is writable (objects, refs, packed refs, reflogs, LFS objects) plus this lane's own admin
        # directory minus the files that point git elsewhere; the main checkout's and other lanes' admin files
        # stay out of reach.
        "allowWrite": [real(worktree), tmp_dir] + ([shared_tmp] if shared_tmp else [])
                      + [os.path.join(common_git_dir, d) for d in
                         ("objects", "refs", "logs", "lfs", "reftable", "packed-refs", "packed-refs.lock")] + [admin]
                      + [d for i, d in enumerate(caches) if d not in caches[:i]],
        "denyWrite": [os.path.join(real(worktree), ".git")]
                     + [os.path.join(admin, f) for f in ("commondir", "gitdir", "config.worktree")],
        # Credentials the lane has no use for. ~/.npmrc stays readable: npm reads its registry from it.
        "denyRead": [os.path.join(home, d) for d in GUARD_DENY_READ],
        "allowedDomains": domains,
        # Tests may serve and call localhost ports; other interfaces stay closed (design D1).
        "allowLocalBinding": True,
    }
    path = os.path.join(lane_dir, change + "-policy.json")
    with open(path, "w") as fh:
        json.dump(policy, fh, indent=2)
    return path


# ---------- omp (oh-my-pi) ----------

# Tools an omp lane may use. Anything else (eval, glob, task, web_search, xd:// devices, MCP) runs outside
# the lane's sandbox or past its guard (known-behaviors O7).
OMP_TOOLS = "read,bash,edit,write,goal"
OMP_RULE = re.compile(r"^\s*─{3,}")  # the input box borders; the top one may carry a session title
OMP_STATS = re.compile(r"\d+(?:\.\d+)?%/\d+(?:\.\d+)?[KMG]?\b")
OMP_SPINNER = re.compile(r"^\s*[⠀-⣿]")


def omp_goal_probe(session):
    """omp records goal mode in its session file (agent_session kind "path"): mode_change entries carry the goal
    with its status, and completion adds a goal-completed entry. Later mode changes may carry no goal at all."""
    if not session or not os.path.isfile(session):
        return {"probe": "unavailable", "reason": "no session file yet"}
    last = None
    try:
        with open(session, errors="replace") as fh:
            for line in fh:
                if '"goal' not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(entry, dict):
                    continue
                data = entry.get("data") if isinstance(entry.get("data"), dict) else {}
                if entry.get("type") == "mode_change" and isinstance(data.get("goal"), dict):
                    goal = data["goal"]
                    if isinstance(goal.get("status"), str) and goal["status"]:
                        last = (goal["status"], goal.get("tokensUsed"), goal.get("timeUsedSeconds"))
                elif entry.get("type") == "custom" and entry.get("customType") == "goal-completed":
                    last = ("complete",) + (last[1:] if last else (None, None))
    except OSError as exc:
        return {"probe": "unavailable", "reason": str(exc)}
    if not last:
        return {"probe": "unavailable", "reason": "no goal recorded in this session"}
    return {"probe": "ok", "goal_status": last[0].replace("-", "_").lower(), "tokens_used": last[1],
            "time_used_seconds": last[2]}


def omp_layout(text):
    """(top border, bottom border, status line, lines) of omp's input box, or None when the TUI is not drawn."""
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()][-60:]
    stats = max([i for i, ln in enumerate(lines) if OMP_STATS.search(ln) and "·" in ln] or [-1])
    if stats < 0:
        return None
    bottom = max([i for i in range(stats) if OMP_RULE.match(lines[i])] or [-1])
    top = max([i for i in range(bottom) if OMP_RULE.match(lines[i])] or [-1])
    if top < 0:
        return None
    return top, bottom, stats, lines


def columns(text):
    """Terminal columns; omp's icons are private-use characters, one column each."""
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def omp_hint(row, border):
    """Whether the only row of omp's input box is the placeholder of an empty box: right-aligned against the border,
    a wide gap after the prompt sign. Told by its place, since the wording varies; typed text follows the sign."""
    row = row.rstrip()
    rest = row.lstrip()[1:] if row.lstrip().startswith("❯") else ""
    gap = len(rest) - len(rest.lstrip(" "))
    return gap >= 10 and bool(rest.strip()) and abs(columns(border.rstrip()) - columns(row)) <= 2


def omp_input_box(text):
    lay = omp_layout(text)
    if not lay:
        return None
    rows = lay[3][lay[0] + 1:lay[1]]
    if len(rows) == 1 and omp_hint(rows[0], lay[3][lay[1]]):
        return ""
    box = "\n".join(rows).strip()
    return box[1:].strip() if box.startswith("❯") else box


def omp_pane_state(text):
    """working: the status line starts with a spinner; ready: an empty prompt; typed: text waiting in it;
    dialog: a selector is open; exited: omp left its last frame on screen and printed how to resume.
    Anything else is unknown and gets no input."""
    selector = re.compile(r"enter (select|confirm)|↑/?↓|\(y/n\)", re.I)
    lay = omp_layout(text)
    if lay is None:
        lines = [ln for ln in text.splitlines() if ln.strip()]
        return "dialog" if any(selector.search(ln) for ln in lines[-12:]) else "unknown"
    top, bottom, stats, lines = lay
    if any("Resume this session with" in ln or "omp --resume" in ln for ln in lines[stats + 1:]):
        return "exited"
    if any(selector.search(ln) for ln in lines[top:]):
        return "dialog"
    if OMP_SPINNER.match(lines[stats]):
        return "working"
    return "typed" if omp_input_box(text) else "ready"


def omp_default_model():
    rc, out, _ = run(["omp", "config", "get", "modelRoles", "--json"], timeout=30)
    try:
        roles = (json.loads(out) if rc == 0 else {}).get("value")
    except (ValueError, AttributeError):
        roles = {}
    return roles.get("default") if isinstance(roles, dict) else None


def apply_skill_md(worktree):
    """The OpenSpec apply skill's SKILL.md for an omp lane, or None: the lane's own copy relative to it (omp reads
    all three places), else the user-level copy that `openspec init --scope global` installs (openspec 2.x),
    resolved, because the lane-guard judges reads by their resolved path and refuses its unreadable directories."""
    for d in (".omp", ".agents", ".claude"):
        rel = os.path.join(d, "skills", "openspec-apply-change", "SKILL.md")
        if os.path.isfile(os.path.join(worktree, rel)):
            return rel
    home = os.path.expanduser("~")
    homes = {home, real(home)}
    unreadable = [os.path.join(h, d) for h in homes for d in GUARD_DENY_READ]
    for d in (".agents", ".claude"):
        path = real(os.path.join(home, d, "skills", "openspec-apply-change", "SKILL.md"))
        # omp's read splits a target on ";" and ",", so such a path could not be read in one piece
        if (os.path.isfile(path) and not any(path == u or path.startswith(u + os.sep) for u in unreadable)
                and not any(ch in path for ch in ";,")):
            return path
    return None


def skill_phrase(ex, change, worktree):
    """How the goal names the apply skill; refuses an omp lane whose skill cannot be read anywhere."""
    if "{skill_md}" not in ex["skill"]:
        return ex["skill"].format(c=change)
    skill_md = apply_skill_md(worktree)
    if not skill_md:
        fail("no OpenSpec apply skill this lane can read: none committed under .omp/skills, .agents/skills or "
             ".claude/skills, and no ~/.agents/skills or ~/.claude/skills copy outside the lane's unreadable "
             "directories; nothing was started or sent (see the setup sub-command)", change=change)
    return ex["skill"].format(c=change, skill_md=skill_md)


def omp_launch_flags(strict, common_git_dir, policy_file, goal_text):
    # omp's own approval prompts would stall an unattended lane; the boundary is the sandbox, the guard and the
    # tool allowlist, and --strict asks through the guard (design D2). The default model is omp's own.
    flags = ["--tools", OMP_TOOLS, "--no-pty", "--no-lsp", "--approval-mode", "yolo",
             "-e", GUARD_DIR, "--lane-policy", policy_file]
    return flags + (["--goal", goal_text] if goal_text else [])


def omp_label():
    version = first_line(["omp", "--version"]) or "omp (version unknown)"
    return version.replace("omp/", "omp ", 1)


# ---------- agy (Antigravity CLI) ----------

AGY_RULE = re.compile(r"^\s*─{3,}")                       # the input box borders
AGY_RESUME = re.compile(r"Resume with -c|agy --conversation=")
AGY_STATUS = re.compile(r"\? for shortcuts|esc to cancel")  # the line under the input box
AGY_CHOICE = re.compile(r"↑/↓|enter Select|\(y/n\)|^\s*[›❯>]?\s*\d+\.\s", re.I)


def agy_goal_probe(session):
    """agy keeps a conversation as protobuf blobs; no goal state can be read from it (known-behaviors)."""
    return {"probe": "unavailable", "reason": "agy does not expose goal state"}


def agy_pane_state(text):
    """ready = input box with the idle hint under it; working = the cancel hint; dialog = a list to choose from
    where the input box is. Conservative: when unsure, not ready."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    status_at = max([i for i, ln in enumerate(lines) if AGY_STATUS.search(ln)] or [-1])
    resume_at = max([i for i, ln in enumerate(lines) if AGY_RESUME.search(ln)] or [-1])
    # agy leaves its last frame above the resume hint when it exits (known-behaviors).
    if resume_at > status_at:
        return "exited"
    if status_at < 0:
        return "unknown"
    rules = [i for i, ln in enumerate(lines[:status_at]) if AGY_RULE.match(ln)]
    if len(rules) < 2:
        return "dialog"  # the status line without an input box: something took its place
    box = lines[rules[-2] + 1:rules[-1]]
    below = lines[rules[-1] + 1:status_at + 1]
    if any(AGY_CHOICE.search(ln) for ln in box + below):
        return "dialog"
    if "esc to cancel" in lines[status_at]:
        return "working"
    if box and box[0].lstrip().startswith(">"):
        return "ready"
    return "unknown"


def agy_settings_path(root, change):
    return os.path.join(os.path.dirname(bookkeeping_path(root)), change + "-agy-settings.json")


def agy_policy(root, change, worktree, common_git_dir, strict):
    """Session-only settings for an agy lane: agy's own terminal sandbox on, the lane the only workspace
    trusted for the session (no trust dialog, nothing written to the user's agy settings), and agy's file tools
    denied the main checkout. The lane's git runs outside that sandbox, each command cleared by agy's own reviewer
    (known-behaviors): there is no way to give it the main repository's .git."""
    path = agy_settings_path(root, change)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    settings = {
        "enableTerminalSandbox": True,
        "trustedWorkspaces": [real(worktree)],
        "permissions": {"deny": ["write_file({})".format(real(root))]},
    }
    with open(path, "w") as fh:
        json.dump(settings, fh, indent=2)
    return path


def agy_readback(command, cwd, settings_file):
    """What agy reports for a read-only slash command (no turn, no quota); (data, None) or (None, why not)."""
    argv = ["agy"] + (["--settings", settings_file] if settings_file else []) + ["-p", command, "--output-format", "json"]
    rc, out, err = run(argv, cwd=cwd, timeout=60)
    try:
        data = json.loads(out)
    except ValueError:
        return None, (out or err).strip()[-600:] or "agy exited with {}".format(rc)
    if data.get("status") != "SUCCESS":
        return None, json.dumps(data, ensure_ascii=False)[-600:]
    return (data.get("command") or {}).get("data") or {}, None


# ---------- claude (Claude Code) ----------

FENCE = os.path.join(os.path.dirname(os.path.realpath(__file__)), "lane-fence.py")
# What a SessionStart hook reports to herdr; the lane loads no user settings, so its policy carries the hook.
CLAUDE_SESSION_MATCHER = "^(startup|resume|clear|compact|fork)$"


def claude_settings_path(root, change):
    return os.path.join(os.path.dirname(bookkeeping_path(root)), change + "-claude-settings.json")


def herdr_integration_file(name):
    """The file herdr installed for one of its integrations, from `herdr integration status`, or None."""
    rc, out, _ = run(["herdr", "integration", "status"], timeout=30)
    for line in out.splitlines() if rc == 0 else ():
        m = re.match(r"^\s*{}:\s*(current|outdated)\b.*\((/[^()]+)\)\s*$".format(re.escape(name)), line)
        if m:
            return m.group(2)
    return None


def claude_policy(root, change, worktree, common_git_dir, strict):
    """Session-only settings for a claude lane, loaded with --settings while the user's own settings source is left
    out (design D2). Claude Code's sandbox covers the shell only: the file tools are confined by the fence hook. The
    main checkout itself is never named in a deny rule, because an Edit deny also becomes a sandbox write deny that
    overrides allowWrite, and a deny over the whole checkout would cover .git and make every commit fail."""
    if not os.path.isfile(FENCE):
        fail("lane-fence.py is not next to this script; a claude lane is launched with /dispatch:claude",
             fence=FENCE)
    hook = herdr_integration_file("claude")
    if not hook or not os.path.isfile(hook):
        fail("herdr's claude integration is not installed; run `herdr integration install claude` yourself, "
             "then launch again", change=change)
    admin = real(git_out(["rev-parse", "--path-format=absolute", "--git-dir"], worktree))
    if not admin or real(admin) == real(common_git_dir):
        fail("cannot find this lane's worktree admin directory", worktree=worktree)
    home = os.path.expanduser("~")
    domains = []
    for d in PUBLIC_REGISTRIES + registry_hosts(worktree):
        if d not in domains:
            domains.append(d)
    store = pnpm_store(worktree)
    # Claude Code's sandbox lets the shell write the temp directory; a repository under it would be writable whole.
    for tmp in {real(os.environ.get("TMPDIR") or tempfile.gettempdir()), real("/tmp")}:
        for label, path in (("main checkout", root), ("common git directory", common_git_dir)):
            if path_overlaps(real(path), tmp):
                fail("the {} {} is under {}, which Claude Code's sandbox may leave writable; move the repository "
                     "elsewhere to dispatch it to Claude Code".format(label, real(path), tmp), change=change)
    # A cache directory that holds the repository (a checkout under ~/.cache, say) would open it all to the shell.
    caches = [d for d in guard_cache_dirs(worktree, store)
              if not any(path_overlaps(real(d), real(p)) for p in (root, common_git_dir))]

    def edit(path):  # "//" anchors a permission rule at the filesystem root
        return "Edit(/{})".format(path)

    deny = [edit(os.path.join(common_git_dir, d, "**")) for d in ("hooks", "info")]
    deny += [edit(os.path.join(common_git_dir, f)) for f in ("config", "HEAD", "index")]
    deny += [edit(os.path.join(admin, f)) for f in ("commondir", "gitdir", "config.worktree")]
    secrets = [os.path.join(home, d) for d in GUARD_DENY_READ]
    for path in secrets:
        deny += ["Read(/{})".format(path), "Read(/{}/**)".format(path)]
    fence = "python3 {} {} {}".format(shlex.quote(FENCE), shlex.quote(real(worktree)), "ask" if strict else "block")
    settings = {
        "env": {LANE_MARK: change, "pnpm_config_store_dir": store, "npm_config_store_dir": store},
        "hooks": {
            "SessionStart": [{"matcher": CLAUDE_SESSION_MATCHER,
                              "hooks": [{"type": "command", "command": "bash {} session".format(shlex.quote(hook)),
                                         "timeout": 10}]}],
            "PreToolUse": [{"matcher": "Edit|Write|MultiEdit|NotebookEdit",
                            "hooks": [{"type": "command", "command": fence, "timeout": 10}]}],
        },
        "permissions": {"deny": deny},
        "sandbox": {
            "enabled": True,
            "failIfUnavailable": True,
            "allowUnsandboxedCommands": False,
            "autoAllowBashIfSandboxed": True,
            "network": {"allowedDomains": domains, "allowLocalBinding": True},
            # Of the shared git directory only what a commit writes, plus this lane's admin directory; the files
            # in it that point git elsewhere are denied above (same reasoning as the omp policy).
            "filesystem": {
                "allowWrite": [os.path.join(common_git_dir, d) for d in
                               ("objects", "refs", "logs", "lfs", "reftable", "packed-refs", "packed-refs.lock")]
                              + [admin] + [d for i, d in enumerate(caches) if d not in caches[:i]],
                "denyRead": secrets,
            },
        },
    }
    path = claude_settings_path(root, change)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(settings, fh, indent=2)
    return path


CLAUDE_RULE = re.compile(r"^\s*─{3,}")
CLAUDE_RESUME = re.compile(r"Resume this session with|claude --resume")
# Trust and import questions, permission requests and the /goal panel (known-behaviors).
CLAUDE_DIALOG = re.compile(r"enter to confirm|esc to (?:cancel|close|disable)|Do you want to|^\s*❯\s*\d+\.")
SGR = re.compile(r"\x1b\[([0-9;]*)m")


def typed_part(raw):
    """What a line holds in the terminal's own colour, with dimmed or grey spans (Claude Code's hints and suggested
    prompts in an empty input box) left out. Plain text without colour codes is all typed."""
    out, hidden, pos = [], False, 0
    for m in list(SGR.finditer(raw)) + [None]:
        end = m.start() if m else len(raw)
        if not hidden:
            out.append(ANSI.sub("", raw[pos:end]))
        if not m:
            break
        codes = [c for c in m.group(1).split(";") if c != ""] or ["0"]
        i = 0
        while i < len(codes):
            c = codes[i]
            if c in ("0", "22", "39"):
                hidden = False
            elif c in ("2", "90"):
                hidden = True
            elif c == "38" and i + 4 < len(codes) and codes[i + 1] == "2":
                r, g, b = (int(x) for x in codes[i + 2:i + 5])
                hidden = r == g == b and r <= 200
                i += 4
            elif c == "38" and i + 2 < len(codes) and codes[i + 1] == "5":
                hidden = 232 <= int(codes[i + 2]) <= 250
                i += 2
            i += 1
        pos = m.end()
    return "".join(out)


def claude_label():
    version = first_line(["claude", "--version"])
    m = re.match(r"^\s*([0-9][0-9A-Za-z.+-]*)", version or "")
    return "Claude Code " + m.group(1) if m else "Claude Code (version unknown)"


def claude_launch_flags(strict, common_git_dir, policy_file, goal_text):
    # The user's settings source is left out (plugins, user skills, MCP servers and hooks); the policy brings back
    # herdr's session hook. auto is ignored in project settings, so the mode is a flag (design D2, D3).
    return ["--setting-sources", "project,local", "--permission-mode", "acceptEdits" if strict else "auto",
            "--settings", policy_file]


def claude_pane_state(text):
    """ready = an empty input box (or only its dimmed hint) between two rules; typed = text in the terminal's own
    colour in it; working = the interrupt hint below it; dialog = a question to answer. Reads the screen with colour
    codes (pane_ansi): a dimmed suggestion and typed text look the same in plain text. When unsure, not ready."""
    raw_lines = [ln for ln in (text or "").splitlines() if strip_ansi(ln).strip()]
    lines = [strip_ansi(ln) for ln in raw_lines]
    rules = [i for i, ln in enumerate(lines) if CLAUDE_RULE.match(ln)]
    resume_at = max([i for i, ln in enumerate(lines) if CLAUDE_RESUME.search(ln)] or [-1])
    # Claude Code leaves its last frame above the resume hint when it exits.
    if resume_at >= 0 and resume_at > (rules[-1] if rules else -1):
        return "exited"
    if any(CLAUDE_DIALOG.search(ln) for ln in lines[-25:]):
        return "dialog"
    if len(rules) < 2:
        return "unknown"
    box = lines[rules[-2] + 1:rules[-1]]
    below = lines[rules[-1] + 1:]
    if any("esc to interrupt" in ln for ln in below):
        return "working"
    if not box or not box[0].lstrip().startswith("❯"):
        return "unknown"
    typed = typed_part(raw_lines[rules[-2] + 1]).strip().lstrip("❯").strip()
    return "ready" if len(box) == 1 and not typed else "typed"


def claude_send(agent, message):
    """Submit a prompt to a claude lane. Claude Code takes any text arriving at once as a paste, and a slash
    command inside a paste is not run (known-behaviors): the command name is typed first, the rest pasted after it,
    then enter. Returns (rc, herdr's JSON or None) like a herdr call."""
    pane = agent.get("pane_id")
    if not (message.startswith("/") and " " in message and pane):
        return jrun(["herdr", "agent", "prompt", agent_ref(agent), message])
    command, rest = message.split(" ", 1)
    for step in (["send-text", pane, command + " "], ["send-text", pane, rest]):
        rc, data = jrun(["herdr", "pane"] + step)
        if rc != 0:
            return rc, data
        time.sleep(1)
    return jrun(["herdr", "pane", "send-keys", pane, "enter"])


def claude_transcript(session):
    """The transcript file of a Claude Code session id (herdr reports the id, not the path), or None."""
    if not session:
        return None
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    found = []
    try:
        for d in os.listdir(os.path.join(base, "projects")):
            path = os.path.join(base, "projects", d, session + ".jsonl")
            if os.path.isfile(path):
                found.append(path)
    except OSError:
        return None
    return max(found, key=os.path.getmtime) if found else None


def claude_goal_probe(session):
    """Claude Code records each /goal evaluation in the session transcript as a goal_status attachment: met false
    while the goal runs (the first one marked sentinel), met true once the evaluator judged it met (design D5)."""
    path = claude_transcript(session)
    if not path:
        return {"probe": "unavailable", "reason": "no transcript for this session yet"}
    last = None
    try:
        with open(path, errors="replace") as fh:
            for line in fh:
                if '"goal_status"' not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                att = entry.get("attachment") if isinstance(entry, dict) else None
                if isinstance(att, dict) and att.get("type") == "goal_status":
                    last = att
    except OSError as exc:
        return {"probe": "unavailable", "reason": str(exc)}
    if not last:
        return {"probe": "unavailable", "reason": "no goal recorded in this session"}
    return {"probe": "ok", "goal_status": "complete" if last.get("met") is True else "active",
            "tokens_used": last.get("tokens"), "iterations": last.get("iterations")}


def claude_models_used(worktree):
    """Every model that answered in the lane, in order of first use, from the transcripts Claude Code keeps per
    working directory (~/.claude/projects/<cwd with every other character as "-">/*.jsonl). A lane's worktree is
    its own, so every session there belongs to the lane, relaunches included (design D7)."""
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    target = real(worktree)
    folder = os.path.join(base, "projects", re.sub(r"[^A-Za-z0-9]", "-", target))
    try:
        files = sorted((os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".jsonl")),
                       key=os.path.getmtime)
    except OSError:
        return []
    models = []
    for path in files:
        try:
            with open(path, errors="replace") as fh:
                for line in fh:
                    if '"assistant"' not in line:
                        continue
                    try:
                        entry = json.loads(line)
                    except ValueError:
                        continue
                    if not isinstance(entry, dict) or entry.get("type") != "assistant":
                        continue
                    if entry.get("cwd") and real(entry["cwd"]) != target:
                        continue
                    model = (entry.get("message") or {}).get("model")
                    # Local messages carry "<synthetic>"; only real model ids count.
                    if isinstance(model, str) and model.startswith("claude-") and model not in models:
                        models.append(model)
        except OSError:
            continue
    return models


# Start-up notices that mean part of the lane's settings was not taken up (known-behaviors).
CLAUDE_SETTINGS_WARNING = re.compile(
    r"never matches|settings? (?:error|invalid)|invalid settings|(?:failed|unable) to (?:load|parse|read) settings"
    r"|sandbox[^\n]{0,40}(?:unavailable|not available|failed)", re.I)


def claude_settings_warning(text):
    """The first line of the pane that warns about ignored settings, or None."""
    for line in strip_ansi(text).splitlines():
        if CLAUDE_SETTINGS_WARNING.search(line):
            return line.strip()
    return None


def claude_startup_check(name, text):
    """None when the session took up its policy, else why not (design D4). Only the policy's own SessionStart hook
    reports a session to herdr (the user's settings are not loaded), so a session id proves the file was read."""
    warning = claude_settings_warning(text) or claude_settings_warning(read_pane(name))
    if warning:
        return "Claude Code warned about the lane's settings: " + warning
    deadline = time.time() + START_TIMEOUT_MS / 1000.0
    while True:
        agent = next((a for a in (herdr_agents() or []) if a.get("name") == name), None)
        if agent and (agent.get("agent_session") or {}).get("value"):
            return None
        if time.time() > deadline:
            return ("herdr reports no Claude Code session for the lane, so its settings file was not read "
                    "(the session hook lives only there)")
        time.sleep(2)


def path_overlaps(a, b):
    return a == b or a.startswith(b.rstrip(os.sep) + os.sep) or b.startswith(a.rstrip(os.sep) + os.sep)


def agy_rule_reaches(target, main):
    """Whether a write_file(<target>) rule covers the main checkout or something inside it."""
    if "*" in target:
        prefix = os.path.expanduser(target.split("*", 1)[0])
        return prefix in ("", "/") or main.startswith(prefix) or prefix.startswith(main.rstrip(os.sep) + os.sep)
    return target in ("", "/") or path_overlaps(real(os.path.expanduser(target)), main)


def agy_preflight(root, worktree, policy_file):
    """Read the lane's settings back through agy itself before it starts: a permissions block agy cannot parse is
    ignored without a word (known-behaviors), and an allow rule of the user's could undo the deny."""
    lane, main = real(worktree), real(root)
    config, why = agy_readback("/config", worktree, policy_file)
    perms, why2 = agy_readback("/permissions", worktree, policy_file) if config is not None else (None, None)
    if config is None or perms is None:
        return {"error": "agy could not read the lane's settings back", "readback": why or why2}
    config = config.get("config") or {}
    scopes = perms.get("permissions") or []
    rule = "write_file({})".format(main)
    problems = []
    if config.get("enableTerminalSandbox") is not True:
        problems.append("the terminal sandbox is not enabled")
    if lane not in [real(p) for p in (config.get("trustedWorkspaces") or []) if isinstance(p, str)]:
        problems.append("the lane is not a trusted workspace")
    if not any(rule in (s.get("deny") or []) for s in scopes):
        problems.append("the rule {} is not in effect".format(rule))
    for scope in scopes:
        for allowed in scope.get("allow") or []:
            m = re.match(r"^\s*write_file\((.*)\)\s*$", allowed)
            if not m:
                continue
            if agy_rule_reaches(m.group(1).strip(), main):
                problems.append("the {} rule allow {} reaches the main checkout".format(scope.get("scope"), allowed))
    if not problems:
        return None
    return {"error": "agy did not take up the lane's policy: " + "; ".join(problems),
            "readback": {"config": {k: config.get(k) for k in ("enableTerminalSandbox", "trustedWorkspaces")},
                         "permissions": scopes}}


def agy_launch_flags(strict, common_git_dir, policy_file, goal_text):
    # Auto mode: edits in the lane and sandboxed commands run; a command that leaves the sandbox runs only once
    # agy's reviewer clears it. No --add-dir: it does not open the main repository's .git (known-behaviors).
    return ["--mode", "auto", "--settings", policy_file]


def agy_label():
    version = first_line(["agy", "--version"])
    return "agy " + version if version else "agy (version unknown)"


def agy_model():
    """The model agy runs with, read without a turn and outside any repository (whose .agents/ agy would load)."""
    scratch = tempfile.mkdtemp(prefix="dispatch-agy-")
    try:
        data, _ = agy_readback("/model", scratch, None)
    finally:
        os.rmdir(scratch)
    return (data or {}).get("id")


EXECUTORS = {
    "codex": {
        "skill": "$openspec-apply-change {c}",
        "goal_probe": codex_goal_probe,
        "pane_state": codex_pane_state,
        "launch_flags": codex_launch_flags,
        "label": codex_label,
        "default_posture": "auto-review",
        "goal_at_launch": False,
        # herdr reports a codex session only after the first turn ends, so a session proves the goal arrived.
        "session_proves_primed": True,
        "confirm_submit": False,
        "status_hides_dialogs": False,
        "input_box": None,
        "exit_trace": r"codex resume",
        "project_config": (),
        "project_config_exempt": (),
        "launch_gap": 0,
        "startup_problem": None,
        "policy": None,
        # Checked after the policy is written and before the agent starts: None, or why the lane must not start.
        "preflight": None,
        "model": None,
        "strict": True,
        "goal_state": True,
        # Checked once the agent is ready and before any goal: None, or why the lane must be stopped.
        "startup_check": None,
        # The command that resumes a parked goal, or None when the executor has none.
        "resume": "/goal resume",
        # None, or what lists every model that answered in a lane (worktree -> [model]), read at verification.
        "models_used": None,
        # Whether pane_state reads the screen with colour codes.
        "pane_ansi": False,
        # None (herdr agent prompt), or what submits a prompt: (agent, message) -> (rc, json).
        "send": None,
    },
    "omp": {
        # A plain path: the lane-guard blocks skill:// (omp resolves it outside the sandbox, through symlinks).
        "skill": "the openspec-apply-change skill: read {skill_md} first and follow it",
        "goal_probe": omp_goal_probe,
        "pane_state": omp_pane_state,
        "launch_flags": omp_launch_flags,
        "label": omp_label,
        "default_posture": "block",
        # omp takes its goal as a start-up argument (known-behaviors O1); no goal prompt is ever sent.
        "goal_at_launch": True,
        # herdr reports an omp session (a file path) before any turn, so a session proves nothing.
        "session_proves_primed": False,
        "confirm_submit": True,
        # herdr reports working while the lane-guard question is open (known-behaviors).
        "status_hides_dialogs": True,
        "input_box": omp_input_box,
        "exit_trace": r"Resume this session with|omp --resume",
        # Read at start-up by omp itself (discovery/): extensions, settings, hooks and MCP servers.
        "project_config": (".omp", ".claude", "mcp.json", ".mcp.json", ".vscode", ".cursor", ".codex", ".gemini"),
        "project_config_exempt": (),
        # Concurrent omp starts and requests did not collide (known-behaviors O9).
        "launch_gap": 0,
        "startup_problem": None,
        "policy": guard_policy,
        "preflight": None,
        "model": omp_default_model,
        "strict": True,
        "goal_state": True,
        "startup_check": None,
        "resume": "/goal resume",
        "models_used": None,
        "pane_ansi": False,
        "send": None,
    },
    "agy": {
        # agy finds .agents/skills/ and loads a skill named in plain words (known-behaviors).
        "skill": "the openspec-apply-change skill",
        "goal_probe": agy_goal_probe,
        "pane_state": agy_pane_state,
        "launch_flags": agy_launch_flags,
        "label": agy_label,
        # Auto mode is the only posture: every git command leaves the sandbox, so asking a human would stop the
        # lane at every commit.
        "default_posture": "auto",
        "goal_at_launch": False,
        # herdr reports an agy session only once the first prompt is in (known-behaviors).
        "session_proves_primed": True,
        "confirm_submit": False,
        "status_hides_dialogs": False,
        "input_box": None,
        "exit_trace": r"agy --conversation=|Resume with -c",
        # Hooks, plugins, agents, rules, sidecars and MCP servers that agy loads at start-up outside its sandbox;
        # skills and workflows are text for the model, and OpenSpec itself lives there.
        "project_config": (".agents", ".gemini"),
        "project_config_exempt": (".agents/skills", ".agents/workflows"),
        "launch_gap": 0,
        "startup_problem": None,
        "policy": agy_policy,
        "preflight": agy_preflight,
        "model": agy_model,
        # True, or why the executor has no --strict posture.
        "strict": "every git command of an agy lane leaves agy's sandbox, so a strict posture would stop the "
                  "lane for a human at every commit",
        "goal_state": False,
        "startup_check": None,
        "resume": None,
        "models_used": None,
        "pane_ansi": False,
        "send": None,
    },
    "claude": {
        # The user's skills are not loaded in a claude lane (its user settings source is left out): a plain path.
        "skill": "the openspec-apply-change skill: read {skill_md} first and follow it",
        "goal_probe": claude_goal_probe,
        "pane_state": claude_pane_state,
        "launch_flags": claude_launch_flags,
        "label": claude_label,
        "default_posture": "auto",
        "goal_at_launch": False,
        # The policy's SessionStart hook reports the session before any turn, so a session proves nothing.
        "session_proves_primed": False,
        "confirm_submit": False,
        # herdr reports idle while the external-imports question is open (known-behaviors).
        "status_hides_dialogs": True,
        "input_box": None,
        "exit_trace": r"claude --resume|Resume this session with",
        # Loaded by Claude Code itself, outside its sandbox: settings with hooks and permissions, skills and
        # subagents whose frontmatter may carry hooks, MCP servers. .cc-writes is its own bookkeeping.
        "project_config": (".claude", ".mcp.json"),
        "project_config_exempt": (".claude/.cc-writes",),
        "launch_gap": 0,
        "startup_problem": None,
        "policy": claude_policy,
        "preflight": None,
        # Read from the transcript when the lane is verified: a session can switch models midway (design D7).
        "model": None,
        "strict": True,
        "goal_state": True,
        "startup_check": claude_startup_check,
        # Claude Code's /goal has no resume.
        "resume": None,
        "models_used": claude_models_used,
        # A dimmed suggestion in the input box looks like typed text without colours.
        "pane_ansi": True,
        "send": claude_send,
    },
}


def executor_of_lane(worktree, book_lane):
    mine = agents_in(herdr_agents(), worktree)
    return lane_executor(mine[0] if len(mine) == 1 else None, book_lane)


def lane_executor(agent, book_lane):
    """The executor of a lane: the agent herdr reports in it, else the bookkeeping, else None (unknown)."""
    if agent:
        kind = agent.get("agent")
        return kind if kind in EXECUTORS else None
    if not book_lane:
        return None
    # A record from before executors were recorded can only be a codex lane.
    rec = book_lane.get("executor", "codex")
    return rec if rec in EXECUTORS else None


# ---------- naming ----------

def sanitize_agent_name(change, taken):
    name = re.sub(r"[^a-z0-9_-]", "-", change.lower())
    if not re.match(r"^[a-z]", name):
        name = "c-" + name
    words = name.split("-")
    while len("-".join(words)) > AGENT_NAME_MAX and len(words) > 1:
        words.pop()
    name = "-".join(words)[:AGENT_NAME_MAX].rstrip("-_")
    if name in taken:
        suffix = "-" + format(int(datetime.datetime.now().timestamp()), "x")[-3:]
        name = name[:AGENT_NAME_MAX - len(suffix)].rstrip("-_") + suffix
    return name


def branch_taken(root, branch, has_origin):
    if git_out(["branch", "--list", branch], root):
        return True
    if has_origin and git_out(["ls-remote", "--heads", "origin", branch], root):
        return True
    return False


def pick_branch(root, change, has_origin):
    branch = LANE_BRANCH_PREFIX + change
    if branch_taken(root, branch, has_origin):
        branch += "-" + format(int(datetime.datetime.now().timestamp()), "x")[-3:]
    return branch


# ---------- plan ----------

VERIFY_HINT = re.compile(r"verif|验证|确认|校验|assert|test|check|expect", re.I)


FORGE_PREFS = os.path.expanduser("~/.claude/dispatch/forges.json")
VIA_CHOICES = ("gh", "glab", "handoff", "none")


def origin_info(root):
    url = git_out(["remote", "get-url", "origin"], root)
    if not url:
        return None
    if url.startswith(("/", ".", "~", "file://")):
        return {"url": url, "host": "local-path"}  # a bare repository on disk: no forge behind it
    m = re.match(r"^(?:[a-z+]+://)?(?:[^@/]+@)?([^:/]+)[:/]", url)
    return {"url": url, "host": m.group(1).lower() if m else "unknown"}


def forge_prefs():
    try:
        with open(FORGE_PREFS) as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def forge_pref_write(host, pref):
    data = forge_prefs()
    if pref is None:
        data.pop(host, None)
    else:
        data[host] = pref
    os.makedirs(os.path.dirname(FORGE_PREFS), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(FORGE_PREFS))
    with os.fdopen(fd, "w") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, FORGE_PREFS)


def guess_via(host):
    if host == "github.com" or host.endswith(".github.com"):
        return "gh"
    if "gitlab" in host:
        return "glab"
    return None


def cli_target(via, root, origin):
    """(what to pass as the repository, None) when the forge CLI is usable here, else (None, why not)."""
    if via == "gh":
        if run(["gh", "auth", "status"])[0] != 0:
            return None, "gh is missing or not authenticated"
        rc, out, _ = run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"], cwd=root)
        if rc != 0 or not out.strip():
            return None, "gh cannot resolve the target repository"
        return out.strip(), None
    if run(["glab", "auth", "status", "--hostname", origin["host"]])[0] != 0:
        return None, "glab is missing or not authenticated for " + origin["host"]
    return origin["url"], None  # glab -R accepts the git URL itself


def review_route(root, pr_base, want_review=True, override=None):
    """How a verified lane gets its review request (PR / MR). Pushing is plain git and works on any host;
    only opening the request depends on the forge.

    mode: review     this script opens it with gh or glab
          handoff    this script only pushes; the orchestrator opens it with a tool or skill of the runtime
          undecided  unknown host and nothing remembered: ask the user once, then `forge --set`
          push-only / local-only, each with a reason
    """
    origin = origin_info(root)
    if not origin:
        return {"mode": "local-only", "reason": "no origin remote"}
    route = {"host": origin["host"], "remote_url": origin["url"]}
    if git(["ls-remote", "--exit-code", "--heads", "origin", pr_base], root)[0] != 0:
        route.update(mode="push-only", reason="base '{}' is not a branch on origin".format(pr_base))
        return route
    if not want_review:
        route.update(mode="push-only", reason="--no-pr")
        return route
    pref = forge_prefs().get(origin["host"]) or {}
    via = override or pref.get("via") or guess_via(origin["host"])
    route["remembered"] = bool(pref.get("via")) and not override
    if not via:
        route.update(mode="undecided",
                     reason="unknown forge host '{}': ask the user once which tool opens review requests "
                            "here (gh / glab / a tool or skill of the runtime / none), then remember it "
                            "with `forge --set`".format(origin["host"]))
        return route
    route["via"] = via
    if via == "none":
        route.update(mode="push-only", reason="review requests are turned off for " + origin["host"])
    elif via == "handoff":
        route.update(mode="handoff", tool=pref.get("tool"))
    else:
        repo, why = cli_target(via, root, origin)
        if why:
            route.update(mode="push-only", reason=why)
        else:
            route.update(mode="review", repo=repo)
    return route


def find_review(root, route, branch, noted_url):
    """The review request already open for this branch, normalized to {id, url, state, draft}."""
    found = None
    if route.get("mode") == "review" and route.get("via") == "gh":
        rc, prs = jrun(["gh", "pr", "list", "--repo", route["repo"], "--head", branch, "--state", "all",
                        "--json", "number,url,state,isDraft"], cwd=root)
        if rc == 0 and prs:
            found = {"id": prs[0].get("number"), "url": prs[0].get("url"),
                     "state": str(prs[0].get("state", "")).lower(), "draft": bool(prs[0].get("isDraft"))}
    elif route.get("mode") == "review" and route.get("via") == "glab":
        rc, mrs = jrun(["glab", "mr", "list", "-R", route["repo"], "-s", branch, "-A", "-F", "json"], cwd=root)
        if rc == 0 and mrs:
            found = {"id": mrs[0].get("iid"), "url": mrs[0].get("web_url"),
                     "state": str(mrs[0].get("state", "")).lower(),
                     "draft": bool(mrs[0].get("draft") or mrs[0].get("work_in_progress"))}
    if not found and noted_url:
        found = {"id": None, "url": noted_url, "state": "noted", "draft": None}
    return found


def plan_one(root, change, pr_base, has_origin, taken_names, lanes, executor_of=None):
    item = {"change": change, "eligible": False}
    rel = os.path.join("openspec", "changes", change)
    lane = next((l for l in lanes if l["change"] == change), None)
    if lane and executor_of:
        item["lane_executor"] = executor_of(lane) or "unknown"
    if not os.path.isdir(os.path.join(root, rel)):
        item["reason"] = ("already has a lane run by {}; use the status sub-command".format(item.get("lane_executor", "an agent"))
                          if lane else "no such change in the main checkout")
        return item
    if lane or os.path.exists(os.path.join(lanes_dir(root), change)):
        item["reason"] = ("a lane, or a directory left over from a failed create, already exists at {}. "
                          "A live lane is handled by the status sub-command; a leftover has to be removed by the "
                          "user (herdr worktree remove) before this change can be dispatched again").format(
            os.path.join(lanes_dir(root), change))
        return item
    st = apply_status(root, change)
    if st.get("error"):
        item["reason"] = "openspec could not report this change: " + st["error"]
        return item
    item.update(state=st["state"], remaining=st["progress"].get("remaining"), total=st["progress"].get("total"))
    if st["state"] == "blocked":
        item["reason"] = "planning incomplete; missing artifact(s): " + ", ".join(st["missing"])
        return item
    if st["state"] == "all_done" or not st["progress"].get("remaining"):
        item["reason"] = "no tasks remain"
        return item
    tracked = bool(git_out(["ls-files", "--", rel], root))
    dirty = bool(git_out(["status", "--porcelain", "--", rel], root))
    if tracked and dirty:
        item["reason"] = "change directory is tracked but has uncommitted modifications; commit or discard them first"
        return item
    item["dir_state"] = "tracked" if tracked else "untracked"
    if tracked:
        item["base_ref"] = "HEAD"
    else:
        on_origin = has_origin and git(["ls-remote", "--exit-code", "--heads", "origin", pr_base], root)[0] == 0
        item["base_ref"] = "origin/" + pr_base if on_origin else pr_base
    item["branch"] = pick_branch(root, change, has_origin)
    item["agent_name"] = sanitize_agent_name(change, taken_names)
    taken_names.add(item["agent_name"])
    item["worktree"] = os.path.join(lanes_dir(root), change)
    item["tasks_without_verification"] = [t.get("description", "")[:90] for t in st["tasks"]
                                          if not t.get("done") and not VERIFY_HINT.search(t.get("description", ""))]
    item["eligible"] = True
    return item


def refuse_strict(executor, strict):
    """--strict for an executor that has no such posture is refused before anything is written."""
    why = EXECUTORS[executor]["strict"] if executor and strict else True
    if why is not True:
        fail("--strict is not offered for {}: {}".format(executor, why), executor=executor)


def cmd_plan(args):
    refuse_strict(args.executor, args.strict)
    if not in_main_checkout():
        fail("run this from the main checkout, not from a linked worktree")
    root = main_root()
    pr_base = git_out(["branch", "--show-current"], root)
    if not pr_base:
        fail("the main checkout is on a detached HEAD; switch to a branch first")
    has_origin = git(["remote", "get-url", "origin"], root)[0] == 0
    changes = args.changes
    if not changes:
        rc, data = jrun(["openspec", "list", "--json"], cwd=root)
        changes = [c["name"] for c in (data or {}).get("changes", [])]
    agents = herdr_agents()
    taken = {a.get("name") for a in (agents or []) if a.get("name")}
    lanes = find_lanes(root)
    book = book_load(root).get("lanes", {})

    def executor_of(lane):
        mine = agents_in(agents, lane["worktree"])
        return lane_executor(mine[0] if len(mine) == 1 else None, book.get(lane["change"]))

    items = [plan_one(root, c, pr_base, has_origin, taken, lanes, executor_of) for c in changes]
    emit({"ok": True, "repo": root, "pr_base": pr_base, "executor": args.executor,
          "herdr_reachable": agents is not None,
          "review": review_route(root, pr_base, not args.no_pr),
          "changes": items})


# ---------- create ----------

def workspace_ids():
    rc, data = jrun(["herdr", "workspace", "list"])
    return {w.get("workspace_id") for w in ((data or {}).get("result") or {}).get("workspaces") or []}


def cmd_create(args):
    if not in_main_checkout():
        fail("run this from the main checkout, not from a linked worktree")
    root = main_root()
    change = args.change
    pr_base = git_out(["branch", "--show-current"], root)
    if not pr_base:
        fail("the main checkout is on a detached HEAD")
    has_origin = git(["remote", "get-url", "origin"], root)[0] == 0
    agents = herdr_agents()
    if agents is None:
        fail("herdr is not reachable; are you inside a herdr pane?")
    item = plan_one(root, change, pr_base, has_origin, {a.get("name") for a in agents if a.get("name")}, find_lanes(root))
    if not item.get("eligible"):
        fail("not dispatchable: " + item.get("reason", "unknown"), change=change)

    base_head_before = git_out(["rev-parse", pr_base], root)
    if item["base_ref"].startswith("origin/"):
        rc, _, err = git(["fetch", "origin", pr_base], root, timeout=180)
        if rc != 0:
            fail("git fetch origin failed: " + err.strip()[:300], change=change)

    wt, branch, name = item["worktree"], item["branch"], item["agent_name"]
    before = workspace_ids()
    rc, data = jrun(["herdr", "worktree", "create", "--cwd", root, "--branch", branch, "--base", item["base_ref"],
                     "--path", wt, "--label", name, "--no-focus"], timeout=180)
    result = (data or {}).get("result") or {}
    if rc != 0 or not (result.get("worktree") or {}).get("path"):
        fail("herdr worktree create failed", change=change, herdr=(data or {}).get("error") or data)
    new_ws = sorted(w for w in workspace_ids() - before if w)

    # Guard: never move the change anywhere but into the worktree that was just created on its branch.
    if real(git_out(["rev-parse", "--show-toplevel"], wt)) != real(wt) or git_out(["branch", "--show-current"], wt) != branch:
        fail("the new worktree is not what was asked for; nothing was moved", change=change, worktree=wt)

    rel = os.path.join("openspec", "changes", change)
    propose_commit = None
    if item["dir_state"] == "untracked":
        if os.path.exists(os.path.join(wt, rel)):
            fail("the base already contains {}; nothing was moved".format(rel), change=change, worktree=wt)
        os.makedirs(os.path.join(wt, "openspec", "changes"), exist_ok=True)
        os.rename(os.path.join(root, rel), os.path.join(wt, rel))
        rc1, _, e1 = git(["add", "--", rel], wt)
        rc2, _, e2 = git(["commit", "-m", "docs(openspec): propose " + change, "--", rel], wt)
        if rc1 != 0 or rc2 != 0:
            os.rename(os.path.join(wt, rel), os.path.join(root, rel))  # put the user's files back
            fail("could not commit the change on the lane branch; it was moved back: " + (e1 or e2).strip()[:300],
                 change=change, worktree=wt)
        propose_commit = git_out(["rev-parse", "--short", "HEAD"], wt)

    st = apply_status(wt, change)
    book_update(root, change, pr_base=pr_base, created_at=now(), executor=args.executor)
    emit({"ok": True, "change": change, "executor": args.executor, "worktree": wt, "branch": branch, "agent_name": name,
          "base_ref": item["base_ref"], "pr_base": pr_base,
          "workspace_id": (result.get("workspace") or {}).get("workspace_id"),
          "pane_id": (result.get("root_pane") or {}).get("pane_id"),
          "new_workspaces": new_ws,
          "propose_commit": propose_commit,
          "base_head_unchanged": git_out(["rev-parse", pr_base], root) == base_head_before,
          "state_in_lane": st.get("state"), "progress_error": st.get("error")})


# ---------- launch ----------

def pane_foreground(pane):
    """(shell pid, pids of the pane's foreground processes)."""
    rc, data = jrun(["herdr", "pane", "process-info", "--pane", pane])
    info = ((data or {}).get("result") or {}).get("process_info") or {}
    return info.get("shell_pid"), [p.get("pid") for p in info.get("foreground_processes") or []]


def wait_shell_idle(pane, timeout=20):
    """True once only the pane's shell is in the foreground on two reads in a row. A prompt hook still running
    (one that calls gh, say) garbles a long command typed into it (known-behaviors O13)."""
    deadline, quiet = time.time() + timeout, 0
    while time.time() < deadline:
        shell, fg = pane_foreground(pane)
        quiet = quiet + 1 if shell and fg == [shell] else 0
        if quiet >= 2:
            return True
        time.sleep(0.5)
    return False


def already_primed(root, change, worktree, ex, session):
    """Evidence that a lane already received its goal. The bookkeeping mark covers the window before any other
    evidence exists; whether a session alone proves it depends on when herdr starts reporting one."""
    return bool(book_load(root).get("lanes", {}).get(change, {}).get("goal_sent_at")
                or (ex["session_proves_primed"] and session)
                or ex["goal_probe"](session).get("probe") == "ok"
                or lane_commits(worktree) > 1)


def wait_gap(root, executor, field):
    """Sleep until `launch_gap` seconds have passed since any lane of this executor last reached `field`."""
    gap = EXECUTORS[executor]["launch_gap"]
    if not gap:
        return 0
    lanes = book_load(root).get("lanes", {}).values()
    last = max([l.get(field) or 0 for l in lanes if l.get("executor") == executor] or [0])
    delay = last + gap - time.time()
    if delay > 0:
        time.sleep(delay)
        return round(delay, 1)
    return 0


def stop_agent(name, pane):
    """Quit an executor this launch just started and wait for the pane's shell to come back."""
    run(["herdr", "agent", "prompt", name, "/quit"])
    for _ in range(30):
        if not any(a.get("pane_id") == pane for a in (herdr_agents() or [])):
            return True
        time.sleep(1)
    return False


def cmd_launch(args):
    refuse_strict(args.executor, args.strict)
    root = main_root()
    ex = EXECUTORS[args.executor]
    lane = find_lane(root, args.change)
    if not lane:
        fail("no lane for this change; run create first", change=args.change)
    recorded = (book_load(root).get("lanes", {}).get(args.change) or {}).get("executor")
    if recorded and recorded != args.executor:
        fail("this lane was created for {}; it cannot be launched with {}".format(recorded, args.executor),
             change=args.change)
    agents = herdr_agents()
    if agents is None:
        fail("herdr is not reachable")
    if agents_in(agents, lane["worktree"]):
        fail("an agent is already running in this lane", change=args.change)
    ws, pane = lane_pane(root, lane["worktree"])
    if not pane:
        fail("cannot find the herdr pane for this lane", change=args.change, workspace_id=ws)
    common = real(git_out(["rev-parse", "--path-format=absolute", "--git-common-dir"], root))
    posture = "strict" if args.strict else ex["default_posture"]
    policy_file = ex["policy"](root, args.change, lane["worktree"], common, args.strict) if ex["policy"] else None
    # /tmp is a lane-guard question; an executor with a sandbox of its own decides it itself.
    uses_guard = ex["policy"] is guard_policy
    tmp_reason = system_tmp(root, lane["worktree"], common)[1] if uses_guard else None
    # An executor that takes its goal at start-up gets it on the first launch only; a relaunched lane that
    # already has its goal (or its commits) is continued with a prompt instead.
    # omp loads extensions, settings, MCP servers and hooks from the project's .omp/ and .claude/ in its own,
    # unsandboxed process: a lane that wrote there must not be started again on its own say-so.
    # Compared case-insensitively: omp finds .Claude on a case-insensitive disk.
    touched = project_config_hits(lane_touched(lane["worktree"]), ex["project_config"], ex["project_config_exempt"])
    if touched and not args.reviewed_config:
        fail("the lane changed configuration that {} loads outside its sandbox when it starts; a human reviews these "
             "files, then launch again with --reviewed-config".format(args.executor), change=args.change,
             files=touched)
    refusal = ex["preflight"](root, lane["worktree"], policy_file) if ex["preflight"] else None
    if refusal:
        fail(refusal.pop("error"), change=args.change, policy_file=policy_file, **refusal)
    goal_text = None
    if ex["goal_at_launch"] and not already_primed(root, args.change, lane["worktree"], ex, None):
        goal_text = GOAL_TEXT.format(c=args.change, skill=skill_phrase(ex, args.change, lane["worktree"]))
    flags = ex["launch_flags"](args.strict, common, policy_file, goal_text)
    model = ex["model"]() if ex["model"] else None
    waited = wait_gap(root, args.executor, "ready_epoch")

    def start():
        wait_shell_idle(pane)
        taken = {a.get("name") for a in (herdr_agents() or []) if a.get("name")}
        name = sanitize_agent_name(args.change, taken)
        rc, data = jrun(["herdr", "agent", "start", name, "--kind", args.executor, "--pane", pane,
                         "--timeout", str(START_TIMEOUT_MS), "--"] + flags, timeout=START_TIMEOUT_MS // 1000 + 30)
        error = (data or {}).get("error") or {}
        if error.get("code") == START_REFUSED:
            return name, error, read_pane(pane), "unknown"
        # herdr can report readiness before the TUI is drawn (an extension still being fetched, say).
        deadline = time.time() + SETTLE_S
        while True:
            text = screen_of(ex, name) or screen_of(ex, pane)
            state = ex["pane_state"](text)
            # A relaunched pane still shows the last frame of the agent that exited before, while the new one,
            # already listed by herdr, has not drawn yet.
            stale = state == "exited" and agents_in(herdr_agents(), lane["worktree"])
            if (state != "unknown" and not stale) or time.time() > deadline:
                return name, error, text, state
            time.sleep(1)

    name, err, text, state = start()
    # A start command that never reached the shell intact leaves no agent and the bare shell in the foreground:
    # clear what was typed and start once more. An agent that started and then exited (it left its resume hint,
    # and may have worked on the goal) is not retried.
    start_retried = None
    shell, fg = pane_foreground(pane)
    if err.get("code") == START_REFUSED:
        time.sleep(5)  # the foreground is the shell already; give it time to reach its prompt
        name, err, text, state = start()
        start_retried = "start_refused"
    elif (state in ("unknown", "exited") and not re.search(ex["exit_trace"], strip_ansi(text))
            and not agents_in(herdr_agents(), lane["worktree"]) and shell and fg == [shell]):
        run(["herdr", "pane", "send-keys", pane, "ctrl+c"])
        name, err, text, state = start()
        start_retried = "start_not_delivered"
    problem = ex["startup_problem"](text) if ex["startup_problem"] and state == "ready" else None
    retried = None
    # An executor that lost the race for its own config lock comes up without a model: stop it, start it
    # once more after the gap, and never send a goal to the first one.
    if problem:
        retried = problem
        if not stop_agent(name, pane):
            fail("the first {} came up without a model and did not stop; nothing else was started".format(
                args.executor), change=args.change, agent_name=name, pane_tail=pane_tail(read_pane(pane)))
        time.sleep(ex["launch_gap"])
        name, err, text, state = start()
        problem = ex["startup_problem"](text) if state == "ready" else None
    # An executor given its goal at start-up may already be working (herdr can even wait for that turn to end
    # before it reports the agent ready, known-behaviors O14).
    up = (state in ("ready", "dialog") or (ex["goal_at_launch"] and state == "working")) and not problem
    # A start-up dialog is answered first (by the user); the check then runs again before the goal is sent.
    refused = ex["startup_check"](name, text) if up and state == "ready" and ex["startup_check"] else None
    if refused:
        stopped = stop_agent(name, pane)
        up, problem = False, refused + ("" if stopped else "; the agent did not stop, quit it by hand")
    book_update(root, args.change, executor=args.executor, posture=posture, agent_name=name,
                ready_epoch=time.time() if up else None, model=model)
    if up and goal_text:
        book_update(root, args.change, goal_sent_at=now(), goal_epoch=time.time(), goal_mode="goal")
    emit({"ok": up, "change": args.change, "executor": args.executor, "agent_name": name, "pane_id": pane,
          "workspace_id": ws, "posture": posture, "start_result": err.get("code") or "started", "start_error": err.get("message"), "state": state,
          "startup_problem": problem, "retried": retried, "waited_s": waited, "policy_file": policy_file,
          "model": model, "goal_sent": bool(up and goal_text), "start_retried": start_retried,
          "system_tmp": None if not uses_guard else ("closed" if tmp_reason else "open"),
          "system_tmp_reason": tmp_reason,
          "pane_tail": pane_tail(text)}, 0 if up else 1)


# ---------- prompt ----------

def wait_working(target, ms=15000):
    rc, data = jrun(["herdr", "agent", "wait", target, "--until", "working", "--timeout", str(ms)],
                    timeout=ms // 1000 + 15)
    return rc == 0 and (((data or {}).get("result") or {}).get("agent") or {}).get("agent_status") == "working"


def compact(text):
    return re.sub(r"\s+", "", text or "")


def confirm_submitted(target, ex, message):
    """Whether the typed prompt actually left the input box. Presses enter once when the box still holds this
    very message, and only then: anything else in the box (a dialog, say) must never receive an enter."""
    if wait_working(target):
        return "working"
    text = screen_of(ex, target)
    state = ex["pane_state"](text)
    if state != "typed":
        return "left_input_box" if state in ("ready", "working") else "unclear:" + state
    if compact(message)[:40] not in compact(ex["input_box"](text)):
        return "unclear:box_holds_other_text"
    rc, _, _ = run(["herdr", "agent", "send-keys", target, "enter"])
    if rc == 0 and (wait_working(target) or ex["pane_state"](screen_of(ex, target)) != "typed"):
        return "enter_pressed"
    return "still_in_input_box"


def cmd_prompt(args):
    root = main_root()
    lane = find_lane(root, args.change)
    if not lane:
        fail("no lane for this change", change=args.change)
    if args.cont:
        # A lane whose progress cannot be read may well be finished: never nudge it. Read before the pane is, since
        # this call can take long and the lane may move meanwhile.
        st = apply_status(lane["worktree"], args.change)
        if st.get("error"):
            fail("the lane's progress cannot be read; nothing was sent", change=args.change,
                 progress_error=st["error"])
    mine = agents_in(herdr_agents(), lane["worktree"])
    if len(mine) != 1:
        fail("expected exactly one agent in this lane, found {}; nothing was sent".format(len(mine)),
             change=args.change)
    agent = mine[0]
    c = args.change
    executor = lane_executor(agent, book_load(root).get("lanes", {}).get(c))
    if not executor:
        fail("the agent in this lane is not a known executor ({}); nothing was sent".format(agent.get("agent")),
             change=c)
    ex = EXECUTORS[executor]
    target = agent_ref(agent)
    session = (agent.get("agent_session") or {}).get("value")
    # Never type into a turn that is in flight: codex drops slash commands mid-turn and queues plain text.
    if agent.get("agent_status") == "working":
        fail("the lane is working; nothing was sent", change=c)
    text = screen_of(ex, target)
    state = ex["pane_state"](text)
    if state != "ready":
        fail("the pane is not at an idle composer (state: {}); nothing was sent".format(state),
             change=c, pane_tail=pane_tail(text))

    waited = 0
    if args.goal or args.plain:
        primed = book_load(root).get("lanes", {}).get(c, {}).get("goal_sent_at")
        if ex["goal_at_launch"]:
            fail("this executor receives its goal when the lane is launched; nothing was sent", change=c,
                 goal_sent_at=primed)
        if already_primed(root, c, lane["worktree"], ex, session):
            fail("this lane already received its goal; a goal is sent once", change=c, session=session,
                 goal_sent_at=primed)
        if ex["startup_check"]:
            refused = ex["startup_check"](target, text)
            if refused:
                stopped = stop_agent(target, agent.get("pane_id"))
                fail(refused + "; nothing was sent" + ("" if stopped else "; the agent did not stop, quit it by hand"),
                     change=c, pane_tail=pane_tail(text))
        body = GOAL_TEXT.format(c=c, skill=skill_phrase(ex, c, lane["worktree"]))
        message = ("/goal " + body) if args.goal else body
        waited = wait_gap(root, executor, "goal_epoch")
    elif args.resume:
        if not ex["resume"]:
            why = "reports no goal state" if not ex["goal_state"] else "has no command that resumes a goal"
            fail("{} {}, so there is no goal to resume; nothing was sent".format(executor, why), change=c)
        message = ex["resume"]
    elif args.correct:
        message = CORRECT_TEXT.format(c=c, detail=args.correct.strip())
    else:
        message = CONTINUE_TEXT.format(c=c, skill=skill_phrase(ex, c, lane["worktree"]))

    rc, data = ex["send"](agent, message) if ex["send"] else jrun(["herdr", "agent", "prompt", target, message])
    if args.goal or args.plain:
        # Marked even when the call errors: an interrupted prompt call has usually delivered its text.
        book_update(root, c, goal_sent_at=now(), goal_epoch=time.time(), goal_mode="goal" if args.goal else "plain")
    submitted = confirm_submitted(target, ex, message) if ex["confirm_submit"] else None
    if args.cont:
        nudges = book_load(root).get("lanes", {}).get(c, {}).get("nudges", [])
        nudges.append({"at": now(), "head": git_out(["rev-parse", "HEAD"], lane["worktree"]),
                       "complete": (st.get("progress") or {}).get("complete")})
        book_update(root, c, nudges=nudges)
    after = agents_in(herdr_agents(), lane["worktree"])
    # still_in_input_box / unclear:*: the lane did not visibly take the prompt; the orchestrator looks at the pane.
    ok = rc == 0 and submitted in (None, "working", "left_input_box", "enter_pressed")
    emit({"ok": ok, "change": c, "executor": executor,
          "sent": message.split(" ", 1)[0] if message.startswith("/") else "prompt",
          "herdr": ((data or {}).get("error") or {}).get("code"), "submitted": submitted, "waited_s": waited,
          "agent_status": after[0].get("agent_status") if after else None,
          "session": ((after[0].get("agent_session") or {}).get("value") if after else None),
          "pane_tail": pane_tail(read_pane(target)) if not ok else None,
          "note": "delivery is judged from the lane on the next list, not from this call"}, 0 if ok else 1)


# ---------- list ----------

def verify_record(worktree, change):
    path = os.path.join(worktree, "openspec", "changes", change, "verify.md")
    try:
        with open(path) as fh:
            m = re.search(r"^verified_commit:\s*([0-9a-f]{7,40})", fh.read(), re.M)
    except OSError:
        return None
    return {"verified_commit": m.group(1) if m else None}


def verification_current(worktree, change, rec):
    """True when HEAD is the verify.md commit sitting directly on the verified commit."""
    if not rec or not rec.get("verified_commit"):
        return False
    parent = git_out(["rev-parse", "HEAD~1"], worktree)
    files = git_out(["show", "--name-only", "--format=", "HEAD"], worktree).split()
    only_verify = files == [os.path.join("openspec", "changes", change, "verify.md")]
    return only_verify and parent.startswith(rec["verified_commit"])


def lane_overview(root, lane, agents, book, remote_heads, route):
    wt, c = lane["worktree"], lane["change"]
    info = dict(lane)
    mine = agents_in(agents, wt) if agents is not None else []
    agent = mine[0] if len(mine) == 1 else None
    session = (agent or {}).get("agent_session", {}) or {}
    session = session.get("value") or (book.get(c) or {}).get("session")
    executor = lane_executor(agent, book.get(c)) if len(mine) <= 1 else None
    st = apply_status(wt, c)
    prog = st.get("progress") or {}
    info.update(
        executor=executor, agents_in_lane=len(mine),
        agent=({"ref": agent_ref(agent), "status": agent.get("agent_status"), "pane_id": agent.get("pane_id"),
                "workspace_id": agent.get("workspace_id")} if agent else None),
        session=session, state=st.get("state"), complete=prog.get("complete"), total=prog.get("total"),
        commits=lane_commits(wt), tree_clean=not git_out(["status", "--porcelain"], wt),
        goal=(EXECUTORS[executor]["goal_probe"](session) if executor
              else {"probe": "unavailable", "reason": "unknown executor"}),
        book=book.get(c) or {})
    if st.get("error"):
        info["progress_error"] = st["error"]
    if executor and not EXECUTORS[executor]["goal_state"]:
        info.pop("goal")  # an executor without a goal state shows none, rather than an "unavailable" one
    rec = verify_record(wt, c)
    info["verified"] = verification_current(wt, c, rec)
    info["on_origin"] = None if remote_heads is None else lane["branch"] in remote_heads
    remote_sha = (remote_heads or {}).get(lane["branch"])
    info["review"] = None
    if info["on_origin"]:
        info["review"] = find_review(root, route, lane["branch"], info["book"].get("review_url"))

    nudges = info["book"].get("nudges") or []
    head = git_out(["rev-parse", "HEAD"], wt)
    stale = 0
    for n in reversed(nudges):
        if n.get("head") == head and n.get("complete") == prog.get("complete"):
            stale += 1
        else:
            break
    info["nudges_without_progress"] = stale

    status = (agent or {}).get("agent_status")
    if agent and executor and EXECUTORS[executor]["status_hides_dialogs"] and status != "blocked":
        if EXECUTORS[executor]["pane_state"](screen_of(EXECUTORS[executor], agent_ref(agent))) == "dialog":
            status = "blocked"
            info["agent"]["status"] = "blocked (dialog in pane)"
    goal = (info.get("goal") or {}).get("goal_status")
    done = st.get("state") == "all_done" and info["tree_clean"]
    if agents is None:
        verdict = "herdr_unreachable"
    elif len(mine) > 1:
        verdict = "ambiguous_agent"
    # What sits on origin is exactly the verified head: published, whoever ran the push, and
    # derivable without bookkeeping. A pull request is also proof that the orchestrator published.
    elif info["verified"] and (info["review"] or remote_sha == head):
        verdict = "published"
    elif info["on_origin"] and not info["review"] and not info["book"].get("pushed_sha"):
        verdict = "lane_pushed_itself"
    elif info["verified"]:
        verdict = "verified_unpublished"
    elif not executor:
        verdict = "unknown_executor"  # rules for reading this lane are unknown: report it, never steer it
    elif not mine:
        verdict = "no_agent"
    elif status == "blocked":
        verdict = "blocked"
    elif goal in ("paused", "usage_limited", "budget_limited", "blocked", "dropped"):
        verdict = "goal_" + goal
    elif done and status != "working":
        verdict = "claims_done"
    elif status == "working":
        verdict = "working"
    elif st.get("error"):
        verdict = "progress_unreadable"  # neither finished nor unfinished: reported, never nudged
    else:
        verdict = "idle_unfinished"
    if info["book"].get("escalated") and verdict not in ("published", "working", "claims_done"):
        verdict = "awaiting_user"
    info["verdict"] = verdict
    return info


def cmd_list(args):
    root = main_root()
    lanes = find_lanes(root)
    agents = herdr_agents()
    book = book_load(root).get("lanes", {})
    remote_heads = None
    if lanes and not args.no_remote and git(["remote", "get-url", "origin"], root)[0] == 0:
        out = git_out(["ls-remote", "--heads", "origin", LANE_BRANCH_PREFIX + "*"], root)
        remote_heads = {ln.split("refs/heads/", 1)[1]: ln.split()[0] for ln in out.splitlines() if "refs/heads/" in ln}
    route = {}
    if remote_heads is not None:
        base = next((b.get("pr_base") for b in book.values() if b.get("pr_base")), None)
        route = review_route(root, base or git_out(["branch", "--show-current"], root))
    rows = [lane_overview(root, l, agents, book, remote_heads, route) for l in lanes]
    settled = {"published", "awaiting_user", "lane_pushed_itself", "ambiguous_agent", "no_agent", "unknown_executor"}
    if args.table:
        print("{:<28} {:<6} {:<20} {:<8} {:>5}  {:>7}  {:<5}  {}".format(
            "CHANGE", "EXEC", "VERDICT", "AGENT", "N/M", "COMMITS", "TREE", "REVIEW"))
        for r in rows:
            rv = r["review"]
            label = "-"
            if rv:
                label = ("#{} ".format(rv["id"]) if rv.get("id") else "") + ("draft" if rv.get("draft") else rv.get("state") or "")
            print("{:<28} {:<6} {:<20} {:<8} {:>5}  {:>7}  {:<5}  {}".format(
                r["change"][:28], r["executor"] or "?", r["verdict"], (r["agent"] or {}).get("status") or "-",
                "?/?" if r.get("progress_error") else "{}/{}".format(r["complete"], r["total"]), r["commits"], "clean" if r["tree_clean"] else "dirty",
                label.strip() or "-"))
        sys.exit(0)
    emit({"ok": True, "repo": root, "herdr_reachable": agents is not None, "lanes": rows,
          "all_settled": bool(rows) and all(r["verdict"] in settled for r in rows)})


# ---------- note ----------

def cmd_note(args):
    root = main_root()
    if args.what == "clear":
        lane = book_update(root, args.change, escalated=None, nudges=None)
    elif args.what == "review-url":
        if not args.reason or not re.match(r"^https?://", args.reason):
            fail("review-url needs the URL of the review request")
        lane = book_update(root, args.change, review_url=args.reason)
    else:
        if not args.reason:
            fail("escalate needs a reason")
        lane = book_update(root, args.change, escalated={"at": now(), "reason": args.reason})
    emit({"ok": True, "change": args.change, "book": lane})


# ---------- record-verify ----------

def cmd_record_verify(args):
    root = main_root()
    lane = find_lane(root, args.change)
    if not lane:
        fail("no lane for this change", change=args.change)
    wt, c = lane["worktree"], args.change
    try:
        report = json.load(sys.stdin)
    except ValueError:
        fail('stdin must be JSON: {"tasks":[{"id","check","result","evidence"}], "deviations":[...]}')
    tasks = report.get("tasks") or []
    if not tasks or any(t.get("result") != "pass" for t in tasks):
        fail("verify.md records a PASSED verification; every task must have result 'pass'", change=c)
    st = apply_status(wt, c)
    if st.get("error"):
        fail("the lane's progress cannot be read; nothing was recorded", change=c, progress_error=st["error"])
    if st.get("state") != "all_done":
        fail("tasks remain; nothing to record", change=c, state=st.get("state"))
    if git_out(["status", "--porcelain"], wt):
        fail("the lane's working tree is not clean", change=c)
    rec = verify_record(wt, c)
    if verification_current(wt, c, rec):
        emit({"ok": True, "change": c, "already_recorded": True, "verified_commit": rec["verified_commit"]})
    if lane_commits(wt) < 2 and not st.get("tasks"):
        fail("the lane has no work beyond the propose commit", change=c)

    head = git_out(["rev-parse", "HEAD"], wt)
    book = book_load(root).get("lanes", {}).get(c, {})
    executor = executor_of_lane(wt, book)
    lines = ["# Verification", "",
             "verified_commit: " + head,
             "verified_at: " + now(),
             "executor: " + (EXECUTORS[executor]["label"]() if executor else "unknown (no agent and no record)"),
             "approval_posture: " + book.get("posture", "unknown")]
    used = EXECUTORS[executor]["models_used"](wt) if executor and EXECUTORS[executor]["models_used"] else None
    if used:
        lines.append("model: " + ", ".join(used))
    elif book.get("model"):
        lines.append("model: " + book["model"])
    lines += ["verified_by: orchestrator (re-ran every check below inside the lane worktree)", "",
             "## Checks", "", "| Task | Check | Result | Evidence |", "|---|---|---|---|"]
    for t in tasks:
        lines.append("| {} | `{}` | {} | {} |".format(
            t.get("id", ""), str(t.get("check", "")).replace("|", "\\|").replace("`", "'"),
            t.get("result", ""), str(t.get("evidence", "")).replace("|", "\\|").replace("\n", " ")))
    lines += ["", "## Deviations from the plan", ""]
    lines += ["- " + d for d in report.get("deviations") or []] or ["None reported."]
    rel = os.path.join("openspec", "changes", c, "verify.md")
    with open(os.path.join(wt, rel), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    rc1, _, e1 = git(["add", "--", rel], wt)
    rc2, _, e2 = git(["commit", "-m", "docs(openspec): record verification of " + c, "--", rel], wt)
    if rc1 != 0 or rc2 != 0:
        fail("could not commit verify.md: " + (e1 or e2).strip()[:300], change=c)
    emit({"ok": True, "change": c, "verified_commit": head, "verify_md": os.path.join(wt, rel)})


# ---------- publish ----------

def manual_command(via, repo, base, branch, title, body_file, ready):
    if via == "gh":
        return "gh pr create --repo {} --base {} --head {} --title '{}' --body-file {}{}".format(
            repo, base, branch, title, body_file, "" if ready else " --draft")
    if via == "glab":
        return "glab mr create -R {} -s {} -b {} -t '{}' -d \"$(cat {})\" --yes --no-editor{}".format(
            repo, branch, base, title, body_file, "" if ready else " --draft")
    return None


def cmd_publish(args):
    root = main_root()
    lane = find_lane(root, args.change)
    if not lane:
        fail("no lane for this change", change=args.change)
    wt, c, branch = lane["worktree"], args.change, lane["branch"]
    if not verification_current(wt, c, verify_record(wt, c)):
        fail("no current verification: run record-verify first, and re-verify if the lane committed since", change=c)
    book = book_load(root).get("lanes", {}).get(c, {})
    base = book.get("pr_base") or git_out(["branch", "--show-current"], root)
    head = git_out(["rev-parse", "HEAD"], wt)
    route = review_route(root, base, not args.no_pr, override=args.via)
    if route["mode"] == "local-only":
        emit({"ok": True, "change": c, "pushed": None, "review": None, "route": route, "note": "verified; stays local"})

    remote_sha = git_out(["ls-remote", "--heads", "origin", branch], root).split("\t")[0]
    if remote_sha and remote_sha != head and not book.get("pushed_sha") and not args.ack_remote:
        fail("the lane branch is already on origin and this orchestrator did not push it: the lane crossed its "
             "boundary. Ask the user; re-run with --ack-remote only if they accept that push.", change=c, branch=branch)

    attempts = int(book.get("publish_attempts", 0))
    if attempts >= MAX_PUBLISH_ATTEMPTS:
        fail("publishing already failed {} times; hand the command to the user".format(attempts), change=c,
             last_error=book.get("last_publish_error"))

    # 1) Push. Plain git: the same on GitHub, GitLab, an internal forge, or a bare repository.
    refspec = "refs/heads/{0}:refs/heads/{0}".format(branch)
    rc, _, err = git(["push", "-u", "origin", refspec], wt, timeout=300)
    if rc != 0:
        book_update(root, c, publish_attempts=attempts + 1, last_publish_error=err.strip()[:400])
        fail("push was rejected; never force it", change=c, git=err.strip()[:400])
    book_update(root, c, pushed_sha=head)

    # 2) The review request's text lives in a file first, so whichever tool opens it receives the same thing.
    body_file = args.body_file
    if not body_file:
        body_file = os.path.join(os.path.dirname(bookkeeping_path(root)), c + "-review.md")
        os.makedirs(os.path.dirname(body_file), exist_ok=True)
        with open(body_file, "w") as fh, open(os.path.join(wt, "openspec", "changes", c, "verify.md")) as src:
            fh.write("Applies the OpenSpec change `{}`. Written by {} in an isolated lane; "
                     "verified independently by the orchestrator before publishing.\n\n".format(
                         c, executor_of_lane(wt, book) or "an unrecorded executor") + src.read())
    handoff = {"remote_url": route.get("remote_url"), "host": route.get("host"), "source_branch": branch,
               "target_branch": base, "title": args.title, "body_file": body_file, "draft": not args.ready,
               "tool": route.get("tool")}

    # 3) Open it here only when the forge has a CLI this script drives; otherwise hand the pieces over.
    if route["mode"] != "review":
        emit({"ok": True, "change": c, "pushed": head, "review": None, "route": route, "handoff": handoff,
              "next": "open the review request with the tool or skill the runtime has for this forge, "
                      "then record it: note {} review-url <url>".format(c)})

    existing = find_review(root, route, branch, None)
    if existing:
        book_update(root, c, review_url=existing.get("url"))
        emit({"ok": True, "change": c, "pushed": head, "review": existing, "reused": True})

    via, repo = route["via"], route["repo"]
    if via == "gh":
        cmd = ["gh", "pr", "create", "--repo", repo, "--base", base, "--head", branch,
               "--title", args.title, "--body-file", body_file] + ([] if args.ready else ["--draft"])
    else:
        with open(body_file) as fh:
            text = fh.read()
        cmd = ["glab", "mr", "create", "-R", repo, "-s", branch, "-b", base, "-t", args.title, "-d", text,
               "--yes", "--no-editor"] + ([] if args.ready else ["--draft"])
    rc, out, err = run(cmd, cwd=root, timeout=120)
    if rc != 0:
        book_update(root, c, publish_attempts=attempts + 1, last_publish_error=err.strip()[:400])
        fail(via + " could not open the review request", change=c, tool_error=err.strip()[:400], handoff=handoff,
             run_this_yourself=manual_command(via, repo, base, branch, args.title, body_file, args.ready))
    urls = re.findall(r"https?://\S+", out + "\n" + err)
    url = urls[-1] if urls else None
    book_update(root, c, publish_attempts=None, last_publish_error=None, review_url=url)
    emit({"ok": True, "change": c, "pushed": head, "review": {"url": url, "draft": not args.ready}, "via": via})


# ---------- forge ----------

def cmd_forge(args):
    root = main_root()
    origin = origin_info(root)
    if not origin:
        fail("no origin remote")
    host = origin["host"]
    if args.forget:
        forge_pref_write(host, None)
    elif args.set:
        if args.set == "handoff" and not args.tool:
            fail("handoff needs --tool: the name of the tool or skill that opens review requests on " + host)
        pref = {"via": args.set, "set_at": now()}
        if args.tool:
            pref["tool"] = args.tool
        forge_pref_write(host, pref)
    base = git_out(["branch", "--show-current"], root)
    emit({"ok": True, "host": host, "remote_url": origin["url"], "guessed": guess_via(host),
          "remembered": forge_prefs().get(host), "route": review_route(root, base) if base else None,
          "prefs_file": FORGE_PREFS})


# ---------- cli ----------

def main():
    ap = argparse.ArgumentParser(prog="lane.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    executors = sorted(EXECUTORS)
    p = sub.add_parser("plan"); p.add_argument("changes", nargs="*"); p.add_argument("--no-pr", action="store_true")
    p.add_argument("--strict", action="store_true")
    p.add_argument("--executor", choices=executors)
    p = sub.add_parser("create"); p.add_argument("change"); p.add_argument("--executor", choices=executors, required=True)
    p = sub.add_parser("launch"); p.add_argument("change"); p.add_argument("--strict", action="store_true")
    p.add_argument("--reviewed-config", action="store_true")
    p.add_argument("--executor", choices=executors, required=True)
    p = sub.add_parser("prompt"); p.add_argument("change")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--goal", action="store_true"); g.add_argument("--plain", action="store_true")
    g.add_argument("--continue", dest="cont", action="store_true"); g.add_argument("--resume", action="store_true")
    g.add_argument("--correct", metavar="TEXT")
    p = sub.add_parser("list"); p.add_argument("--table", action="store_true"); p.add_argument("--no-remote", action="store_true")
    p = sub.add_parser("note"); p.add_argument("change"); p.add_argument("what", choices=["escalate", "clear", "review-url"])
    p.add_argument("reason", nargs="?")
    p = sub.add_parser("record-verify"); p.add_argument("change")
    p = sub.add_parser("publish"); p.add_argument("change"); p.add_argument("--title", required=True)
    p.add_argument("--body-file"); p.add_argument("--ready", action="store_true")
    p.add_argument("--no-pr", action="store_true"); p.add_argument("--ack-remote", action="store_true")
    p.add_argument("--via", choices=["gh", "glab", "handoff"])
    p = sub.add_parser("forge"); p.add_argument("--set", choices=list(VIA_CHOICES)); p.add_argument("--tool")
    p.add_argument("--forget", action="store_true")
    args = ap.parse_args()
    handlers = {"plan": cmd_plan, "create": cmd_create, "launch": cmd_launch, "prompt": cmd_prompt,
                "list": cmd_list, "note": cmd_note, "record-verify": cmd_record_verify, "publish": cmd_publish,
                "forge": cmd_forge}
    if args.cmd not in handlers:
        ap.print_help()
        sys.exit(2)
    # A claude lane carries LANE_MARK (its policy's env): from inside a lane, only reading is allowed, so a lane
    # can never create, start, steer or publish lanes of its own (design D8).
    lane_mark = os.environ.get(LANE_MARK)
    if lane_mark and not (args.cmd == "list" or (args.cmd == "forge" and not args.set and not args.forget)):
        fail("refused inside a dispatched lane ({}={}): lanes cannot dispatch, steer or publish lanes".format(
            LANE_MARK, lane_mark), command=args.cmd)
    try:
        handlers[args.cmd](args)
    except SystemExit:
        raise
    except Exception as exc:  # last resort: still one JSON object, never a traceback
        fail("{}: {}".format(type(exc).__name__, exc))


if __name__ == "__main__":
    main()
