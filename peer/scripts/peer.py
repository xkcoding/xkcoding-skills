#!/usr/bin/env python3
"""Ask codex, agy or omp for an opinion or an image without letting them write the target repository.

Every sub-command prints one JSON object. Standard library only, Python 3.9+.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.parse
import uuid
from concurrent.futures import ThreadPoolExecutor

PEERS = ("codex", "agy", "omp")
VERIFIED = {"acpx": "0.23.0", "codex-plugin-cc": "1.0.4", "agy": "1.5.20", "omp": "18.16.0"}
SANDBOX_EXEC = "/usr/bin/sandbox-exec"
CACHE = os.path.expanduser("~/.cache/peer")
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
SESSION_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
TIMEOUT = 1500


class Refused(Exception):
    """A precondition failed; the message is the answer."""


# ---------------------------------------------------------------- processes


def run(argv, cwd=None, timeout=60):
    """(exit code, stdout, stderr). Exit code None: not started or timed out. Kills the whole process group."""
    try:
        proc = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, start_new_session=True)
    except OSError as e:
        return None, "", str(e)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            out, _ = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired as e:  # a descendant outside the group still holds the pipes
            out = e.output or b""
            proc.stdout.close()
            proc.stderr.close()
        return None, out.decode("utf-8", "replace"), "timed out after {}s".format(timeout)
    return proc.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


def first_json(text):
    """The first non-empty JSON object in text, or None; log lines before it may contain braces."""
    for m in re.finditer(r"\{", text):
        try:
            data = json.JSONDecoder().raw_decode(text[m.start():])[0]
        except ValueError:
            continue
        if data:
            return data
    return None


# ---------------------------------------------------------------- repository


def git(repo, *args):
    return run(["git", "--no-optional-locks", "-C", repo] + list(args), timeout=60)


def resolve_repo(path):
    """cwd for the peers, the paths they must not write, and the git root (None outside git)."""
    cwd = os.path.realpath(os.path.expanduser(path))
    if not os.path.isdir(cwd):
        raise Refused("not a directory: {}".format(cwd))
    code, out, _ = git(cwd, "rev-parse", "--show-toplevel")
    root = os.path.realpath(out.strip()) if code == 0 and out.strip() else None
    protected = [root or cwd]
    if root:
        code, out, _ = git(cwd, "rev-parse", "--git-common-dir")
        if code == 0 and out.strip():
            common = os.path.realpath(os.path.join(cwd, out.strip()))
            if not (common + os.sep).startswith(root + os.sep):
                protected.append(common)
    home = os.path.realpath(os.path.expanduser("~"))
    for p in protected:
        if (home + os.sep).startswith(p.rstrip(os.sep) + os.sep):
            raise Refused("{} contains the home directory; the peers could not write their own state. "
                          "Pass a narrower --repo".format(p))
    return cwd, protected, root


def snapshot(root):
    """HEAD plus every dirty path with its size and mtime, so a second change to a dirty file shows too."""
    if not root:
        return None
    code, out, err = git(root, "status", "--porcelain=v1", "-z", "-uall")
    if code != 0:
        raise Refused("git status failed in {}: {}".format(root, err.strip()[:200]))
    state, fields, i = {}, out.split("\0"), 0
    while i < len(fields):
        entry = fields[i]
        i += 1
        if len(entry) < 4:
            continue
        paths = [entry[3:]]
        if entry[0] in "RC" and i < len(fields):
            paths.append(fields[i])
            i += 1
        for p in paths:
            try:
                st = os.lstat(os.path.join(root, p))
                state[p] = (entry[:2], st.st_size, st.st_mtime_ns)
            except OSError:
                state[p] = (entry[:2], None, None)
    _, head, _ = git(root, "rev-parse", "HEAD")
    state["<HEAD>"] = head.strip()
    return state


def changes(before, after):
    """Paths whose state differs. Reported, never touched: the change may be the user's."""
    if before is None or after is None:
        return None
    return sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))


def compare(root, before):
    """Never raises: the answers are already in hand."""
    if root is None:
        return {"changed_during_call": None, "note": "not a git repository: changes were not tracked"}
    try:
        return {"changed_during_call": changes(before, snapshot(root))}
    except Refused as e:
        return {"changed_during_call": None, "note": "changes are unknown: {}".format(e)}


# ---------------------------------------------------------------- sandbox


def sandbox_profile(protected):
    def quote(p):
        return '"' + p.replace("\\", "\\\\").replace('"', '\\"') + '"'
    text = "(version 1)\n(allow default)\n" + "".join(
        "(deny file-write* (subpath {}))\n".format(quote(p)) for p in protected)
    os.makedirs(CACHE, exist_ok=True)
    # The agent command, this path included, is part of acpx's session key: it has to be stable.
    path = os.path.join(CACHE, "ro-{}.sb".format(hashlib.sha256(text.encode()).hexdigest()[:12]))
    fd, tmp = tempfile.mkstemp(dir=CACHE)
    with os.fdopen(fd, "w") as fh:
        fh.write(text)
    os.replace(tmp, path)  # another peer.py may be reading it
    return path


def sandbox_check(profile, protected):
    """None when the sandbox really denies a write to each path, else the reason."""
    if platform.system() != "Darwin" or not os.access(SANDBOX_EXEC, os.X_OK):
        return "sandbox-exec is not available (macOS only)"
    code, _, err = run([SANDBOX_EXEC, "-f", profile, "/usr/bin/true"], timeout=20)
    if code != 0:
        return "sandbox-exec cannot apply the profile: {}".format(err.strip()[:200])
    for p in protected:
        probe = os.path.join(p, ".peer-sandbox-probe-" + uuid.uuid4().hex)
        code, _, err = run([SANDBOX_EXEC, "-f", profile, "/usr/bin/touch", probe], timeout=20)
        if os.path.lexists(probe):
            os.unlink(probe)
            return "the sandbox did not deny a write to {}".format(p)
        if code is None:  # no file is no proof when the probe never ran
            return "could not verify that writes to {} are denied: {}".format(p, err.strip()[:200])
    return None


# ---------------------------------------------------------------- peers


def config_dir():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")


def companion():
    base = os.path.join(config_dir(), "plugins", "cache", "openai-codex", "codex")
    try:
        versions = os.listdir(base)
    except OSError:
        return None, None
    for v in sorted(versions, key=lambda s: [int(n) for n in re.findall(r"\d+", s)], reverse=True):
        path = os.path.join(base, v, "scripts", "codex-companion.mjs")
        if os.path.isfile(path):
            return path, v
    return None, None


def tail(text, n=600):
    return text.strip()[-n:]


def call_codex(cwd, brief, resume):
    script, _ = companion()
    if not script:
        return {"ok": False, "error": "codex-plugin-cc is not installed; see doctor"}
    argv = ["node", script, "task", "--json", "--cwd", cwd, "--prompt-file", brief]
    if resume:
        argv.append("--resume-last")
    code, out, err = run(argv, cwd=cwd, timeout=TIMEOUT)
    data = first_json(out) or {}
    return {"exit": code, "text": (data.get("rawOutput") or "").strip(), "session_id": data.get("threadId"),
            "stderr": tail(err or ("" if data else out))}


def parse_acp(out):
    """Agent text, with a break wherever a tool call separated two messages, the ACP session id, why it stopped."""
    parts, broke, sid, stop = [], False, None, None
    for line in out.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        params = d.get("params") if isinstance(d.get("params"), dict) else {}
        result = d.get("result") if isinstance(d.get("result"), dict) else {}
        sid = params.get("sessionId") or result.get("sessionId") or sid
        stop = result.get("stopReason") or stop
        update = params.get("update") if isinstance(params.get("update"), dict) else {}
        kind = update.get("sessionUpdate")
        if kind == "agent_message_chunk":
            text = (update.get("content") or {}).get("text") or ""
            if broke and parts and text:
                parts[-1] = parts[-1].rstrip()
                parts.append("\n\n")
            parts.append(text)
            broke = broke and not text
        elif kind == "tool_call":
            broke = True
    return "".join(parts).strip(), sid, stop


def call_acp(peer, cwd, brief, session, profile):
    agent = "{} -f {} {} acp".format(SANDBOX_EXEC, shlex.quote(profile), peer)
    # Without --no-fs/--no-terminal acpx writes files and runs commands for the agent, outside the sandbox.
    base = ["acpx", "--cwd", cwd, "--approve-all", "--no-fs", "--no-terminal", "--format", "json",
            "--agent", agent]
    if session:
        code, out, err = run(base + ["sessions", "ensure", "--name", session], cwd=cwd, timeout=120)
        if code != 0:
            return {"exit": code, "text": "", "stderr": tail(err or out)}
        argv = base + ["prompt", "-s", session, "-f", brief]
    else:
        argv = base + ["exec", "-f", brief]
    code, out, err = run(argv, cwd=cwd, timeout=TIMEOUT)
    text, sid, stop = parse_acp(out)
    result = {"exit": code, "text": text, "session_id": sid, "stderr": tail(err or ("" if text else out))}
    if stop and stop != "end_turn":
        result["stopped"] = stop
    return result


def prepare_sandbox(peers, protected):
    """(profile, reason it cannot be used). Once per command, before any peer starts."""
    if not set(peers) - {"codex"}:
        return None, None
    try:
        profile = sandbox_profile(protected)
        return profile, sandbox_check(profile, protected)
    except OSError as e:
        return None, "cannot write the sandbox profile: {}".format(e)


def call(peer, cwd, brief, session, sandbox):
    start = time.time()
    try:
        if peer == "codex":
            result = call_codex(cwd, brief, bool(session))
        else:
            profile, why = sandbox
            result = {"ok": False, "error": why} if why else call_acp(peer, cwd, brief, session, profile)
    except Exception as e:  # one peer's failure must not lose the others' answers
        result = {"ok": False, "error": "{}: {}".format(type(e).__name__, e)}
    if "ok" not in result:
        result["ok"] = result["exit"] == 0 and bool(result["text"]) and "stopped" not in result
        if not result["ok"]:
            result["error"] = (result["stderr"] if result["exit"] is None
                               else "failed (exit {})".format(result["exit"]) if result["exit"]
                               else "stopped early ({})".format(result["stopped"]) if "stopped" in result
                               else "returned no text")
    if result["ok"]:
        result.pop("stderr", None)
    result.update(peer=peer, seconds=round(time.time() - start))
    return result


def read_brief(path):
    path = os.path.abspath(os.path.expanduser(path))
    try:
        with open(path, encoding="utf-8") as fh:
            if not fh.read().strip():
                raise Refused("the brief is empty: {}".format(path))
    except (OSError, UnicodeDecodeError) as e:
        raise Refused("cannot read the brief: {}".format(e))
    return path


def check_session(name):
    if name is not None and not SESSION_NAME.fullmatch(name):
        raise Refused("a session name is letters, digits, dot, dash and underscore, 64 characters at most")


# ---------------------------------------------------------------- ask


def cmd_ask(a):
    peers = list(dict.fromkeys(a.peers))
    check_session(a.session)
    if "codex" in peers and a.session not in (None, "last"):
        raise Refused("codex has no named sessions: --session last continues its latest conversation in this "
                      "repository, any other name only works without codex")
    brief = read_brief(a.file)
    cwd, protected, root = resolve_repo(a.repo)
    sandbox = prepare_sandbox(peers, protected)
    before = snapshot(root)
    with ThreadPoolExecutor(len(peers)) as pool:
        answers = list(pool.map(lambda p: call(p, cwd, brief, a.session, sandbox), peers))
    out = {"ok": all(r["ok"] for r in answers), "repo": cwd, "answers": answers}
    out.update(compare(root, before))
    return out


# ---------------------------------------------------------------- draw


def image_dir(peer, session_id):
    if not session_id or os.sep in session_id or session_id.startswith("."):
        return None
    if peer == "codex":
        home = os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex")
        return os.path.join(home, "generated_images", session_id)
    return os.path.join(os.path.expanduser("~/.gemini/antigravity-cli/brain"), session_id)


def new_images(dirs, since):
    found = {}
    for top in dirs:
        for base, subdirs, names in os.walk(top):
            subdirs[:] = [d for d in subdirs if not d.startswith(".")]  # agy keeps copies in .system_generated
            for n in names:
                p = os.path.realpath(os.path.join(base, n))
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                inside = (p + os.sep).startswith(os.path.realpath(top) + os.sep)
                if inside and n.lower().endswith(IMAGE_EXT) and st.st_size and st.st_mtime >= since:
                    found[p] = st.st_mtime
    return sorted(found, key=found.get)


def named_images(text):
    """Absolute local image paths the reply names, spaces and file:// links included, web links not."""
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"file://([^\s)>\]]+)", lambda m: urllib.parse.unquote(m.group(1)), text)
    hits = re.findall(r"(?<![A-Za-z0-9_.~/-])(?:~/|/)[^\s/][^\n`\"'()<>\[\]]*?\.(?:png|jpe?g|webp|gif)\b", text, re.I)
    return list(dict.fromkeys(os.path.realpath(os.path.expanduser(h)) for h in hits))


def judge_images(text, images):
    """(ok, error, named paths that are not images of this call)."""
    named = named_images(text)
    stray = [p for p in named if p not in images]
    if not images:
        return False, "no image was produced by this call", stray
    if named and len(stray) == len(named):
        return False, "the reply only names images this call did not produce", stray
    return True, None, stray


def cmd_draw(a):
    check_session(a.session)
    brief = read_brief(a.file)
    _, protected, root = resolve_repo(a.repo)
    session = a.session or "{}-{}".format(time.strftime("%Y%m%d-%H%M%S"), os.getpid())
    scratch = os.path.join(CACHE, "draw", "{}-{}".format(a.peer, session))
    os.makedirs(scratch, exist_ok=True)
    scratch = os.path.realpath(scratch)
    marker = os.path.join(scratch, ".conversation")  # written once this peer really has a conversation here
    follow_up = os.path.exists(marker)
    sandbox = prepare_sandbox([a.peer], protected)
    before, since = snapshot(root), time.time()
    r = call(a.peer, scratch, brief, session if a.peer == "agy" or follow_up else None, sandbox)
    if r["ok"]:
        try:
            with open(marker, "w") as fh:
                fh.write(r.get("session_id") or "")
        except OSError:
            pass  # only the follow-up is lost, not the image already made
    images = new_images([d for d in (scratch, image_dir(a.peer, r.get("session_id"))) if d], since)
    out = {"ok": r["ok"], "session": session, "follow_up": follow_up, "scratch": scratch, "images": [], "answer": r}
    out.update(compare(root, before))
    if r["ok"]:
        out["ok"], error, stray = judge_images(r["text"], images)
        if error:
            out["error"] = error
        if stray:
            out["ignored_paths"] = stray
    else:
        out["error"] = r["error"]
        if images:
            out["unfinished_images"] = images
    if out["ok"]:
        out["images"] = images
    return out


# ---------------------------------------------------------------- doctor


def version_of(name):
    path = shutil.which(name)
    if not path:
        return None
    code, out, err = run([path, "--version"], timeout=30)
    m = re.search(r"\d+(?:\.\d+)+", out + err)
    return m.group(0) if code == 0 and m else None


def noted(name, version):
    d = {"version": version}
    if version and VERIFIED.get(name) not in (None, version):
        d["note"] = "behaviour was verified on {}".format(VERIFIED[name])
    return d


def open_artifact():
    def read(*parts):
        try:
            with open(os.path.join(config_dir(), *parts)) as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}
    plugins = read("plugins", "installed_plugins.json").get("plugins") or {}
    enabled = read("settings.json").get("enabledPlugins") or {}
    found = [k for k in plugins if k.split("@")[0] == "open-artifact" and enabled.get(k, True)]
    for n in ("open-artifact", "baoyu-design"):
        if os.path.isfile(os.path.join(config_dir(), "skills", n, "SKILL.md")):
            found.append("skill " + n)
    return found


def cmd_doctor(_):
    node = version_of("node")
    node_ok = bool(node) and tuple(int(n) for n in node.split(".")[:2]) >= (22, 13)
    acpx = version_of("acpx")
    with tempfile.TemporaryDirectory() as d:
        d = os.path.realpath(d)
        profile = sandbox_profile([d])
        sandbox = sandbox_check(profile, [d])
        os.unlink(profile)
        shared = []
        if not node_ok:
            shared.append("install Node.js 22.13 or newer")
        if not acpx:
            shared.append("npm install -g acpx@{} (a slow mirror: add --registry=https://registry.npmjs.org)"
                          .format(VERIFIED["acpx"]))
        if sandbox:
            shared.append("sandbox: " + sandbox)

        script, cv = companion()
        codex = dict(noted("codex-plugin-cc", cv), fix=[])
        if not script:
            codex["fix"].append("in Claude Code: /plugin marketplace add openai/codex-plugin-cc, then "
                                "/plugin install codex@openai-codex")
        elif not node:
            codex["fix"].append("install Node.js 22.13 or newer")
        else:
            _, out, _ = run(["node", script, "setup", "--json"], cwd=d, timeout=90)
            data = first_json(out) or {}
            codex["signed_in"] = bool((data.get("auth") or {}).get("loggedIn"))
            if not (data.get("codex") or {}).get("available"):
                codex["fix"].append("npm install -g @openai/codex")
            elif not codex["signed_in"]:
                codex["fix"].append("codex login")
            elif not data.get("ready"):
                codex["fix"].append("run /codex:setup")

        def acp_peer(name, probe, signed_in, install, login):
            v = version_of(name)
            p = dict(noted(name, v), fix=list(shared))
            if not v:
                p["fix"].append(install)
                return p
            _, out, _ = run(probe, cwd=d, timeout=90)
            p["signed_in"] = signed_in(first_json(out) or {})
            if not p["signed_in"]:
                p["fix"].append(login)
            return p

        agy = acp_peer("agy", ["agy", "-p", "/usage", "--output-format", "json"],
                       lambda j: j.get("status") == "SUCCESS",
                       "install the Antigravity CLI: https://antigravity.google/docs/cli/getting-started",
                       "run agy once and sign in")
        omp = acp_peer("omp", ["omp", "models", "--json"], lambda j: bool(j.get("models")),
                       "bun install -g @oh-my-pi/pi-coding-agent", "run omp once and sign in to a provider")

    peers = {"codex": codex, "agy": agy, "omp": omp}
    for p in peers.values():
        p["available"] = not p["fix"]
    art = open_artifact()
    artifact = {"available": bool(art), "found": art}
    if not art:
        artifact["fix"] = ("Node.js 22.18+; download open-artifact-plugins.zip from "
                           "https://github.com/JimLiu/open-artifact/releases, extract it to a permanent place, then "
                           "claude plugin marketplace add <folder> && claude plugin install open-artifact@open-artifact")
    return {"ok": True, "peers": peers, "acpx": noted("acpx", acpx), "node": node,
            "sandbox": sandbox or "ok", "open_artifact": artifact}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    p = sub.add_parser("ask")
    p.add_argument("peers", nargs="+", choices=PEERS)
    p.set_defaults(fn=cmd_ask)
    q = sub.add_parser("draw")
    q.add_argument("peer", choices=("codex", "agy"))
    q.set_defaults(fn=cmd_draw)
    for s in (p, q):
        s.add_argument("-f", "--file", required=True, help="the brief")
        s.add_argument("--session")
        s.add_argument("--repo", default=".")
    a = ap.parse_args()
    try:
        out = a.fn(a)
    except Refused as e:
        out = {"ok": False, "error": str(e)}
    except Exception as e:
        out = {"ok": False, "error": "{}: {}".format(type(e).__name__, e)}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
