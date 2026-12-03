#!/usr/bin/env python3
"""按途经点生成 editorial-diagram 的直角折线：拐角做圆角（默认 10px），输出 path 的 d 和长度。

  route.py "732,213 732,316 100,316 100,241"
  route.py "732,213 732,316 100,316 100,241" --class flow --marker head
  route.py "164,129 206,129" --r 10

- 途经点用空格分隔，每个点写成 x,y；第一个是起点，最后一个是箭头尖（线的终点应停在目标边框外 6–8px）。
- 相邻两点必须同 x 或同 y（只走横竖线）；斜线会被拒绝并点名两个点。
- 重复的点和共线的中间点会被去掉。
- 一段线短于两个圆角时，这段两端的圆角缩到线段的一半，免得两个弯重叠。
- 输出一个 JSON：{"ok": true, "d": "...", "length": 像素, "points": [...], "path": "<path …/>"（给了 --class 才有）}；
  失败时 {"ok": false, "errors": [...]} 并以 1 退出。纯标准库，兼容 Python 3.9。
"""
from __future__ import annotations

import argparse
import json
import math
import sys


def fail(msg: str) -> None:
    print(json.dumps({"ok": False, "errors": [msg]}, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def fmt(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def parse(text: str) -> list:
    pts = []
    for tok in text.replace(";", " ").split():
        try:
            x, y = tok.split(",")
            pt = (float(x), float(y))
            if not all(math.isfinite(v) for v in pt):
                raise ValueError
            pts.append(pt)
        except ValueError:
            fail(f"途经点写成 x,y，用空格分隔；读不懂 {tok!r}")
    return pts


def clean(pts: list) -> list:
    out = []
    for p in pts:                      # 去重复点
        if not out or (abs(out[-1][0] - p[0]) > 1e-9 or abs(out[-1][1] - p[1]) > 1e-9):
            out.append(p)
    for a, b in zip(out, out[1:]):     # 只走横竖线
        if abs(a[0] - b[0]) > 1e-9 and abs(a[1] - b[1]) > 1e-9:
            fail(f"({fmt(a[0])},{fmt(a[1])}) → ({fmt(b[0])},{fmt(b[1])}) 是斜线：相邻两点要同 x 或同 y，中间加一个拐点")
    keep = [out[0]] if out else []
    for i in range(1, len(out) - 1):   # 去共线的中间点；同一条线上折回来的拒绝
        a, b, c = keep[-1], out[i], out[i + 1]
        if (abs(a[0] - b[0]) < 1e-9 and abs(b[0] - c[0]) < 1e-9) or (abs(a[1] - b[1]) < 1e-9 and abs(b[1] - c[1]) < 1e-9):
            if (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1]) < 0:
                fail(f"({fmt(a[0])},{fmt(a[1])}) → ({fmt(b[0])},{fmt(b[1])}) → ({fmt(c[0])},{fmt(c[1])}) 在同一条线上折回：要掉头就先横（或竖）走一段，再拐回来")
            continue
        keep.append(b)
    if len(out) > 1:
        keep.append(out[-1])
    return keep


def build(pts: list, r: float):
    """返回 (d, length)。每个拐角的圆角 = min(r, 前后两段各自的一半)。"""
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    radius = []
    for i in range(1, len(pts) - 1):
        # 中间段被两端的拐角共用，只能各占一半；首尾两段只被一个拐角用，可以用满（但不超过 r）
        before = seg[i - 1] if i - 1 == 0 else seg[i - 1] / 2
        after = seg[i] if i == len(seg) - 1 else seg[i] / 2
        radius.append(max(0.0, min(r, before, after)))
    d = f"M{fmt(pts[0][0])},{fmt(pts[0][1])}"
    length = 0.0
    cur = pts[0]
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        rr = radius[i - 1]
        ux, uy = (x1 - x0) / (seg[i - 1] or 1), (y1 - y0) / (seg[i - 1] or 1)
        vx, vy = (x2 - x1) / (seg[i] or 1), (y2 - y1) / (seg[i] or 1)
        a = (x1 - ux * rr, y1 - uy * rr)       # 进弯点
        b = (x1 + vx * rr, y1 + vy * rr)       # 出弯点
        d += line_to(cur, a)
        length += math.hypot(a[0] - cur[0], a[1] - cur[1])
        if rr > 1e-9:
            d += f" Q{fmt(x1)},{fmt(y1)} {fmt(b[0])},{fmt(b[1])}"
            length += quad_len(a, (x1, y1), b)
        cur = b
    d += line_to(cur, pts[-1])
    length += math.hypot(pts[-1][0] - cur[0], pts[-1][1] - cur[1])
    return d, length


def line_to(a, b) -> str:
    if abs(a[0] - b[0]) < 1e-9 and abs(a[1] - b[1]) < 1e-9:
        return ""
    if abs(a[1] - b[1]) < 1e-9:
        return f" H{fmt(b[0])}"
    if abs(a[0] - b[0]) < 1e-9:
        return f" V{fmt(b[1])}"
    return f" L{fmt(b[0])},{fmt(b[1])}"


def quad_len(p0, p1, p2, n=64) -> float:
    total, prev = 0.0, p0
    for k in range(1, n + 1):
        t = k / n
        pt = ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
              (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
        total += math.hypot(pt[0] - prev[0], pt[1] - prev[1])
        prev = pt
    return total


class Parser(argparse.ArgumentParser):
    def error(self, message):
        fail(f"参数错误：{message}")


def main():
    ap = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("points", help='途经点，例如 "732,213 732,316 100,316 100,241"')
    ap.add_argument("--r", type=float, default=10.0, help="圆角半径，默认 10（本风格的拐角）")
    ap.add_argument("--class", dest="cls", help="给了就同时输出 <path>，例如 flow / flow-accent")
    ap.add_argument("--marker", help="箭头 marker 的 id，例如 head / head-accent（默认按 class 选）")
    ap.add_argument("--id", help="给 <path> 加 id（做动图时用）")
    a = ap.parse_args()
    if not math.isfinite(a.r) or a.r < 0:
        fail("--r 应为不小于 0 的数")
    pts = clean(parse(a.points))
    if len(pts) < 2:
        fail("至少要两个不同的点")
    d, length = build(pts, a.r)
    out = {"ok": True, "d": d, "length": round(length, 2), "points": [[fmt(x), fmt(y)] for x, y in pts]}
    if a.cls:
        marker = a.marker or ("head-accent" if a.cls in ("flow-accent", "flow-wake") else "head")
        i = f' id="{a.id}"' if a.id else ""
        out["path"] = f'<path{i} class="{a.cls}" d="{d}" marker-end="url(#{marker})"/>'
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
