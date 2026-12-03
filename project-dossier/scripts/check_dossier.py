#!/usr/bin/env python3
"""档案格式自检：只报告可机械发现的问题，不判断内容。输出 JSON 到 stdout。

检查项：
  date_cn       「11 月 10 日」这类日期写法（应为 MM-DD）
  pt_words      「3 个点」「个百分点」（应为 pt）
  links         正文里的 http(s) 链接（档案不贴链接；--allow-domain 可放行）
  meta          写作元说明（「用词与」「按同一格式」「不重复」「样稿」等）
  ai_user       「用户」一词（档案主人应写「我」；确实指产品用户的行可忽略）
  bare_ref      让读者跳转的裸编号，如「见 X4」「事故 I3 里」，需人工判断是否改成写出内容；
                编号作括注（「……争论了一个月（D15）」）是允许的写法，不报；标题行不报
  glossary      --glossary 给出的被替换叫法仍有残留（JSON：{"旧叫法": "统一叫法"}）
  run_prefix    --run-ids 给出的评测批次号没有带「run 」前缀（表格行、列表顿号后的除外）

用法：
  check_dossier.py <目录或文件...> [--glossary terms.json] [--allow-domain example.com]
                   [--run-ids 520,570,652]
路径不存在或读不了时输出 {"ok": false, ...} 并以 1 退出。
这只是补查格式。交付前仍要逐篇从头到尾读一遍。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

META = ["用词与", "按同一格式", "同一格式记", "不重复", "样稿", "见主文", "指主文", "主文第"]
CHECKS = {
    "date_cn": re.compile(r"\d{1,2} ?月 ?\d{1,2} ?日"),
    "pt_words": re.compile(r"个百分点|\d\s*个点(?![子击评])"),
    "links": re.compile(r"https?://[^\s)>\]]+"),
    "ai_user": re.compile(r"用户"),
    "bare_ref": re.compile(r"见 ?[A-Z]\d{1,2}(?!\d)|(?:决策|实验|事故) ?[A-Z]\d{1,2}(?!\d)"),
}
FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.S)


def fail(error: str) -> None:
    print(json.dumps({"ok": False, "error": error}, ensure_ascii=False))
    raise SystemExit(1)


def files(targets: list[str]) -> list[Path]:
    out: list[Path] = []
    for t in targets:
        p = Path(t)
        if p.is_dir():
            out.extend(sorted(p.rglob("*.md")))
        elif p.is_file():
            out.append(p)
        else:
            fail(f"路径不存在：{t}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets", nargs="+")
    ap.add_argument("--glossary", type=Path)
    ap.add_argument("--allow-domain", action="append", default=[])
    ap.add_argument("--run-ids", default="")
    a = ap.parse_args()

    glossary = {}
    if a.glossary:
        try:
            glossary = json.loads(a.glossary.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            fail(f"--glossary 读不了：{e}")
        if not isinstance(glossary, dict):
            fail('--glossary 应为 JSON 对象：{"旧叫法": "统一叫法"}')
    run_ids = [r.strip() for r in a.run_ids.split(",") if r.strip()]
    run_re = re.compile(r"(?<![\d./-])(" + "|".join(map(re.escape, run_ids)) + r")(?![\d%./])") if run_ids else None

    targets = files(a.targets)
    findings = []
    for f in targets:
        try:
            text = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            fail(f"读不了 {f}：{e}")
        fm = FRONTMATTER.match(text)
        fm_lines = fm.group(0).count("\n") if fm else 0
        in_code = False
        for no, line in enumerate(text.splitlines(), 1):
            if no <= fm_lines:
                continue
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for name, rx in CHECKS.items():
                for m in rx.finditer(line):
                    if name == "links" and any(d in m.group(0) for d in a.allow_domain):
                        continue
                    if name == "bare_ref" and line.lstrip().startswith("#"):
                        continue  # 标题里的编号是在定义它，不是引用
                    findings.append({"file": str(f), "line": no, "check": name, "match": m.group(0)})
            for w in META:
                if w in line:
                    findings.append({"file": str(f), "line": no, "check": "meta", "match": w})
            for old, new in glossary.items():
                if old in line:
                    findings.append({"file": str(f), "line": no, "check": "glossary", "match": old, "use": new})
            if run_re and not line.lstrip().startswith("|"):
                for m in run_re.finditer(line):
                    pre = line[max(0, m.start() - 6):m.start()]
                    if "run " in pre or pre.endswith("、"):
                        continue
                    findings.append({"file": str(f), "line": no, "check": "run_prefix", "match": m.group(0)})
    summary: dict[str, int] = {}
    for x in findings:
        summary[x["check"]] = summary.get(x["check"], 0) + 1
    json.dump({"ok": True, "files": len(targets), "summary": summary, "findings": findings},
              sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
