#!/usr/bin/env python3
"""editorial-diagram 的配色工具：换强调色、校验配色规则、记录一组图的配色。

  palette.py list                                   色池：三族强调色、三个分组底色、四档色阶
  palette.py accent <svg> <orange|slate|olive> [-o out.svg]
                                                    把图的强调色整套换成另一族（默认原地改写）
  palette.py check  <svg> [--series palette.json]   校验配色规则，只读；给了记录就同时比对
  palette.py record <svg> [--series palette.json]   把图的强调色与「分组 → 底色」并入记录
                                                    （默认写到图同目录的 palette.json）

- 底色与色阶的色值只在 assets/template.svg 里定义，这里从模板读；强调色三族只在这里定义
  （模板里是橙色一族，换色就是把这 5 个值整套替换）。
- 每个子命令输出一个 JSON：成功 {"ok": true, ...}；失败 {"ok": false, "errors": [...]} 并以 1 退出。
- 纯标准库，兼容 Python 3.9。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL_DIR / "assets" / "template.svg"
SVG_NS = "http://www.w3.org/2000/svg"

# 强调色一族 5 个值：强调、光晕、激活底色、面积填充、人形高亮。顺序固定，换色时一一对应。
ROLES = ("accent", "halo", "active", "area", "glyph")
ACCENTS = {
    "orange": {"accent": "#d55e00", "halo": "#f3cfb3", "active": "#fdf1e8", "area": "#fcefe5", "glyph": "#b85205"},
    "slate":  {"accent": "#2f5d8a", "halo": "#c7d6e6", "active": "#edf2f8", "area": "#ecf1f7", "glyph": "#244a70"},
    "olive":  {"accent": "#6b7a2e", "halo": "#d9dfc0", "active": "#f3f5ea", "area": "#f2f4e8", "glyph": "#56621f"},
}
DEFAULT_ACCENT = "orange"
TINTS = ("sage", "mist", "clay")
INK = "#1f1f1e"
FOCUS_CLASSES = ("node-focus", "node-active", "group-focus", "name-accent")
MAX_GROUPS = 3
# 强调色与底色同色系时，落在该底色面板里的焦点光晕会变得很淡（2026-12 实测：石板蓝光晕在雾蓝面板上几乎看不见，
# 焦点仍可由描边认出；橙色光晕在陶土粉面板上清楚）。只对这种组合、且焦点确实在面板里时警告。
FAINT_HALO = {("slate", "mist")}


def out(obj: dict, code: int = 0) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    raise SystemExit(code)


def fail(*errors: str, **extra) -> None:
    out({"ok": False, "errors": list(errors), **extra}, 1)


def strip_comments(text: str) -> str:
    return re.sub(r"/\*.*?\*/|<!--.*?-->", "", text, flags=re.S)


def css_rules(text: str) -> dict:
    """样式表 → {class: 声明文本}。只认 `.name { … }` 这种写法。"""
    rules = {}
    for m in re.finditer(r"\.([\w-]+)\s*\{([^}]*)\}", strip_comments(text or "")):
        rules[m.group(1)] = m.group(2).strip()
    return rules


def template_rules() -> dict:
    root = ET.parse(TEMPLATE).getroot()
    style = next(root.iter(f"{{{SVG_NS}}}style"), None)
    return css_rules(style.text if style is not None else "")


def decl_value(decl: str, prop: str) -> str | None:
    m = re.search(rf"(?:^|;)\s*{prop}\s*:\s*([^;]+)", decl)
    return m.group(1).strip().lower() if m else None


def pool() -> dict:
    tpl = template_rules()
    tints = {}
    for t in TINTS:
        tints[t] = {
            "panel": decl_value(tpl.get(f"panel-{t}", ""), "fill"),
            "card_stroke": decl_value(tpl.get(f"card-{t}", ""), "stroke"),
            "head": decl_value(tpl.get(f"head-{t}", ""), "fill"),
        }
    tiers = [decl_value(tpl.get(f"tier-{i}", ""), "fill") for i in range(1, 5)]
    return {"accents": ACCENTS, "default_accent": DEFAULT_ACCENT, "tints": tints, "tiers": tiers}


def read_text(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as e:
        fail(f"读不了 {path}：{e}")


def accent_families(text: str) -> list:
    """图里出现了哪几族强调色（按强调值判断，不分大小写）。"""
    low = text.lower()
    return [name for name, fam in ACCENTS.items() if fam["accent"] in low]


# ---------------------------------------------------------------- accent

def cmd_accent(args) -> None:
    if args.name not in ACCENTS:
        fail(f"色池里没有强调色 {args.name!r}", accents=sorted(ACCENTS))
    text = read_text(args.svg)
    fams = accent_families(text)
    if not fams:
        fail("认不出这张图的强调色：样式表里没有任何一族的强调值", accents=sorted(ACCENTS))
    if len(fams) > 1:
        fail(f"图里同时出现了 {' 和 '.join(fams)} 两族强调色，先把它改成只有一族")
    cur = fams[0]
    dest = Path(args.output or args.svg)
    if cur == args.name:
        if args.output:
            dest.write_text(text, encoding="utf-8")
        out({"ok": True, "from": cur, "to": args.name, "replaced": {}, "output": str(dest)})
    low = text.lower()
    taken = [ACCENTS[args.name][r] for r in ROLES if ACCENTS[args.name][r] in low]
    if taken:
        fail(f"图里已经有目标一族的值 {', '.join(taken)}，替换后无法区分，先查清它们的来源")
    replaced = {}
    for r in ROLES:
        old, new = ACCENTS[cur][r], ACCENTS[args.name][r]
        text, n = re.subn(re.escape(old), new, text, flags=re.I)
        if n:
            replaced[f"{old} -> {new}"] = n
    dest.write_text(text, encoding="utf-8")
    out({"ok": True, "from": cur, "to": args.name, "replaced": replaced, "output": str(dest)})


# ---------------------------------------------------------------- check

COLOR_RE = re.compile(r"^(#[0-9a-f]{3,8}|rgba?\(.*\)|hsla?\(.*\)|[a-z]+)$", re.I)
NOT_COLORS = {"none", "currentcolor", "transparent", "inherit"}


def is_colour(value: str) -> bool:
    v = value.strip().lower()
    return bool(v) and v not in NOT_COLORS and not v.startswith("url(") and bool(COLOR_RE.match(v))


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def label(el) -> str:
    bits = [local(el.tag)]
    if el.get("id"):
        bits.append(f"#{el.get('id')}")
    if el.get("class"):
        bits.append("." + ".".join(el.get("class").split()))
    for k in ("x", "y", "d"):
        if el.get(k):
            v = el.get(k)
            bits.append(f"{k}={v[:24]}{'…' if len(v) > 24 else ''}")
            break
    return " ".join(bits)


def is_icon_triangle(el, value: str, accent: str | None) -> bool:
    """图标上的小实心三角：闭合的短 path，颜色是强调色或墨色。"""
    if local(el.tag) != "path" or value.lower() not in {INK, accent or ""}:
        return False
    d = el.get("d", "")
    return d.strip().lower().endswith("z") and len(re.findall(r"-?\d+(?:\.\d+)?", d)) <= 8


def analyse(path: str) -> dict:
    """读一张图，抽出 check 与 record 要用的事实。"""
    text = read_text(path)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        fail(f"{path} 不是合法的 XML：{e}")
    fams = accent_families(text)
    accent = fams[0] if len(fams) == 1 else None
    parents = {c: p for p in root.iter() for c in p}
    facts = {"text": text, "root": root, "families": fams, "accent": accent,
             "inline": [], "classes": {}, "tinted": [], "groupless": [], "heads": [],
             "tiers": [], "panel_tints": []}
    for el in root.iter():
        tag = local(el.tag)
        if tag in ("style", "svg"):
            continue
        in_marker = any(local(a.tag) == "marker" for a in _ancestors(el, parents))
        for prop in ("fill", "stroke"):
            v = el.get(prop)
            if v and is_colour(v) and not in_marker and not is_icon_triangle(el, v, ACCENTS[accent]["accent"] if accent else None):
                facts["inline"].append(f"{label(el)} 写了 {prop}=\"{v}\"")
        st = el.get("style")
        if st and re.search(r"(fill|stroke)\s*:\s*[^;]+", st):
            for prop, v in re.findall(r"(fill|stroke)\s*:\s*([^;]+)", st):
                if is_colour(v):
                    facts["inline"].append(f"{label(el)} 的 style 里写了 {prop}: {v.strip()}")
        cls = (el.get("class") or "").split()
        for c in cls:
            facts["classes"].setdefault(c, []).append(el)
        for c in cls:
            m = re.fullmatch(r"(panel|card|head)-(sage|mist|clay)", c)
            if m:
                kind, tint = m.groups()
                if kind == "head":
                    facts["heads"].append((el, tint))
                else:
                    if kind == "panel":
                        facts["panel_tints"].append(el)
                    g = el.get("data-group")
                    if g:
                        facts["tinted"].append((g, tint, el))
                    else:
                        facts["groupless"].append(el)
            if re.fullmatch(r"tier-[1-4]", c):
                facts["tiers"].append(el)
    return facts


def rect_box(el):
    """rect 的 (x0, y0, x1, y1)；不是 rect 或缺尺寸时返回 None。"""
    if local(el.tag) != "rect":
        return None
    try:
        x, y = float(el.get("x", 0)), float(el.get("y", 0))
        return (x, y, x + float(el.get("width")), y + float(el.get("height")))
    except (TypeError, ValueError):
        return None


def _ancestors(el, parents):
    while el in parents:
        el = parents[el]
        yield el


def colourful_classes(tpl: dict) -> set:
    """模板里带颜色（强调一族或分组底色）的 class。"""
    values = set()
    for fam in ACCENTS.values():
        values.update(fam.values())
    p = pool()
    for t in p["tints"].values():
        values.update(v for v in t.values() if v)
    return {c for c, decl in tpl.items() if any(v in decl.lower() for v in values)}


def run_check(path: str, series: str | None) -> dict:
    f = analyse(path)
    tpl = template_rules()
    errors, warnings = [], []

    if len(f["families"]) > 1:
        errors.append(f"图里同时出现了 {' 和 '.join(f['families'])} 两族强调色")

    errors += [f"元素上写了颜色（颜色只能来自样式表的 class）：{s}" for s in f["inline"]]

    unknown = sorted(c for c in f["classes"] if c not in tpl)
    if unknown:
        errors.append(f"这些 class 不在模板的色池里：{', '.join(unknown)}")

    # 分组 → 底色
    mapping, by_tint = {}, {}
    for g, tint, el in f["tinted"]:
        if g in mapping and mapping[g] != tint:
            errors.append(f"分组「{g}」同时用了 {mapping[g]} 和 {tint} 两个底色")
        mapping.setdefault(g, tint)
        by_tint.setdefault(tint, set()).add(g)
    for tint, gs in by_tint.items():
        if len(gs) > 1:
            errors.append(f"底色 {tint} 给了 {len(gs)} 个分组（{'、'.join(sorted(gs))}），一个底色只对应一个分组")
    if len(mapping) > MAX_GROUPS:
        errors.append(f"上了底色的分组有 {len(mapping)} 个（{'、'.join(mapping)}），超过 {MAX_GROUPS} 个时一个都不上色")

    errors += [f"上了底色却没有 data-group：{label(el)}" for el in f["groupless"]]

    if f["tiers"] and f["panel_tints"]:
        errors.append("色阶（tier-*）与分组底色（panel-*）用在了同一张图的面板上："
                      + "；".join(label(el) for el in (f["tiers"] + f["panel_tints"])[:6]))

    focus = [c for c in FOCUS_CLASSES if c in f["classes"]]
    head_accent = f["classes"].get("head-accent", [])
    if focus and head_accent:
        errors.append(f"图里有焦点（{', '.join(focus)}），标题就不能再用强调色：" + "；".join(label(el) for el in head_accent))
    if head_accent and f["heads"]:
        errors.append("标题用强调色（head-accent）和同色系标题（head-*）不能同时出现："
                      + "；".join(label(el) for el, _ in f["heads"][:4]))

    if not focus:
        heads = f["classes"].get("lane-head", [])
        if heads and not head_accent:
            errors.append("没有焦点的图，分组 / 层的标题要用强调色（class=\"lane-head head-accent\"）："
                          + "；".join(label(el) for el in heads[:4]))
        colourful = colourful_classes(tpl)
        if not heads and not any(c in colourful for c in f["classes"]):
            errors.append("整张图没有颜色：没有焦点、没有强调色的线或标题，也没有分组底色")

    for g, tint, panel in f["tinted"]:
        if (f["accent"], tint) not in FAINT_HALO:
            continue
        box = rect_box(panel)
        for c in ("node-active", "node-focus"):
            for el in f["classes"].get(c, []):
                nb = rect_box(el)
                if box and nb and box[0] <= nb[0] and box[1] <= nb[1] and nb[2] <= box[2] and nb[3] <= box[3]:
                    warnings.append(f"焦点 {label(el)} 落在 {tint} 底色的分组「{g}」里，{f['accent']} 的光晕在这个底色上很淡；"
                                    f"可以给「{g}」换一个底色，或者接受只靠描边突出焦点")

    record = None
    if series:
        record = load_record(series, must_exist=True)
        if record.get("accent") and f["accent"] and record["accent"] != f["accent"]:
            errors.append(f"强调色和这组图的记录不一致：记录是 {record['accent']}，这张图是 {f['accent']}")
        rec_groups = record.get("groups", {})
        used = {t: g for g, t in rec_groups.items()}
        for g, tint in mapping.items():
            if g in rec_groups:
                if rec_groups[g] != tint:
                    errors.append(f"分组「{g}」：记录里是 {rec_groups[g]}，这张图用了 {tint}")
            elif len(rec_groups) >= MAX_GROUPS:
                errors.append(f"分组「{g}」：这组图已经有 {MAX_GROUPS} 个上色分组（{'、'.join(rec_groups)}），后来的分组不上色")
            elif tint in used:
                errors.append(f"分组「{g}」用了 {tint}，但这组图里 {tint} 已经属于「{used[tint]}」")

    return {"facts": f, "errors": errors, "warnings": warnings, "groups": mapping, "focus": bool(focus), "record": record}


def cmd_check(args) -> None:
    r = run_check(args.svg, args.series)
    body = {"ok": not r["errors"], "accent": r["facts"]["accent"], "focus": r["focus"],
            "groups": r["groups"], "errors": r["errors"], "warnings": r["warnings"]}
    if args.series:
        body["series"] = args.series
    out(body, 0 if not r["errors"] else 1)


# ---------------------------------------------------------------- record

def load_record(path: str, must_exist: bool = False) -> dict:
    p = Path(path)
    if not p.exists():
        if must_exist:
            fail(f"找不到配色记录 {path}")
        return {"version": 1, "accent": None, "groups": {}}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        fail(f"配色记录 {path} 读不了：{e}")
    if not isinstance(data, dict) or not isinstance(data.get("groups", {}), dict):
        fail(f"配色记录 {path} 的格式不对：应为 {{\"version\": 1, \"accent\": …, \"groups\": {{…}}}}")
    unknown = sorted(set(data) - {"version", "accent", "groups"})
    if unknown:
        fail(f"配色记录 {path} 里有不认识的键：{', '.join(unknown)}")
    if data.get("accent") not in (None, *ACCENTS):
        fail(f"配色记录 {path} 的强调色 {data.get('accent')!r} 不在色池里")
    bad = {g: t for g, t in data.get("groups", {}).items() if t not in TINTS}
    if bad:
        fail(f"配色记录 {path} 里有不在色池里的底色：{bad}")
    data.setdefault("version", 1)
    data.setdefault("groups", {})
    return data


def cmd_record(args) -> None:
    series = args.series or str(Path(args.svg).resolve().parent / "palette.json")
    r = run_check(args.svg, None)
    if r["errors"]:
        fail("这张图没通过配色检查，先修好再记录", *r["errors"])
    rec = load_record(series)
    accent = r["facts"]["accent"]
    errors = []
    if rec.get("accent") and accent and rec["accent"] != accent:
        errors.append(f"强调色和记录不一致：记录是 {rec['accent']}，这张图是 {accent}")
    groups = dict(rec["groups"])
    added = {}
    for g, tint in r["groups"].items():
        if g in groups:
            if groups[g] != tint:
                errors.append(f"分组「{g}」：记录里是 {groups[g]}，这张图用了 {tint}")
            continue
        owner = next((k for k, v in groups.items() if v == tint), None)
        if len(groups) >= MAX_GROUPS:
            errors.append(f"分组「{g}」：记录里已经有 {MAX_GROUPS} 个上色分组（{'、'.join(groups)}），后来的分组不上色")
        elif owner:
            errors.append(f"分组「{g}」用了 {tint}，但记录里 {tint} 已经属于「{owner}」")
        else:
            groups[g] = tint
            added[g] = tint
    if errors:
        fail(*errors, series=series)
    rec = {"version": 1, "accent": rec.get("accent") or accent, "groups": groups}
    Path(series).write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out({"ok": True, "series": series, "accent": rec["accent"], "groups": groups, "added": added})


# ---------------------------------------------------------------- list

def cmd_list(_args) -> None:
    out({"ok": True, **pool()})


class Parser(argparse.ArgumentParser):
    def error(self, message):
        fail(f"参数错误：{message}", usage=self.format_usage().strip())


def main(argv=None) -> None:
    ap = Parser(prog="palette.py", description="editorial-diagram 的配色工具")
    sub = ap.add_subparsers(dest="cmd", parser_class=Parser)
    sub.add_parser("list", help="列出色池")
    a = sub.add_parser("accent", help="把图的强调色整套换成另一族")
    a.add_argument("svg")
    a.add_argument("name", help="orange | slate | olive")
    a.add_argument("-o", "--output", help="写到另一个文件（默认原地改写）")
    c = sub.add_parser("check", help="校验配色规则（只读）")
    c.add_argument("svg")
    c.add_argument("--series", help="这组图的配色记录 palette.json")
    r = sub.add_parser("record", help="把图的配色并入这组图的记录")
    r.add_argument("svg")
    r.add_argument("--series", help="配色记录路径（默认图同目录的 palette.json）")
    args = ap.parse_args(argv)
    if not args.cmd:
        fail("缺少子命令：list | accent | check | record", usage=ap.format_usage().strip())
    {"list": cmd_list, "accent": cmd_accent, "check": cmd_check, "record": cmd_record}[args.cmd](args)


if __name__ == "__main__":
    main()
