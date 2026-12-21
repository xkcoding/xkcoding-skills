#!/usr/bin/env python3
"""把一张 editorial-diagram 静态图按时间线做成无缝循环的动图。

  animate.py check   <name>.svg <name>.anim.json            校验时间线、报告重叠，不渲染
  animate.py preview <name>.svg <name>.anim.json [-o 拼图.png] [--at 2.6,4.2]
                                                           每拍一帧的关键帧拼图；--at 另出指定时刻的单帧
  animate.py render  <name>.svg <name>.anim.json [--gif 输出.gif] [--mp4 输出.mp4]
                     [--zoom 2] [--colors 64]               逐帧渲染并合成 GIF（可选 MP4）

每个子命令输出一个 JSON；失败时 {"ok": false, "errors": [...]} 并以 1 退出。
时间线格式、动作、警告的含义见 ../references/animation.md。纯标准库，兼容 Python 3.9。
"""
from __future__ import annotations

import argparse
import base64
import copy
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preflight import add_tool_paths
from render import check_renderer
from palette import ACCENTS, DEFAULT_ACCENT, ROLES, accent_families  # noqa: E402  色值表只在 palette.py 定义

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL_DIR / "assets" / "template.svg"

FPS_OK = (20, 25)                 # GIF 帧时长是整数个 1/100 秒：20fps = 5、25fps = 4
ANIM_CLASSES = ("halo", "node-active", "name-accent", "group-focus", "step", "dot", "glyph-active", "bg")
TRANSIENT = ("focus", "flow", "packet", "scan", "wait")
PERSISTENT = ("draw", "appear", "vanish", "flip", "count", "tween", "move")
ACTIONS = TRANSIENT + PERSISTENT
SLIDE = {"fade": (0, 0), "above": (0, -10), "below": (0, 10), "left": (-10, 0), "right": (10, 0)}
TWEEN_ATTRS = ("x", "y", "width", "height", "cx", "cy", "r", "rx", "x1", "y1", "x2", "y2")
NODE_CLASSES = ("node", "node-focus", "node-active", "node-muted", "row", "row-muted", "group-focus", "group-ask")
DIM = 0.35                        # 非当前步骤标签的不透明度
DODGE = 0.25                      # 被数据包压住的步骤标签的不透明度
FLOW_SPEED, WAIT_SPEED = 36.0, 14.0   # 虚线流动速度（px/s），按窗口长度量化成整数个周期

# 时间模型（依据见 references/animation.md「时长怎么定」）
ATTN_SHIFT = 0.3        # 视线移到一个新位置要的时间：注意脱离约 0.1s + 眼跳潜伏期约 0.14–0.24s
READ_RATE = 4.0         # 每秒读几个单位（一个汉字或一个英文单词）；年轻成人中文约 270–315 字/分钟，留出看图的余量
SETTLE = 0.6            # 一拍里最后一个变化之后，留给观众看清结果的时间
PERCEIVE = 0.2          # 视线到位后认出「这里变了」的时间
MAX_LAG = 0.3           # 新变化出现时，观众手上还没处理完的积压不超过这么多
SPANNING = ("focus", "flow", "wait")   # 强调类动作：终点跟着时间映射走，仍覆盖原来那几件事
RETIME_SLACK = 0.02
NEAR = 60.0             # 中央加旁中央视野约 2°，屏幕上约 60px（1x）：这么近的变化不用移动视线
MIN_DUR = {"focus": 0.8, "appear": 0.4, "vanish": 0.4, "flip": 0.4, "tween": 0.4, "move": 0.4, "count": 1.0}
PACKET_MIN, PACKET_SPEED = 0.8, 400.0   # 数据包至少 0.8s，速度不超过 400px/s（1x 坐标）
DRAW_MIN, DRAW_SPEED = 0.5, 500.0
SCAN_PER_ROW = 0.4
MAX_MOVING = 2          # 同一时刻运动的数据包：纯追踪约 4 个，边追踪边理解内容时不超过 2 个
HOLD_MIN, HOLD_PER_NODE = 1.5, 0.2      # 终态停留：至少 1.5s，节点多就按每个 0.2s 扫一遍


def q(tag: str) -> str:
    return f"{{{SVG_NS}}}{tag}"


def local(tag: str) -> str:
    return tag.split("}")[-1]


def fmt(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def ease(p: float) -> float:
    p = min(1.0, max(0.0, p))
    return p * p * (3 - 2 * p)


def isnum(v):
    """JSON 里的数字：拒绝 true / false（Python 里 bool 是 int 的子类）、NaN、无穷。"""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def num_or_none(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def fail(errors, **extra):
    print(json.dumps({"ok": False, "errors": errors if isinstance(errors, list) else [errors], **extra}, ensure_ascii=False, indent=2))
    raise SystemExit(1)


class Parser(argparse.ArgumentParser):
    def error(self, message):  # 参数错误也以 JSON 报告
        fail(f"参数错误：{message}", usage=self.format_usage().strip())


# ---------------------------------------------------------------------------
# 样式表与文字框
# ---------------------------------------------------------------------------

RULE = re.compile(r"([^{}]+)\{([^}]*)\}")


def css_rules(text: str) -> dict:
    """.class → (声明字典, 原始声明文本)"""
    out = {}
    for sel, body in RULE.findall(text or ""):
        decl = {}
        for d in body.split(";"):
            if ":" in d:
                k, v = d.split(":", 1)
                decl[k.strip()] = v.strip()
        for s in sel.split(","):
            s = s.strip()
            if s.startswith("."):
                out[s[1:]] = (decl, body.strip())
            elif s == "text":
                out["__text__"] = (decl, body.strip())
    return out


def classes(el) -> list:
    return (el.get("class") or "").split()


CJK = re.compile(r"[⺀-鿿豈-﫿＀-￯　-〿]")
NARROW = set(".,:;!|'il ")


def tokens(s: str) -> list:
    """阅读单位：一个汉字或一个英文单词 / 数字。"""
    return CJK.findall(s or "") + re.findall(r"[A-Za-z0-9#@.%+-]+", s or "")


def read_units(s: str, seen=None) -> int:
    """要读的单位数；给了 seen 就只算没读过的，并把它们记进 seen。"""
    toks = tokens(s)
    if seen is None:
        return len(toks)
    new = [t for t in toks if t not in seen]
    seen.update(new)
    return len(new)


def text_width(s: str, size: float, bold: bool) -> float:
    """按 2026-12 实测的 Inter / 中文字宽估算：中文 1.0em、大写 0.70em、窄字符 0.30em、空格 0.28em、其余 0.56em。"""
    em = 0.0
    for ch in s:
        if CJK.match(ch):
            em += 1.0
        elif ch == " ":
            em += 0.28
        elif ch in NARROW:
            em += 0.30
        elif "A" <= ch <= "Z":
            em += 0.70
        else:
            em += 0.56
    return em * size * (1.04 if bold else 1.0)


# ---------------------------------------------------------------------------
# 路径
# ---------------------------------------------------------------------------

class PathError(Exception):
    pass


TOKEN = re.compile(r"[A-Za-z]|-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?")


def sample_path(d: str) -> list:
    """M/L/H/V/Q/C/Z（含相对写法）采样成折线；A/S/T 拒绝。"""
    toks = TOKEN.findall(d or "")
    if not toks:
        raise PathError("路径为空")
    pts, i, cmd = [], 0, None
    cx = cy = sx = sy = 0.0

    def num():
        nonlocal i
        if i >= len(toks) or toks[i].isalpha():
            raise PathError(f"命令 {cmd} 缺少参数")
        v = float(toks[i]); i += 1
        return v

    def line_to(x, y):
        nonlocal cx, cy
        n = max(1, int(math.hypot(x - cx, y - cy)))
        pts.extend((cx + (x - cx) * k / n, cy + (y - cy) * k / n) for k in range(1, n + 1))
        cx, cy = x, y

    def curve(f, approx):
        nonlocal cx, cy
        n = max(8, int(approx))
        for k in range(1, n + 1):
            pts.append(f(k / n))
        cx, cy = pts[-1]

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]; i += 1
            if cmd in "AaSsTt":
                raise PathError(f"不支持的命令 {cmd}（只支持 M L H V Q C Z）")
            if cmd not in "MmLlHhVvQqCcZz":
                raise PathError(f"未知命令 {cmd}")
        elif cmd is None:
            raise PathError("路径没有以命令开头")
        rel = cmd.islower()
        c = cmd.upper()
        if c == "Z":
            line_to(sx, sy); cmd = None if i >= len(toks) else cmd
            continue
        ox, oy = (cx, cy) if rel else (0.0, 0.0)
        if c == "M":
            cx, cy = ox + num(), oy + num(); sx, sy = cx, cy
            pts.append((cx, cy)); cmd = "l" if rel else "L"
        elif c == "L":
            x, y = ox + num(), oy + num(); line_to(x, y)
        elif c == "H":
            line_to((cx if rel else 0.0) + num(), cy)
        elif c == "V":
            line_to(cx, (cy if rel else 0.0) + num())
        elif c == "Q":
            x1, y1, x, y = ox + num(), oy + num(), ox + num(), oy + num()
            p0 = (cx, cy)
            curve(lambda t: ((1-t)**2*p0[0] + 2*(1-t)*t*x1 + t*t*x, (1-t)**2*p0[1] + 2*(1-t)*t*y1 + t*t*y),
                  math.hypot(x1 - cx, y1 - cy) + math.hypot(x - x1, y - y1))
        elif c == "C":
            x1, y1, x2, y2, x, y = (ox + num(), oy + num(), ox + num(), oy + num(), ox + num(), oy + num())
            p0 = (cx, cy)
            curve(lambda t: ((1-t)**3*p0[0] + 3*(1-t)**2*t*x1 + 3*(1-t)*t*t*x2 + t**3*x,
                             (1-t)**3*p0[1] + 3*(1-t)**2*t*y1 + 3*(1-t)*t*t*y2 + t**3*y),
                  math.hypot(x1 - cx, y1 - cy) + math.hypot(x2 - x1, y2 - y1) + math.hypot(x - x2, y - y2))
    if len(pts) < 2:
        raise PathError("路径少于两个点")
    return pts


class Polyline:
    def __init__(self, pts):
        self.pts = pts
        self.cum = [0.0]
        for a, b in zip(pts, pts[1:]):
            self.cum.append(self.cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.length = self.cum[-1]

    def at(self, f: float):
        target = min(1.0, max(0.0, f)) * self.length
        lo, hi = 0, len(self.cum) - 1
        while lo < hi - 1:
            mid = (lo + hi) // 2
            if self.cum[mid] <= target:
                lo = mid
            else:
                hi = mid
        seg = self.cum[hi] - self.cum[lo]
        u = (target - self.cum[lo]) / seg if seg else 0.0
        (x0, y0), (x1, y1) = self.pts[lo], self.pts[hi]
        return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u


# ---------------------------------------------------------------------------
# 载入：SVG + 时间线 → 场景
# ---------------------------------------------------------------------------

class Scene:
    def __init__(self, svg_path: Path, tl_path: Path):
        self.errors, self.warnings = [], []
        self.svg_path, self.tl_path = svg_path, tl_path
        try:
            self.tree = ET.parse(svg_path)
        except (ET.ParseError, OSError) as e:
            fail(f"读不了 SVG {svg_path}：{e}")
        try:
            self.tl = json.loads(tl_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            fail(f"读不了时间线 {tl_path}：{e}")
        if not isinstance(self.tl, dict):
            fail("时间线应为 JSON 对象")
        self.root = self.tree.getroot()
        try:
            vb = [float(v) for v in self.root.get("viewBox", "").replace(",", " ").split()]
            if vb and len(vb) != 4:
                fail("SVG viewBox 需要四个数字")
            self.width, self.height = vb[2:] if vb else (float(self.root.get("width", 0)), float(self.root.get("height", 0)))
        except ValueError:
            fail("请用数字指定 SVG viewBox 或宽高")
        if any(not math.isfinite(v) for v in vb) or not all(isnum(n) and n > 0 for n in (self.width, self.height)):
            fail("请提供有效的 SVG viewBox 或正数宽高")
        self._inject_classes()
        self.ids = {el.get("id"): el for el in self.root.iter() if el.get("id")}
        self.paths = {}
        self._compile()

    # 样式表：缺动画要用的 class 就从模板补
    def _inject_classes(self):
        style = next(self.root.iter(q("style")), None)
        if style is None:
            style = ET.Element(q("style")); style.text = ""; self.root.insert(0, style)
        self.css = css_rules(style.text)
        tpl = css_rules(next(ET.parse(TEMPLATE).getroot().iter(q("style"))).text)
        missing = [c for c in ANIM_CLASSES + ("row",) if c not in self.css and c in tpl]
        if missing:
            # 模板是橙色一族；图换过强调色时，把补进来的声明翻译成图自己的那一族（认不出就按橙色补）
            fams = accent_families(style.text or "")
            fam = fams[0] if len(fams) == 1 else DEFAULT_ACCENT
            if len(fams) > 1:
                self.warnings.append({"code": "accent_ambiguous", "ids": [], "t": [0, 0],
                                      "message": f"样式表里同时有 {' 和 '.join(fams)} 两族强调色，补进来的 {', '.join(missing)} 按橙色补；"
                                                 "先用 palette.py accent 把图统一成一族"})
            def translate(decl):
                for r in ROLES:
                    decl = re.sub(re.escape(ACCENTS[DEFAULT_ACCENT][r]), ACCENTS[fam][r], decl, flags=re.I)
                return decl
            style.text = (style.text or "") + "".join(f"\n    .{c} {{ {translate(tpl[c][1])} }}" for c in missing) + "\n  "
            self.css = css_rules(style.text)
        self.injected = missing

    def font_of(self, el):
        size, bold = 11.0, False
        for c in classes(el):
            decl = self.css.get(c, ({}, ""))[0]
            if "font-size" in decl:
                size = float(re.sub(r"[^\d.]", "", decl["font-size"]) or size)
            if decl.get("font-weight") in ("700", "bold"):
                bold = True
        if el.get("font-size"):
            size = float(re.sub(r"[^\d.]", "", el.get("font-size")) or size)
        return size, bold

    def dash_len(self, el):
        for c in classes(el):
            da = self.css.get(c, ({}, ""))[0].get("stroke-dasharray")
            if da:
                return sum(float(v) for v in re.split(r"[\s,]+", da.strip()) if v)
        return None

    def text_boxes(self, el):
        """el（text 或含 text 的组）里每个 text 的估算框 (x0, y0, x1, y1)。"""
        boxes = []
        for t in ([el] if local(el.tag) == "text" else list(el.iter(q("text")))):
            s = "".join(t.itertext())
            if not s.strip() or t.get("x") is None:
                continue
            size, bold = self.font_of(t)
            for sub in t.iter(q("tspan")):
                s2, b2 = self.font_of(sub)
                size, bold = max(size, s2), bold or b2
            w = text_width(s, size, bold)
            x, y = float(t.get("x")), float(t.get("y", 0))
            anchor = t.get("text-anchor", "start")
            x0 = x - w / 2 if anchor == "middle" else x - w if anchor == "end" else x
            boxes.append((x0, y - 0.8 * size, x0 + w, y + 0.25 * size))
        return boxes

    def glyphs_of(self, el):
        return [x for x in el.iter() if "glyph" in classes(x)]

    def rect_of(self, el):
        """el 本身是 rect 就用它；是组就挑节点框（跳过光晕之类的装饰）。"""
        if local(el.tag) == "rect":
            return el
        rects = list(el.iter(q("rect")))
        for r in rects:
            if set(classes(r)) & (set(NODE_CLASSES) | {"panel"}):
                return r
        return next((r for r in rects if "halo" not in classes(r)), rects[0] if rects else None)

    # ---- 校验 + 编译 ----
    def _compile(self):
        tl, E = self.tl, self.errors
        self.fps = tl.get("fps", 20)
        if self.fps not in FPS_OK:
            E.append(f"fps 只能是 {' 或 '.join(map(str, FPS_OK))}（GIF 帧时长是整数个 1/100 秒），现在是 {self.fps}")
            self.fps = 20
        unknown = set(tl) - {"fps", "pace", "initial", "steps", "ambient", "beats", "hold", "reset"}
        if unknown:
            E.append(f"未知的顶层字段：{', '.join(sorted(unknown))}")
        # pace：所有时长统一乘以它（>1 变慢），调整快慢不用逐个改数字
        self.pace = self._num(tl.get("pace", 1.0), "pace", lo=0.1)
        self.hold = self._num(tl.get("hold", 0.8), "hold", lo=0) * self.pace
        self.reset = self._num(tl.get("reset", 0.6), "reset", lo=0) * self.pace

        # steps：步骤 → 标签 id
        self.steps = {}
        steps = tl.get("steps") or {}
        if not isinstance(steps, dict):
            E.append("steps 应为对象：{步骤名: [标签 id, …]}"); steps = {}
        for k, ids in steps.items():
            if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
                E.append(f"steps.{k} 应为 id 列表"); continue
            for i in ids:
                if i not in self.ids:
                    E.append(f"steps.{k}：元素 {i} 不在 SVG 里")
            self.steps[str(k)] = [i for i in ids if i in self.ids]
        self.labels = [i for ids in self.steps.values() for i in ids]

        beats = tl.get("beats")
        if not isinstance(beats, list) or not beats:
            E.append("beats 应为非空列表"); beats = []
        self.beats, t = [], 0.0
        for bi, b in enumerate(beats):
            where = f"beats[{bi}]"
            if not isinstance(b, dict):
                E.append(f"{where} 应为对象"); continue
            if not isinstance(b.get("note"), str) or not b["note"].strip():
                E.append(f"{where}：缺少 note（一句话说明这一拍在讲什么）")
            dur = self._num(b.get("dur"), f"{where}.dur", lo=0.05) * self.pace
            step = b.get("step")
            if step is not None and str(step) not in self.steps:
                E.append(f"{where}：step {step} 没有在 steps 里登记")
            acts = b.get("actions", [])
            if not isinstance(acts, list):
                E.append(f"{where}.actions 应为列表"); acts = []
            self.beats.append({"t0": t, "t1": t + dur, "dur": dur, "note": b.get("note", ""), "step": None if step is None else str(step), "actions": acts})
            t += dur
        self.body = t
        self.T = self.body + self.hold + self.reset
        self.frames = max(1, round(self.T * self.fps))

        # 动作
        self.transients, self.segs, self.initial = [], {}, {}
        self._initial()
        for bi, b in enumerate(self.beats):
            b["acts"] = []
            self._beat = b
            for ai, a in enumerate(b["actions"]):
                self._action(a, f"beats[{bi}].actions[{ai}]", b["t0"], b["dur"])
        self._beat = None
        ambient = self.tl.get("ambient", [])
        if not isinstance(ambient, list):
            E.append("ambient 应为动作列表")
            ambient = []
        for ai, a in enumerate(ambient):
            if isinstance(a, dict) and a.get("do") in PERSISTENT:
                E.append(f"ambient[{ai}]：ambient 只放瞬时动作（{', '.join(TRANSIENT)}），{a.get('do')} 是持久动作")
                continue
            self._action(a, f"ambient[{ai}]", 0.0, self.T, ambient=True)
        # reset：所有持久属性在最后一段回到初值
        r0 = self.body + self.hold
        for key, segs in self.segs.items():
            segs.sort(key=lambda s: s["t0"])
            segs.append({"t0": r0, "t1": self.T, "to": self.initial[key], "kind": "face" if key[1] == "face" else "lerp"})
        self._label_targets()

    def _num(self, v, where, lo=None):
        if not isnum(v):
            self.errors.append(f"{where} 应为数字"); return 0.0
        if lo is not None and v < lo:
            self.errors.append(f"{where} 不能小于 {lo}"); return float(lo)
        return float(v)

    def _initial(self):
        self.init_over = {}
        initial = self.tl.get("initial") or {}
        if not isinstance(initial, dict):
            self.errors.append("initial 应为对象：{元素 id: {字段: 值}}"); initial = {}
        for i, over in initial.items():
            if i not in self.ids:
                self.errors.append(f"initial：元素 {i} 不在 SVG 里"); continue
            if not isinstance(over, dict):
                self.errors.append(f"initial.{i} 应为对象"); continue
            el = self.ids[i]
            n_err = len(self.errors)
            for k, v in over.items():
                if k == "show" and not isinstance(v, bool):
                    self.errors.append(f"initial.{i}.show 应为 true / false")
                elif k in ("text", "class") and not isinstance(v, str):
                    self.errors.append(f"initial.{i}.{k} 应为字符串")
                elif k in ("text",) and (local(el.tag) != "text" or len(el)):
                    self.errors.append(f"initial.{i}.text：{i} 不是单行 text")
                elif k not in ("show", "text", "class", "dx", "dy") and k not in TWEEN_ATTRS:
                    self.errors.append(f"initial.{i}：不认识的字段 {k}")
                elif (k in ("dx", "dy") or k in TWEEN_ATTRS) and not isnum(v):
                    self.errors.append(f"initial.{i}.{k} 应为数字")
                elif k in TWEEN_ATTRS and not isnum(num_or_none(el.get(k))):
                    self.errors.append(f"initial.{i}.{k}：{i} 没有数值属性 {k}")
            if len(self.errors) == n_err:     # 有错的不收，免得后面拿坏值去算
                self.init_over[i] = over
        for i, over in self.init_over.items():
            for k in over:
                prop = {"show": "opacity", "text": "face", "class": "face", "dx": "move", "dy": "move"}.get(k, f"attr:{k}")
                if prop.startswith("attr:") and k not in TWEEN_ATTRS:
                    continue
                if prop == "face" and local(self.ids[i].tag) != "text" and k == "text":
                    continue
                self._track(i, prop)

    def _track(self, i, prop, kind="lerp"):
        key = (i, prop)
        if key not in self.segs:
            el, over = self.ids[i], self.init_over.get(i, {})
            if prop == "opacity":
                v = 1.0 if over.get("show", True) else 0.0
            elif prop in ("slide", "move"):
                v = (float(over.get("dx", 0)), float(over.get("dy", 0))) if prop == "move" else (0.0, 0.0)
            elif prop == "face":
                v = (over.get("text", el.text), over.get("class", el.get("class") or ""))
            elif prop == "drawn":
                v = 1.0 if over.get("show", False) else 0.0
            else:  # attr:<name>
                name = prop[5:]
                v = float(over.get(name, el.get(name)))
            self.initial[key] = v
            self.segs[key] = []
        return self.segs[key]

    def _action(self, a, where, t0, beat_dur, ambient=False):
        E = self.errors
        if not isinstance(a, dict) or a.get("do") not in ACTIONS:
            E.append(f"{where}：不认识的动作 {a.get('do') if isinstance(a, dict) else a!r}（可用：{', '.join(ACTIONS)}）"); return
        do = a["do"]
        where = f"{where} {do}"
        for key in ("id", "path", "route", "label", "text", "class", "format"):
            if key in a and not isinstance(a[key], str):
                E.append(f"{where}：{key} 应为字符串"); return
        if "ids" in a and not (isinstance(a["ids"], list) and all(isinstance(i, str) for i in a["ids"])):
            E.append(f"{where}：ids 应为 id 字符串的列表"); return
        at = a.get("at", 0.0)
        if not isnum(at) or ("dur" in a and not isnum(a["dur"])):
            E.append(f"{where}：at 应 ≥ 0、dur 应 > 0"); return
        k = 1.0 if ambient else self.pace      # ambient 的窗口本来就是整轮
        at = at * k
        dur = a["dur"] * k if "dur" in a else beat_dur - at
        if at < 0 or dur <= 0:
            E.append(f"{where}：at 应 ≥ 0、dur 应 > 0"); return
        if at + dur > beat_dur + 1e-6:
            E.append(f"{where}：at + dur = {fmt((at + dur) / k)} 超出本拍时长 {fmt(beat_dur / k)}"); return
        w0, w1 = t0 + at, t0 + at + dur
        if not ambient and getattr(self, "_beat", None) is not None:
            self._beat["acts"].append(self._timing(a, do, at, dur))

        def need(key, kinds=None):
            i = a.get(key)
            if i not in self.ids:
                E.append(f"{where}：元素 {i} 不在 SVG 里"); return None
            if kinds and local(self.ids[i].tag) not in kinds:
                E.append(f"{where}：{i} 应是 {' / '.join(kinds)}，实际是 {local(self.ids[i].tag)}"); return None
            return i

        def path_of(i):
            if i not in self.paths:
                try:
                    self.paths[i] = Polyline(sample_path(self.ids[i].get("d")))
                except PathError as e:
                    E.append(f"{where}：路径 {i} 走不了：{e}"); return None
            return self.paths[i]

        if do == "focus":
            i = need("id")
            if i and self.rect_of(self.ids[i]) is None and not self.glyphs_of(self.ids[i]):
                E.append(f"{where}：{i} 里没有 rect 也没有人形，focus 需要节点组（g，含 rect 和名字 text）、rect，或人形组（含 class=\"glyph\" 的元素）"); return
            if i:
                self.transients.append({"do": do, "id": i, "w": (w0, w1)})
        elif do in ("flow", "draw"):
            i = need("id", ("path",))
            if i and path_of(i):
                if do == "flow":
                    self.transients.append({"do": do, "id": i, "w": (w0, w1)})
                else:
                    self._track(i, "drawn").append({"t0": w0, "t1": w1, "to": 1.0, "kind": "lerp"})
        elif do == "packet":
            label = a.get("label")
            if label is not None and not isinstance(label, str):
                E.append(f"{where}：label 应为字符串"); return
            if "route" in a:
                try:
                    poly = Polyline(sample_path(a["route"])); ref = "route"
                except PathError as e:
                    E.append(f"{where}：route 走不了：{e}"); return
            else:
                i = need("path", ("path",))
                if not i:
                    return
                poly = path_of(i); ref = i
                if not poly:
                    return
            w = text_width(label, 10.5, True) + 16 if label else 10   # 药丸宽度；圆点按本体直径（光晕不算）
            if label and poly.length < w + 20:
                self.warnings.append({"code": "short_edge", "ids": [ref], "t": [round(w0, 2), round(w1, 2)],
                                      "message": f"{ref} 长 {fmt(poly.length)}px，放不下「{label}」（约 {fmt(w)}px），建议改成圆点（去掉 label）或换更长的路线"})
            self.transients.append({"do": do, "poly": poly, "ref": ref, "label": label, "pw": w, "ph": 18 if label else 10, "w": (w0, w1)})
        elif do == "scan":
            ids = a.get("ids")
            if not isinstance(ids, list) or not ids:
                E.append(f"{where}：ids 应为非空列表"); return
            bad = [i for i in ids if i not in self.ids]
            if bad:
                E.append(f"{where}：元素 {', '.join(map(str, bad))} 不在 SVG 里"); return
            self.transients.append({"do": do, "ids": ids, "w": (w0, w1)})
        elif do == "wait":
            i = need("id")
            if i:
                self.transients.append({"do": do, "id": i, "w": (w0, w1)})
        elif do in ("appear", "vanish"):
            i = need("id")
            how = a.get("from" if do == "appear" else "to", "fade")
            if how not in SLIDE:
                E.append(f"{where}：{'from' if do == 'appear' else 'to'} 只能是 {', '.join(SLIDE)}"); return
            if not i:
                return
            op = self._track(i, "opacity")
            off = SLIDE[how]
            slide = self._track(i, "slide")
            if do == "appear" and not op and "show" not in self.init_over.get(i, {}):
                self.initial[(i, "opacity")] = 0.0      # appear 的意思就是之前不在
                self.initial[(i, "slide")] = off        # 起点就停在滑入的起始偏移，reset 也退回这里
            op.append({"t0": w0, "t1": w1, "to": 1.0 if do == "appear" else 0.0, "kind": "lerp"})
            slide.append({"t0": w0, "t1": w1, "to": (0.0, 0.0) if do == "appear" else off,
                                            "from": off if do == "appear" else None, "kind": "lerp"})
        elif do in ("flip", "count"):
            i = need("id", ("text",))
            if not i:
                return
            el = self.ids[i]
            if len(el):
                E.append(f"{where}：{i} 含子元素（tspan），{do} 只支持单行 text"); return
            tr = self._track(i, "face", "face")
            if do == "flip":
                if "text" not in a and "class" not in a:
                    E.append(f"{where}：至少给 text 或 class 之一"); return
                tr.append({"t0": w0, "t1": w1, "to": (a.get("text"), a.get("class")), "kind": "face"})
            else:
                fr, to, form = a.get("from"), a.get("to"), a.get("format", "{n}")
                if not all(isinstance(v, int) and not isinstance(v, bool) for v in (fr, to)) or to <= fr:
                    E.append(f"{where}：from / to 应为整数且 to > from"); return
                if "{n}" not in form:
                    E.append(f"{where}：format 里要有 {{n}}"); return
                if not tr and "text" not in self.init_over.get(i, {}):
                    # 计数的意思就是从 from 数起：开头显示 from，而不是 SVG 里的终值（与 appear 自动隐藏同理）
                    self.initial[(i, "face")] = (form.replace("{n}", str(fr)), self.initial[(i, "face")][1])
                step = dur / (to - fr)
                for k, n in enumerate(range(fr + 1, to + 1)):
                    s0 = w0 + k * step
                    tr.append({"t0": s0, "t1": s0 + min(0.15, step), "to": (form.replace("{n}", str(n)), a.get("class")), "kind": "face"})
        elif do == "tween":
            i = need("id")
            to = a.get("to")
            if not isinstance(to, dict) or not to:
                E.append(f"{where}：to 应为 {{属性: 数值}}"); return
            if not i:
                return
            for k, v in to.items():
                if k not in TWEEN_ATTRS:
                    E.append(f"{where}：{k} 不能 tween（可用：{', '.join(TWEEN_ATTRS)}）"); continue
                try:
                    float(self.ids[i].get(k))
                except (TypeError, ValueError):
                    E.append(f"{where}：{i} 没有数值属性 {k}"); continue
                if not isnum(v):
                    E.append(f"{where}：{k} 的目标值应为数字"); continue
                self._track(i, f"attr:{k}").append({"t0": w0, "t1": w1, "to": float(v), "kind": "lerp"})
        elif do == "move":
            i = need("id")
            dx, dy = a.get("dx", 0), a.get("dy", 0)
            if not all(isnum(v) for v in (dx, dy)):
                E.append(f"{where}：dx / dy 应为数字"); return
            if i:
                self._track(i, "move").append({"t0": w0, "t1": w1, "to": (float(dx), float(dy)), "kind": "lerp"})

    def _timing(self, a, do, at, dur):
        """这个动作的最低时长、带来的新文字（阅读单位）、作用的位置。"""
        el = self.ids.get(a.get("id") or a.get("path"))
        text, need = "", MIN_DUR.get(do, 0.0)
        def poly_of(d):
            try:
                return Polyline(sample_path(d))
            except PathError:
                return None
        poly = None
        if do == "packet":
            if "path" in a and a["path"] in self.ids:
                poly = self.paths.get(a["path"]) or poly_of(self.ids[a["path"]].get("d"))
            elif "route" in a:
                poly = poly_of(a["route"])
            need = max(PACKET_MIN, (poly.length / PACKET_SPEED) if poly else 0)
            text = a.get("label") or ""
        elif do == "draw" and a.get("id") in self.ids:
            poly = self.paths.get(a["id"]) or poly_of(self.ids[a["id"]].get("d"))
            if poly:
                need = max(DRAW_MIN, poly.length / DRAW_SPEED)
        elif do == "scan":
            need = SCAN_PER_ROW * len(a.get("ids") or [])
        elif do == "appear" and el is not None:
            text = " ".join("".join(x.itertext()) for x in el.iter(q("text"))) if local(el.tag) != "text" else "".join(el.itertext())
        elif do in ("flip", "count"):
            text = a.get("text") or (a.get("format", "").replace("{n}", str(a.get("to", ""))) if do == "count" else "")
        place = self.place_of(a.get("id") or a.get("path")) if (a.get("id") or a.get("path")) else (a.get("route") or ",".join(a.get("ids") or []))
        if do == "packet" and poly:
            pt, end = poly.pts[0], poly.pts[-1]
        else:
            pt = end = self.point_of(a.get("id") or (a.get("ids") or [None])[0])
        return {"do": do, "at": at, "dur": dur, "need": need, "text": text, "place": place, "pt": pt, "end": end,
                "watch": do not in ("flow", "wait")}

    def point_of(self, i):
        """元素的视线落点：节点框或文字框的中心。"""
        el = self.ids.get(i) if i else None
        if el is None:
            return None
        r = self.rect_of(el) if local(el.tag) in ("g", "rect") else None
        if r is not None:
            return (float(r.get("x", 0)) + float(r.get("width", 0)) / 2, float(r.get("y", 0)) + float(r.get("height", 0)) / 2)
        bx = self.text_boxes(el)
        if bx:
            return ((min(b[0] for b in bx) + max(b[2] for b in bx)) / 2, (min(b[1] for b in bx) + max(b[3] for b in bx)) / 2)
        g = [x for x in el.iter() if x.get("cx")]
        return (float(g[0].get("cx")), float(g[0].get("cy"))) if g else None

    def place_of(self, i):
        """视线落点：元素所在的最近一个带 id 的组（同一行、同一个节点里的变化算一处）。"""
        if not hasattr(self, "_parent"):
            self._parent = {c: p for p in self.root.iter() for c in p}
        el, best = self.ids.get(i), i
        e = self._parent.get(el)
        while e is not None and e is not self.root:
            if local(e.tag) == "g" and e.get("id"):
                best = e.get("id")
                break
            e = self._parent.get(e)
        return best

    def beat_need(self, b, prev_step, state):
        """模拟一位观众看这一拍，按需把变化往后推（时间扭曲），返回 (建议时长, 分项)。

        观众一次处理一件事：视线移到新位置（ATTN_SHIFT；同一个组里或离当前视线不到 NEAR 的不用移）、
        认出变化（PERCEIVE）；数据包要看清从哪到哪（至少 PACKET_MIN）并读完上面没读过的字（READ_RATE），
        看完视线停在终点。留在画面上的字（节点名、标签、新长出的行、翻转后的状态）不计阅读时间。
        同一时刻、同一位置的几个变化算一件；同一时刻出现的变化保持同时；某组变化出现时观众还积压超过 MAX_LAG，就把它推后到刚好不掉队，
        原本够宽的间隔不动。动作的终点按同一条时间映射走，再补到各自的最低时长；拍尾留 SETTLE。
        state 记着读过的字词和视线位置，按拍的顺序往下传。"""
        acts = [x for x in b.get("acts", [])]
        events = [x for x in acts if x["watch"]]
        if b["step"] is not None and b["step"] != prev_step:
            label = " ".join("".join(t.itertext()) for i in self.steps.get(b["step"], []) for t in self.ids[i].iter(q("text")))
            ids = self.steps.get(b["step"], [])
            pt = self.point_of(ids[0]) if ids else None
            # 步骤切换发生在拍首、排在本拍动作之前（单独一组），后面的动作需要时稍微让一让
            events = [{"do": "step", "at": -1e-3, "dur": 0.0, "need": 0.0, "text": label, "place": f"step:{b['step']}", "pt": pt, "end": pt}] + events
        events.sort(key=lambda x: x["at"])
        seen = set(state["seen"])
        gaze, place = state["place"], None

        def shift(x):
            if place is not None and x["place"] == place:
                return 0.0
            if gaze is None or x["pt"] is None:
                return ATTN_SHIFT
            return 0.0 if math.hypot(gaze[0] - x["pt"][0], gaze[1] - x["pt"][1]) < NEAR else ATTN_SHIFT

        groups = []
        for x in events:   # 同一时刻出现的算一组
            if groups and abs(groups[-1][0] - x["at"]) < 1e-6:
                groups[-1][1].append(x)
            else:
                groups.append([x["at"], [x]])
        knots, free, last_old, last_new, reads = [(0.0, 0.0)], 0.0, -1e-3, 0.0, 0
        for at, xs in groups:
            if at <= 1e-6:
                new_at = 0.0     # 拍首（步骤切换、铺满整拍的强调、at=0 的动作）随拍开始，不能推；只累积观众的处理成本，后面的变化去让
            else:
                kept = last_new + (at - last_old)
                # 观众积压超过 MAX_LAG 才推后；留 RETIME_SLACK 的余量，免得取整到 0.01 后下一轮又推一点
                new_at = free - MAX_LAG if free - MAX_LAG > kept + RETIME_SLACK else kept
            t = max(new_at, free)
            buckets = {}            # 同一时刻、同一位置的几个变化会被一起看到，算一件（成本取最大）
            for x in xs:
                buckets.setdefault(x["place"], []).append(x)
            for same in buckets.values():
                costs_here = []
                for x in same:
                    r = read_units(x["text"], seen) / READ_RATE if x["do"] == "packet" else 0.0
                    reads += round(r * READ_RATE)
                    costs_here.append(max(PACKET_MIN, PERCEIVE + r) if x["do"] == "packet" else PERCEIVE)
                t += shift(same[0]) + max(costs_here)
                last = same[-1]
                gaze, place = (next((x["end"] for x in same if x["do"] == "packet" and x["end"]), None) or last["end"] or gaze), last["place"]
            free = t
            knots.append((at, new_at))
            last_old, last_new = at, new_at
        warp = lambda t0: next((n0 + (t0 - o0) for o0, n0 in reversed(knots) if t0 >= o0 - 1e-9), t0)
        def new_dur(x):   # 强调类跟着映射走；有自身时长的（数据包、状态变化……）只补到最低时长，不拖慢
            return max(x["need"], warp(x["at"] + x["dur"]) - warp(x["at"]) if x["do"] in SPANNING else x["dur"])
        def end_of(x):   # 铺满整拍的强调动作就以拍长为准，不随映射往后推（否则反复分配会越推越长）
            if x["do"] in SPANNING and x["at"] < 1e-6 and x["dur"] >= b["dur"] - 1e-6:
                return max(x["need"], b["dur"])
            return warp(x["at"]) + new_dur(x)
        ends = [end_of(x) for x in acts]
        total = max([b["dur"], free + SETTLE] + ends)   # 拍尾：处理完最后一件后留 SETTLE
        state["seen"], state["place"] = seen, gaze
        stretch = total / b["dur"] if b["dur"] else 1.0
        return total, {"events": len(events), "new_read_units": reads, "factor": round(stretch, 2), "warp": warp, "new_dur": new_dur}

    def hold_need(self):
        nodes = sum(1 for r in self.root.iter(q("rect")) if set(classes(r)) & set(NODE_CLASSES))
        return max(HOLD_MIN, HOLD_PER_NODE * nodes)

    def timing(self):
        """时间模型的检查：动作太快、拍太短、同时运动的数据包太多、终态停留太短。"""
        prev = self.beats[-1]["step"] if self.beats else None
        state = {"seen": set(), "place": None}
        for bi, b in enumerate(self.beats):
            for x in b.get("acts", []):
                if x["need"] and x["dur"] < x["need"] * 0.95:
                    self.warnings.append({"code": "too_fast", "ids": [x["place"]], "t": [round(b["t0"] + x["at"], 2), round(b["t0"] + x["at"] + x["dur"], 2)],
                                          "message": f"beats[{bi}] 的 {x['do']} 只有 {fmt(x['dur'])}s，至少要 {fmt(x['need'])}s：观众的视线还没到，它就结束了"})
            need, parts = self.beat_need(b, prev, state)
            if b["dur"] < need * 0.95:
                self.warnings.append({"code": "beat_too_short", "ids": [f"beats[{bi}]"], "t": [round(b["t0"], 2), round(b["t1"], 2)],
                                      "message": f"beats[{bi}] 只有 {fmt(b['dur'])}s，建议 {fmt(need)}s（{parts['events']} 件要看的事、{parts['new_read_units']} 个新字词）；可以跑 retime 自动分配"})
            prev = b["step"]
        moving = []
        for n in range(self.frames):
            t = n * self.T / self.frames
            k = 0
            for tr in self.transients:
                if tr["do"] == "packet" and tr["w"][0] <= t <= tr["w"][1]:
                    u = (t - tr["w"][0]) / (tr["w"][1] - tr["w"][0])
                    k += min(u / 0.10, (1 - u) / 0.15) >= 0.5
            if k > MAX_MOVING:
                moving.append(t)
        if moving:
            self.warnings.append({"code": "too_many_moving", "ids": [], "t": [round(moving[0], 2), round(moving[-1], 2)],
                                  "message": f"有 {fmt(moving[0])}–{fmt(moving[-1])}s 同时运动的数据包超过 {MAX_MOVING} 个，观众跟不过来：错开它们"})
        hn = self.hold_need()
        if self.hold < hn * 0.95:
            self.warnings.append({"code": "hold_too_short", "ids": [], "t": [round(self.body, 2), round(self.body + self.hold, 2)],
                                  "message": f"终态只停 {fmt(self.hold)}s，建议 {fmt(hn)}s，让观众把全图扫一遍"})

    def _label_targets(self):
        """每段的步骤标签目标不透明度；reset 段过渡回第一拍的状态，保证首尾一致。"""
        def target(step):
            return {i: (1.0 if step is None or i in self.steps.get(step, []) else DIM) for i in self.labels}
        first = target(self.beats[0]["step"]) if self.beats else {}
        segs, prev = [], first
        for b in self.beats:
            tg = target(b["step"]); segs.append((b["t0"], b["t1"], prev, tg, 0.25)); prev = tg
        segs.append((self.body, self.body + self.hold, prev, prev, 0.0))
        segs.append((self.body + self.hold, self.T, prev, first, max(self.reset, 1e-6)))
        self.label_segs = segs

    # ---- 某时刻的状态 ----
    def value(self, key, t):
        v = self.initial[key]
        for s in self.segs[key]:
            if t < s["t0"] or (s["t1"] <= s["t0"] and t <= s["t0"]):
                break   # 零长度的段只在它之后生效：reset 为 0 时 t=T 仍停在终态，首尾检查才能发现跳变
            start = s.get("from") if s.get("from") is not None else v
            p = (t - s["t0"]) / (s["t1"] - s["t0"]) if s["t1"] > s["t0"] else 1.0
            if s["kind"] == "face":
                to = (s["to"][0] if s["to"][0] is not None else v[0], s["to"][1] if s["to"][1] is not None else v[1])
                if p < 1:
                    return ("cross", v, to, ease(p))
                v = to
            else:
                e = ease(p)
                if isinstance(v, tuple):
                    v = tuple(a + (b - a) * e for a, b in zip(start, s["to"]))
                else:
                    v = start + (s["to"] - start) * e
                if p < 1:
                    return v
        return v

    def label_opacity(self, i, t):
        for t0, t1, prev, tg, trans in self.label_segs:
            if t0 <= t < t1 or (t >= self.T and t1 >= self.T):
                p = ease((t - t0) / trans) if trans > 0 else 1.0
                return prev[i] + (tg[i] - prev[i]) * p
        return 1.0

    # ---- 一帧 ----
    def frame(self, t: float, collect=None) -> str:
        root = copy.deepcopy(self.root)
        ids = {el.get("id"): el for el in root.iter() if el.get("id")}
        parent = {c: p for p in root.iter() for c in p}

        def wrap(el, opacity=None, tx=0.0, ty=0.0):
            p = parent[el]; idx = list(p).index(el)
            g = ET.Element(q("g"))
            if opacity is not None:
                g.set("opacity", fmt(opacity))
            if abs(tx) > 1e-6 or abs(ty) > 1e-6:
                g.set("transform", f"translate({fmt(tx)},{fmt(ty)})")
            p.remove(el); g.append(el); p.insert(idx, g)
            parent[el], parent[g] = g, p
            return g

        def insert_near(ref, new, after=True):
            p = parent[ref]; idx = list(p).index(ref) + (1 if after else 0)
            p.insert(idx, new); parent[new] = p

        # 持久属性
        by_id = {}
        for (i, prop) in self.segs:
            by_id.setdefault(i, []).append(prop)
        for i, props in by_id.items():
            el = ids[i]
            for prop in props:
                if prop.startswith("attr:"):
                    el.set(prop[5:], fmt(self.value((i, prop), t)))
            if "drawn" in props:
                d = self.value((i, "drawn"), t)
                L = self.paths[i].length
                if d < 0.999:
                    el.set("style", f"stroke-dasharray:{fmt(L)} {fmt(L)};stroke-dashoffset:{fmt(L * (1 - d))}")
                    el.attrib.pop("marker-end", None); el.attrib.pop("marker-start", None)
            op = self.value((i, "opacity"), t) if "opacity" in props else 1.0
            sx, sy = self.value((i, "slide"), t) if "slide" in props else (0.0, 0.0)
            mx, my = self.value((i, "move"), t) if "move" in props else (0.0, 0.0)
            if op < 0.999 or abs(sx + mx) > 1e-6 or abs(sy + my) > 1e-6:
                wrap(el, op if op < 0.999 else None, sx + mx, sy + my)
            if "face" in props:
                f = self.value((i, "face"), t)
                if f[0] == "cross" and f[3] < 0.001:
                    f = f[1]          # 交叉淡化刚开始：和旧样子一致，不生成看不见的副本
                elif f[0] == "cross" and f[3] > 0.999:
                    f = f[2]
                if f[0] == "cross":
                    _, old, new, p = f
                    if old[0] is not None: el.text = old[0]
                    if old[1]: el.set("class", old[1])
                    twin = copy.deepcopy(el); twin.attrib.pop("id", None)
                    if new[0] is not None: twin.text = new[0]
                    if new[1]: twin.set("class", new[1])
                    insert_near(el, twin); wrap(el, 1 - p); wrap(twin, p)
                else:
                    txt, cls = f
                    if txt is not None: el.text = txt
                    if cls: el.set("class", cls)

        # 瞬时效果
        def pulse(w, fade=0.25):
            w0, w1 = w
            if not (w0 <= t <= w1):
                return 0.0
            fd = min(fade, (w1 - w0) / 3)
            return ease((t - w0) / fd) * ease((w1 - t) / fd)

        def march(w, pattern, speed):
            w0, w1 = w
            cycles = max(1, round((w1 - w0) * speed / pattern))
            return -((pattern * cycles * (t - w0) / (w1 - w0)) % pattern)

        packets = []
        for tr in self.transients:
            do, w = tr["do"], tr["w"]
            if do == "packet":
                if not (w[0] <= t <= w[1]):
                    continue
                u = (t - w[0]) / (w[1] - w[0])
                a = min(1.0, u / 0.10) * min(1.0, (1 - u) / 0.15)
                if a < 0.001:
                    continue
                x, y = packet_xy(tr, u)
                packets.append((tr, x, y, a))
            elif do == "focus":
                a = pulse(w)
                if a < 0.001:
                    continue
                el = ids[tr["id"]]; r = self.rect_of(el)
                if r is None:      # 人形组：人形和名字换色，交叉淡化
                    for x in [x for x in el.iter() if "glyph" in classes(x) or (local(x.tag) == "text" and any(c.startswith("name") for c in classes(x)))]:
                        twin = copy.deepcopy(x); twin.attrib.pop("id", None)
                        twin.set("class", "glyph-active" if "glyph" in classes(x) else "name-accent")
                        insert_near(x, twin); wrap(x, 1 - a); wrap(twin, a)
                    continue
                rx_, ry_, rw, rh = (float(r.get(k, 0)) for k in ("x", "y", "width", "height"))
                rr = float(r.get("rx", 10))
                halo = ET.Element(q("rect"), {"class": "halo", "x": fmt(rx_ - 5), "y": fmt(ry_ - 5), "width": fmt(rw + 10), "height": fmt(rh + 10), "rx": fmt(rr + 4)})
                act = ET.Element(q("rect"), {"class": "node-active", "x": fmt(rx_), "y": fmt(ry_), "width": fmt(rw), "height": fmt(rh), "rx": fmt(rr)})
                insert_near(r, halo, after=False); wrap(halo, a)
                insert_near(r, act); wrap(act, a)
                if local(el.tag) == "g":
                    for tx in [x for x in el.iter(q("text")) if any(c.startswith("name") for c in classes(x))]:
                        twin = copy.deepcopy(tx); twin.set("class", "name-accent")
                        insert_near(tx, twin); wrap(tx, 1 - a); wrap(twin, a)
            elif do == "flow":
                a = pulse(w, 0.2)     # 实线和流动虚线交叉淡化，窗口两端与静态一致
                if a < 0.001:
                    continue
                el = ids[tr["id"]]; pat = self.dash_len(el)
                off = march(w, pat or 12.0, FLOW_SPEED)
                style = f"stroke-dashoffset:{fmt(off)}" if pat else f"stroke-dasharray:7 5;stroke-dashoffset:{fmt(off)}"
                if a >= 0.999:
                    el.set("style", style)
                else:
                    twin = copy.deepcopy(el); twin.attrib.pop("id", None); twin.set("style", style)
                    insert_near(el, twin); wrap(el, 1 - a); wrap(twin, a)
            elif do == "scan":
                n = len(tr["ids"]); span = (w[1] - w[0]) / n
                for k, i in enumerate(tr["ids"]):
                    a = pulse((w[0] + k * span, w[0] + (k + 1) * span + span * 0.4), 0.12)
                    if a < 0.001:
                        continue
                    r = self.rect_of(ids[i])
                    if r is not None:
                        hl = copy.deepcopy(r); hl.attrib.pop("id", None)
                        hl.set("class", "node-active"); hl.set("style", "stroke:none")
                        insert_near(r, hl)
                    else:
                        bx = self.text_boxes(self.ids[i])
                        if not bx:
                            continue
                        x0, y0 = min(b[0] for b in bx) - 12, min(b[1] for b in bx) - 7
                        x1, y1 = max(b[2] for b in bx) + 12, max(b[3] for b in bx) + 7
                        hl = ET.Element(q("rect"), {"class": "node-active", "style": "stroke:none", "x": fmt(x0), "y": fmt(y0), "width": fmt(x1 - x0), "height": fmt(y1 - y0), "rx": "5"})
                        insert_near(ids[i], hl, after=False)
                    wrap(hl, 0.85 * a)
            elif do == "wait":
                if not (w[0] <= t <= w[1]):
                    continue
                el = ids[tr["id"]]; r = self.rect_of(el)
                if r is None:
                    continue
                pat = self.dash_len(r)
                if pat:
                    off = march(w, pat, WAIT_SPEED)
                    if fmt(off) != "0":   # 偏移 0 就是静态的样子，不写
                        r.set("style", f"stroke-dashoffset:{fmt(off)}")
                else:
                    period = (w[1] - w[0]) / max(1, round((w[1] - w[0]) / 1.6))
                    a = 0.15 + 0.45 * (0.5 - 0.5 * math.cos(2 * math.pi * (t - w[0]) / period))
                    if w[0] > 1e-6 or w[1] < self.T - 1e-6:
                        a *= pulse(w, 0.3)   # 不是贯穿整个循环的，随窗口淡入淡出
                    if a < 0.001:
                        continue
                    rx_, ry_, rw, rh = (float(r.get(k, 0)) for k in ("x", "y", "width", "height"))
                    halo = ET.Element(q("rect"), {"class": "halo", "x": fmt(rx_ - 5), "y": fmt(ry_ - 5), "width": fmt(rw + 10), "height": fmt(rh + 10), "rx": fmt(float(r.get("rx", 10)) + 4)})
                    insert_near(r, halo, after=False); wrap(halo, a)

        # 步骤标签：当前步骤原样，其余变淡；被数据包压住的让路
        boxes = [(tr, (x - tr["pw"] / 2, y - tr["ph"] / 2, x + tr["pw"] / 2, y + tr["ph"] / 2), a) for tr, x, y, a in packets]
        for i in self.labels:
            op = self.label_opacity(i, t)
            lb = self.text_boxes(self.ids[i])
            for _, bx, a in boxes:      # 让路跟着数据包的淡入淡出同步过渡，不闪
                if any(overlap(bx, c) for c in lb):
                    op = min(op, 1 - (1 - DODGE) * a)
            if op < 0.999:
                wrap(ids[i], op)

        # 数据包画在最上层
        for tr, x, y, a in packets:
            g = ET.SubElement(root, q("g"), {"opacity": fmt(a)})
            if tr["label"]:
                w = tr["pw"]
                ET.SubElement(g, q("rect"), {"class": "halo", "x": fmt(x - w / 2 - 3), "y": fmt(y - 12), "width": fmt(w + 6), "height": "24", "rx": "12"})
                ET.SubElement(g, q("rect"), {"class": "group-focus", "x": fmt(x - w / 2), "y": fmt(y - 9), "width": fmt(w), "height": "18", "rx": "9"})
                tx = ET.SubElement(g, q("text"), {"class": "step", "x": fmt(x), "y": fmt(y + 3.6), "text-anchor": "middle"})
                tx.text = tr["label"]
            else:
                ET.SubElement(g, q("circle"), {"class": "halo", "cx": fmt(x), "cy": fmt(y), "r": "10"})
                ET.SubElement(g, q("circle"), {"class": "bg", "cx": fmt(x), "cy": fmt(y), "r": "7"})
                ET.SubElement(g, q("circle"), {"class": "dot", "cx": fmt(x), "cy": fmt(y), "r": "5"})
        if collect is not None:
            collect(t, boxes)
        return ET.tostring(root, encoding="unicode")

    # ---- 重叠检查（check 时逐帧算，不渲染） ----
    def overlaps(self):
        label_texts = set()
        for i in self.labels:
            el = self.ids[i]
            for x in ([el] if local(el.tag) == "text" else el.iter(q("text"))):
                label_texts.add(x)
        texts = [(x, b) for x in self.root.iter(q("text")) if x not in label_texts for b in self.text_boxes(x)]
        nodes = [r for r in self.root.iter(q("rect")) if set(classes(r)) & set(NODE_CLASSES)]
        node_boxes = [(r, (float(r.get("x", 0)), float(r.get("y", 0)), float(r.get("x", 0)) + float(r.get("width", 0)), float(r.get("y", 0)) + float(r.get("height", 0)))) for r in nodes]
        hits = {}

        def owner(el):
            parent = {c: p for p in self.root.iter() for c in p}
            e = el
            while e is not None and not e.get("id"):
                e = parent.get(e)
            return e.get("id") if e is not None else ("「" + "".join(el.itertext())[:16] + "」" if local(el.tag) == "text" else local(el.tag))

        for n in range(self.frames):
            t = n * self.T / self.frames
            for tr in self.transients:
                if tr["do"] != "packet" or not (tr["w"][0] <= t <= tr["w"][1]):
                    continue
                u = (t - tr["w"][0]) / (tr["w"][1] - tr["w"][0])
                a = min(1.0, u / 0.10) * min(1.0, (1 - u) / 0.15)
                if a < 0.5:
                    continue
                x, y = packet_xy(tr, u)
                b = (x - tr["pw"] / 2, y - tr["ph"] / 2, x + tr["pw"] / 2, y + tr["ph"] / 2)
                for el, c in texts:
                    if overlap(b, c):
                        hits.setdefault(("packet_over_text", tr["ref"], id(el)), [el, t, t]).__setitem__(2, t)
                for el, c in node_boxes:
                    if overlap(b, c):
                        hits.setdefault(("packet_over_node", tr["ref"], id(el)), [el, t, t]).__setitem__(2, t)
        for (code, ref, _), (el, t0, t1) in hits.items():
            who = owner(el)
            what = "文字" if code == "packet_over_text" else "节点"
            self.warnings.append({"code": code, "ids": [ref, who], "t": [round(t0, 2), round(t1, 2)],
                                  "message": f"沿 {ref} 走的数据包在 {fmt(t0)}–{fmt(t1)}s 压住{what} {who}：换路线、改成圆点，或把它挪开"})

    def keyframe(self, b):
        """一拍里动作最多的那一刻：可见的数据包权重最高，其次是正在过渡的持久变化和 focus；同分取离 70% 最近的。"""
        best, best_t = -1.0, b["t0"] + 0.7 * b["dur"]
        for k in range(20):
            t = b["t0"] + (k + 0.5) / 20 * b["dur"]
            score = 0.0
            for tr in self.transients:
                w0, w1 = tr["w"]
                if not (w0 <= t <= w1) or (w0 <= 1e-6 and w1 >= self.T - 1e-6):
                    continue   # ambient 动作贯穿全程，不参与挑选
                u = (t - w0) / (w1 - w0)
                if tr["do"] == "packet":
                    score += 3 if min(u / 0.10, (1 - u) / 0.15) >= 0.5 else 0
                elif tr["do"] == "focus":
                    score += 1 if 0.15 < u < 0.85 else 0
                else:
                    score += 0.5
            for segs in self.segs.values():
                score += sum(1 for sg in segs[:-1] if sg["t0"] <= t <= sg["t1"])   # 最后一段是 reset，不算
            closer = abs(t - (b["t0"] + 0.7 * b["dur"])) < abs(best_t - (b["t0"] + 0.7 * b["dur"]))
            if score > best or (score == best and closer):
                best, best_t = score, t
        return best_t

    def loop_check(self):
        a, b = self.frame(0.0), self.frame(self.T)
        if a == b:
            return True, None
        ra, rb = ET.fromstring(a), ET.fromstring(b)
        for x, y in zip(ra.iter(), rb.iter()):
            if x.tag != y.tag or x.attrib != y.attrib or (x.text or "") != (y.text or ""):
                return False, x.get("id") or y.get("id") or local(x.tag)
        return False, "元素数量不同"


def packet_xy(tr, u):
    """药丸的中心只在 [半宽, 全长 − 半宽] 之间走，两端不压住节点；圆点走全程。"""
    poly, f = tr["poly"], ease(u)
    if not tr["label"]:
        return poly.at(f)
    hw = min(tr["pw"] / 2 + 2, poly.length / 2)
    return poly.at((hw + f * (poly.length - 2 * hw)) / poly.length if poly.length else 0.0)


def overlap(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


# ---------------------------------------------------------------------------
# 渲染
# ---------------------------------------------------------------------------

def need_tool(name):
    if not shutil.which(name):
        hint = {"rsvg-convert": "macOS：brew install librsvg；Debian / Ubuntu：sudo apt install librsvg2-bin",
                "ffmpeg": "macOS：brew install ffmpeg；Debian / Ubuntu：sudo apt install ffmpeg"}[name]
        fail(f"找不到 {name}（{hint}）")


def rsvg(svg_text: str, out: Path, zoom: float):
    # 帧的 SVG 源写进临时目录，不放在输出旁边：输出名和源图同名时（preview -o overview.png）会覆盖并删掉源图
    with tempfile.TemporaryDirectory(prefix="ed-frame-") as tmp:
        src = Path(tmp) / "frame.svg"
        src.write_text(svg_text, encoding="utf-8")
        r = subprocess.run(["rsvg-convert", "-z", fmt(zoom), str(src), "-o", str(out)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"rsvg-convert 失败：{r.stderr.strip()}")


def png_size(p: Path):
    head = p.read_bytes()[:24]
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def load(args) -> Scene:
    sc = Scene(Path(args.svg), Path(args.timeline))
    if not sc.errors:
        sc.overlaps()
        sc.timing()
    return sc


def summary(sc: Scene) -> dict:
    return {"fps": sc.fps, "pace": sc.pace, "seconds": round(sc.T, 2), "frames": sc.frames, "beats": len(sc.beats),
            "injected_classes": sc.injected, "warnings": sc.warnings}


def cmd_check(args):
    sc = load(args)
    if sc.errors:
        fail(sc.errors)
    ok, diff = sc.loop_check()
    out = {"ok": ok, "loop_ok": ok, **summary(sc)}
    if not ok:
        out["errors"] = [f"首尾两帧不一致，第一个不同的元素：{diff}（检查 reset 是否为 0，或 ambient 动作是否会在结尾留下状态）"]
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if not ok:
        raise SystemExit(1)


def default_out(args, suffix):
    return Path(args.timeline).parent / (Path(args.svg).stem + suffix)


def cmd_preview(args):
    need_tool("rsvg-convert")
    sc = load(args)
    if sc.errors:
        fail(sc.errors)
    font = check_renderer(args.allow_fallback)
    keys = [(i + 1, sc.keyframe(b), b["note"]) for i, b in enumerate(sc.beats)]
    out = Path(args.o) if args.o else default_out(args, ".preview.png")
    singles = []
    with tempfile.TemporaryDirectory(prefix="ed-preview-") as tmp:
        tmp = Path(tmp)
        cells = []
        for k, t, note in keys:
            p = tmp / f"k{k}.png"
            rsvg(sc.frame(t), p, 1)
            cells.append((k, t, note, base64.b64encode(p.read_bytes()).decode()))
        W, H = sc.width, sc.height
        cols, pad, cap = (1 if len(cells) == 1 else 2 if len(cells) <= 6 else 3), 16, 46
        rows = math.ceil(len(cells) / cols)
        SW, SH = cols * W + (cols + 1) * pad, rows * (H + cap) + (rows + 1) * pad
        style = next(sc.root.iter(q("style"))).text
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fmt(SW)} {fmt(SH)}"><style><![CDATA[{style}]]></style>',
                 f'<rect class="bg" width="100%" height="100%"/>']
        for n, (k, t, note, b64) in enumerate(cells):
            x = pad + (n % cols) * (W + pad); y = pad + (n // cols) * (H + cap + pad)
            parts.append(f'<rect class="row" x="{fmt(x)}" y="{fmt(y)}" width="{fmt(W)}" height="{fmt(H)}" rx="6"/>')
            parts.append(f'<image x="{fmt(x)}" y="{fmt(y)}" width="{fmt(W)}" height="{fmt(H)}" href="data:image/png;base64,{b64}"/>')
            parts.append(f'<text class="col-head" x="{fmt(x)}" y="{fmt(y + H + 18)}">拍 {k} · {t:.1f}s</text>')
            for li, line in enumerate(wrap_text(note, W, 11)[:2]):
                parts.append(f'<text class="role" x="{fmt(x)}" y="{fmt(y + H + 34 + li * 14)}">{xml_escape(line)}</text>')
        parts.append("</svg>")
        rsvg("".join(parts), out, 1)
        for s in [x for x in (args.at or "").split(",") if x.strip()]:
            try:
                t = float(s)
            except ValueError:
                fail(f"--at 里的 {s!r} 不是数字")
            p = Path(args.timeline).parent / f"{Path(args.svg).stem}.at-{t:.2f}.png"
            rsvg(sc.frame(t), p, 2)
            singles.append(str(p))
    print(json.dumps({"ok": True, "font": font, "sheet": str(out), "keyframes": [{"beat": k, "t": round(t, 2), "note": n} for k, t, n in keys],
                      "frames_at": singles, **summary(sc)}, ensure_ascii=False, indent=2))


def wrap_text(s, width, size):
    lines, cur = [], ""
    for ch in s:
        if text_width(cur + ch, size, False) > width - 4:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    if len(lines) > 2:
        lines[1] = lines[1][:-1] + "…"
    return lines


def xml_escape(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cmd_render(args):
    need_tool("rsvg-convert"); need_tool("ffmpeg")
    if not math.isfinite(args.zoom) or args.zoom <= 0 or not (2 <= args.colors <= 256):
        fail("--zoom 应 > 0，--colors 应在 2–256 之间")
    sc = load(args)
    if sc.errors:
        fail(sc.errors)
    ok, diff = sc.loop_check()
    if not ok:
        fail(f"首尾两帧不一致，第一个不同的元素：{diff}")
    font = check_renderer(args.allow_fallback)
    if args.mp4:
        encoders = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True)
        if "libx264" not in encoders.stdout.split():
            fail("当前 ffmpeg 不支持 libx264，去掉 --mp4 可以只生成 GIF")
    gif = Path(args.gif) if args.gif else default_out(args, ".gif")
    mp4 = Path(args.mp4) if args.mp4 else None
    with tempfile.TemporaryDirectory(prefix="ed-render-") as tmp:
        tmp = Path(tmp)
        times = [n * sc.T / sc.frames for n in range(sc.frames)]   # 不含 t=T：它和第一帧相同
        svgs = [sc.frame(t) for t in times]

        def job(n):
            rsvg(svgs[n], tmp / f"f{n:04d}.png", args.zoom)
        try:
            with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as ex:
                list(ex.map(job, range(len(svgs))))
        except RuntimeError as e:
            fail(str(e))
        w, h = png_size(tmp / "f0000.png")
        frames_in = ["-framerate", str(sc.fps), "-i", str(tmp / "f%04d.png")]
        cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *frames_in,
               "-vf", f"split[a][b];[a]palettegen=max_colors={args.colors}:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
               "-loop", "0", str(gif)]
        outs = []
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            fail("ffmpeg 合成 GIF 失败", cmd=cmd, stderr=r.stderr.strip()[-800:])
        outs.append({"file": str(gif), "bytes": gif.stat().st_size})
        if mp4:
            cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *frames_in, "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", str(mp4)]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0:
                fail("ffmpeg 合成 MP4 失败", cmd=cmd, stderr=r.stderr.strip()[-800:])
            outs.append({"file": str(mp4), "bytes": mp4.stat().st_size})
    print(json.dumps({"ok": True, "font": font, "outputs": outs, "width": w, "height": h, "zoom": args.zoom, "colors": args.colors,
                      **summary(sc)}, ensure_ascii=False, indent=2))


def dump_timeline(tl: dict) -> str:
    """紧凑地写时间线：每拍一行开头、每个动作一行，便于人读和改。"""
    j = lambda v: json.dumps(v, ensure_ascii=False)
    out = ["{"]
    keys = [k for k in ("fps", "pace", "initial", "steps", "ambient") if k in tl]
    for k in keys:
        out.append(f'  {j(k)}: {j(tl[k])},')
    out.append('  "beats": [')
    for bi, b in enumerate(tl["beats"]):
        head = {k: v for k, v in b.items() if k != "actions"}
        out.append("    " + j(head)[:-1] + ', "actions": [')
        for ai, a in enumerate(b.get("actions", [])):
            out.append("      " + j(a) + ("," if ai < len(b["actions"]) - 1 else ""))
        out.append("    ]}" + ("," if bi < len(tl["beats"]) - 1 else ""))
    out.append("  ],")
    out.append(f'  "hold": {j(tl["hold"])},')
    out.append(f'  "reset": {j(tl["reset"])}')
    out.append("}")
    return "\n".join(out) + "\n"


def retime_once(svg: Path, tl_path: Path, out: Path):
    sc = Scene(svg, tl_path)
    if sc.errors:
        fail(sc.errors)
    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    r2 = lambda v: round(v + 1e-9, 2)
    prev = sc.beats[-1]["step"] if sc.beats else None
    report, state = [], {"seen": set(), "place": None}
    for b_src, b in zip(tl["beats"], sc.beats):
        need, parts = sc.beat_need(b, prev, state)
        prev = b["step"]
        warp, nd = parts.pop("warp"), parts.pop("new_dur")
        need = max(need, b["dur"])
        beat = r2(need + 0.004)      # 进位到 0.01，免得取整后又差一点
        b_src["dur"] = beat
        for a, x in zip([a for a in b_src.get("actions", []) if isinstance(a, dict)], b.get("acts", [])):
            if "at" not in a and "dur" not in a and x["do"] in SPANNING:
                continue      # 原来铺满整拍的强调类动作，改完仍铺满
            at_r = r2(warp(x["at"]))
            a["at"] = at_r
            # 按取整后的拍长和起点截断（向下取到 0.01），保证 at + dur 不超出本拍
            a["dur"] = min(r2(nd(x)), math.floor((beat - at_r) * 100 + 1e-6) / 100)
        report.append({"note": b["note"], "dur_before": r2(b["dur"]), "dur_after": b_src["dur"], **parts})
    tl["hold"] = r2(max(sc.hold, sc.hold_need()))
    tl["reset"] = r2(max(sc.reset, 0.6))
    tl.pop("pace", None)
    out.write_text(dump_timeline(tl), encoding="utf-8")
    return sc, report


TIMING_CODES = ("too_fast", "beat_too_short", "hold_too_short")


def cmd_retime(args):
    """按时间模型给每拍分配时长：只把观众来不及处理的变化往后推，动作补到各自的最低时长，拍尾留出看清的时间，
    终态停留补到建议值；pace 折算进具体数字。分配只会变长，反复几轮直到复查不再报节奏警告。"""
    src = Path(args.timeline)
    out = Path(args.o) if args.o else src.with_name(src.name.replace(".anim.json", "") + ".retimed.anim.json")
    first, report = retime_once(Path(args.svg), src, out)
    passes = 1
    for _ in range(3):
        chk = Scene(Path(args.svg), out)
        if chk.errors:
            fail(chk.errors, output=str(out))
        chk.timing()
        if not [w for w in chk.warnings if w["code"] in TIMING_CODES]:
            break
        _, report2 = retime_once(Path(args.svg), out, out)
        for r, r_new in zip(report, report2):
            r["dur_after"] = r_new["dur_after"]
        passes += 1
    after = Scene(Path(args.svg), out)
    after.overlaps(); after.timing()
    left = [w for w in after.warnings if w["code"] in TIMING_CODES]
    res = {"ok": not left, "output": str(out), "passes": passes, "seconds_before": round(first.T, 2), "seconds_after": round(after.T, 2),
           "hold": round(after.hold, 2), "beats": report, "warnings_after": after.warnings}
    if left:   # 几轮之后仍有节奏警告：文件已写出，但如实报失败
        res["errors"] = [f"分配了 {passes} 轮仍有节奏警告，看 warnings_after 手动调整"]
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if left:
        raise SystemExit(1)


def main():
    ap = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", parser_class=Parser)
    for name, helptext in (("check", "校验时间线、报告重叠与节奏"), ("preview", "关键帧拼图 / 指定时刻的单帧"), ("render", "合成 GIF / MP4"),
                           ("retime", "按注意力与阅读的时间模型重新分配每拍时长")):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("svg"); p.add_argument("timeline")
        if name in ("preview", "render"):
            p.add_argument("--allow-fallback", action="store_true", help="允许使用回退字体")
        if name == "preview":
            p.add_argument("-o", help="拼图输出路径（默认 <svg 名>.preview.png，放在时间线旁边）")
            p.add_argument("--at", help="逗号分隔的时刻（秒），另外输出这些时刻的 @2x 单帧")
        if name == "retime":
            p.add_argument("-o", help="输出路径（默认 <时间线名>.retimed.anim.json）")
        if name == "render":
            p.add_argument("--gif", help="GIF 输出路径（默认 <svg 名>.gif）")
            p.add_argument("--mp4", help="同时输出 MP4 到这个路径")
            p.add_argument("--zoom", type=float, default=2.0, help="缩放，默认 2（与静态 @2x 一致）")
            p.add_argument("--colors", type=int, default=64, help="GIF 调色板颜色数，默认 64")
    args = ap.parse_args()
    add_tool_paths()
    if not args.cmd:
        ap.error("缺少子命令（check / preview / render）")
    try:
        {"check": cmd_check, "preview": cmd_preview, "render": cmd_render, "retime": cmd_retime}[args.cmd](args)
    except SystemExit:
        raise
    except (OSError, RuntimeError, ValueError) as e:
        fail(str(e))
    except Exception as e:  # 意外错误也按 JSON 报出，以 2 退出（时间线有错是 1）
        print(json.dumps({"ok": False, "errors": [f"内部错误：{type(e).__name__}: {e}"]}, ensure_ascii=False, indent=2))
        raise SystemExit(2)


if __name__ == "__main__":
    main()
