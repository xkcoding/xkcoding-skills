"""Export a checked SVG at 2×. Share the same font gate with animation exports."""
import subprocess
import tempfile
from pathlib import Path

from palette import Parser, fail, out, run_check
from preflight import probe


def check_renderer(allow_fallback=False):
    info = probe()
    if not info["renderer"].startswith("ok "):
        fail("rsvg-convert 不可用，请检查 preflight.py 输出", probe=info)
    if info.get("font") not in ("installed", "skipped") and not allow_fallback:
        if info.get("font") == "unavailable":
            fail("本机已有 Inter，但当前渲染器看不到。请检查宿主字体权限，获准后在可访问字体的环境中重试。", probe=info)
        fail("渲染器未识别 Inter。请先核实字体，用户同意回退后才加 --allow-fallback。", probe=info)
    return info["font"]


def main():
    parser = Parser(description=__doc__)
    parser.add_argument("svg", type=Path)
    parser.add_argument("--series")
    parser.add_argument("--allow-fallback", action="store_true")
    args = parser.parse_args()
    svg = args.svg.absolute()
    if svg.suffix.lower() != ".svg":
        fail("请提供 .svg 文件")
    check = run_check(str(svg), args.series)
    if check["errors"]:
        fail(*check["errors"], warnings=check["warnings"])
    font = check_renderer(args.allow_fallback)
    png = svg.with_name(svg.stem + "@2x.png")
    with tempfile.TemporaryDirectory(dir=png.parent) as folder:
        temp = Path(folder) / "output.png"
        result = subprocess.run(["rsvg-convert", "-z", "2", str(svg), "-o", str(temp)],
                                capture_output=True, text=True)
        if result.returncode or not temp.is_file() or not temp.stat().st_size:
            fail("渲染失败", stderr=result.stderr[-500:])
        temp.replace(png)
    out({"ok": True, "png": str(png), "font": font, "warnings": check["warnings"]})


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        fail(str(error))
