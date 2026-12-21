"""Run with python3 tests/editorial_diagram_install.py. Uses npx, no agent login."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
NAME = "editorial-diagram"
AGENTS = ("codex", "claude-code", "cursor", "opencode", "gemini-cli", "github-copilot", "windsurf")


def check_install(root, cwd, env):
    for subdir in ("assets", "examples", "references", "scripts"):
        for src in (REPO / NAME / subdir).iterdir():
            if src.is_file() and src.suffix in (".py", ".sh", ".md", ".svg", ".json"):
                assert (root / subdir / src.name).read_bytes() == src.read_bytes(), src
    assert (root / "SKILL.md").read_bytes() == (REPO / NAME / "SKILL.md").read_bytes()

    def run(script, *args):
        reply = subprocess.run([sys.executable, "-X", "utf8", "-B", root / "scripts" / script, *args],
                               cwd=cwd, env=env, capture_output=True, encoding="utf-8")
        assert reply.returncode == 0, (reply.stdout, reply.stderr)
        return reply.stdout

    assert "renderer=" in run("preflight.py")
    assert json.loads(run("route.py", "10,20 10,60 80,60"))["ok"]
    for svg in (root / "examples").glob("*.svg"):
        assert json.loads(run("palette.py", "check", svg, "--series", svg.parent / "palette.json"))["ok"]
        timeline = svg.with_suffix(".anim.json")
        if timeline.exists():
            assert json.loads(run("animate.py", "check", svg, timeline))["loop_ok"]
    print("passed", root)


def test_install(tmp):
    home, project = tmp / "home", tmp / "项目 test"
    home.mkdir()
    project.mkdir()
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), XDG_CONFIG_HOME=str(home / ".config"),
               CLAUDE_CONFIG_DIR=str(home / ".claude"), CODEX_HOME=str(home / ".codex"), DISABLE_TELEMETRY="1")
    env.pop("CLAUDE_SKILL_DIR", None)
    npx = shutil.which("npx")
    if not npx:
        raise SystemExit("npx is required for the install test")
    cmd = [npx, "--yes", "skills@1.10.1", "add", str(REPO), "--skill", NAME, "-a", *AGENTS, "-y"]
    for option, base, windsurf in (("-g", home, ".codeium/windsurf"), ("--copy", project, ".windsurf")):
        subprocess.run([*cmd, option], cwd=project, env=env, check=True)
        for folder in (".agents", ".claude", windsurf):
            root = base / folder / "skills" / NAME
            assert base.resolve() in root.resolve().parents
            check_install(root, project, env)
    lock = json.loads((project / "skills-lock.json").read_text(encoding="utf-8"))
    assert list(lock["skills"]) == [NAME]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="editorial-install-") as tmp:
        test_install(Path(tmp))
