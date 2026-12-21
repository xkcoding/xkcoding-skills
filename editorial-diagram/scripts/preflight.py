"""Probe the actual renderer and font from the same process environment as export."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import sys
from xml.sax.saxutils import quoteattr


def add_tool_paths():
    if sys.platform == "darwin":
        paths = os.environ.get("PATH", os.defpath).split(os.pathsep)
        paths.extend(p for p in ("/opt/homebrew/bin", "/usr/local/bin") if p not in paths)
        os.environ["PATH"] = os.pathsep.join(paths)


def version(tool, flag, index):
    try:
        result = subprocess.run([tool, flag], capture_output=True, timeout=10, check=True)
        return "ok " + result.stdout.decode(errors="replace").splitlines()[0].split()[index]
    except FileNotFoundError:
        return "missing"
    except (OSError, subprocess.SubprocessError, IndexError):
        return "broken"


def sample(family):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="60">'
           '<rect width="320" height="60" fill="#fff"/>'
           f'<text x="10" y="40" font-family={quoteattr(family)} font-size="28">'
           'Scheduler 0123</text></svg>')
    result = subprocess.run(["rsvg-convert"], input=svg.encode(), capture_output=True,
                            timeout=15, check=True)
    if not result.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("rsvg-convert did not return a PNG")
    return result.stdout


def probe(family="Inter"):
    add_tool_paths()
    info = {"python": ("ok " + platform.python_version() if sys.version_info >= (3, 9) else "too-old"),
            "renderer": version("rsvg-convert", "--version", -1), "font": "unknown",
            "ffmpeg": version("ffmpeg", "-version", 2)}
    if not info["renderer"].startswith("ok "):
        return info
    try:
        available = sample(family) != sample("NoSuchFont-editorial-diagram")
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        info.update(renderer="broken", error=str(error))
        return info
    home = Path.home()
    if available:
        info["font"] = "installed"
    elif family == "Inter" and (home / ".config/editorial-diagram/skip-inter").is_file():
        info["font"] = "skipped"
    elif family == "Inter" and sys.platform == "darwin" and any(
        f.is_file() for root in (home / "Library/Fonts", Path("/Library/Fonts"))
        for f in root.glob("Inter*")
    ):
        info["font"] = "unavailable"
    else:
        info["font"] = "missing"
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", nargs="?", default="Inter")
    info = probe(parser.parse_args().family)
    for key, value in info.items():
        print(f"{key}={value}")
    if info["renderer"] == "broken" or info["python"] == "too-old":
        sys.exit(1)
