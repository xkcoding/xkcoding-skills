#!/usr/bin/env python3
"""项目的 git 考古统计：提交量、作者、按月分布、tag、标识符首次出现。

只做统计，不做判断。输出一个 JSON 到 stdout；失败时输出 {"ok": false, ...} 并以 1 退出。

用法：
  git_archaeology.py --repo <仓库> [--path <子目录>] [--since 2026-03-01] [--until 2026-12-01]
                     [--author <名字片段>] [--all-branches]
                     [--ident FOO_ENABLED --ident FOO_LEGACY_MODE ...]
                     [--ident-scan 'FOO_[A-Z0-9_]+'] [--version-regex '(\\d+\\.\\d+\\.\\d+)']

--all-branches 统计所有分支；不加只统计当前分支。两种口径的提交数可能差很多，写进档案时注明。
               标识符追踪也用同一口径。
--ident        逐个追踪标识符（开关名、函数名、文件名）的首次与末次出现提交（git log -S）。
               不受 --since / --until 限制：首次出现要看完整历史。每个标识符一次 git log -S，较慢。
--ident-scan   用正则（Python 语法）扫描 --path 下已被 git 跟踪的文件，把匹配到的全部标识符加入追踪。

输出里的版本信息：
  tags                  仓库的 tag 与创建日期（tag 是整个仓库的，不受 --path 限制；
                        --since / --until 为 YYYY-MM-DD 时按日期过滤）
  versions_in_subjects  从提交说明里按 --version-regex 抓到的版本号，常混进依赖或工具的版本，只作补充
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import subprocess
import sys
from pathlib import Path

SEP = "\x1f"
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def fail(error: str, **extra) -> None:
    print(json.dumps({"ok": False, "error": error, **extra}, ensure_ascii=False))
    raise SystemExit(1)


def git(repo: Path, *args: str) -> str:
    res = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if res.returncode != 0:
        fail(res.stderr.strip(), cmd=["git", *args])
    return res.stdout


def scope_args(a: argparse.Namespace) -> list[str]:
    return ["--all"] if a.all_branches else []


def range_args(a: argparse.Namespace) -> list[str]:
    out = []
    if a.since:
        out.append(f"--since={a.since}")
    if a.until:
        out.append(f"--until={a.until}")
    return out


def path_args(a: argparse.Namespace) -> list[str]:
    return ["--", a.path] if a.path else []


def commits(a: argparse.Namespace) -> list[dict]:
    fmt = SEP.join(["%H", "%h", "%an", "%ad", "%s"])
    raw = git(a.repo, "log", f"--format={fmt}", "--date=short", *scope_args(a), *range_args(a), *path_args(a))
    rows = []
    for line in raw.splitlines():
        parts = line.split(SEP)
        if len(parts) == 5:
            rows.append(dict(zip(["sha", "short", "author", "date", "subject"], parts)))
    return rows


def tags(a: argparse.Namespace) -> list[dict]:
    fmt = SEP.join(["%(refname:short)", "%(creatordate:short)", "%(objectname:short)"])
    raw = git(a.repo, "for-each-ref", "refs/tags", "--sort=creatordate", f"--format={fmt}")
    out = []
    for line in raw.splitlines():
        parts = line.split(SEP)
        if len(parts) != 3:
            continue
        name, date, short = parts
        if a.since and ISO_DATE.match(a.since) and date < a.since:
            continue
        if a.until and ISO_DATE.match(a.until) and date > a.until:
            continue
        out.append({"tag": name, "date": date, "short": short})
    return out


def ident_history(a: argparse.Namespace, ident: str) -> dict:
    fmt = SEP.join(["%h", "%an", "%ad", "%s"])
    raw = git(a.repo, "log", f"-S{ident}", "--reverse", f"--format={fmt}", "--date=short",
              *scope_args(a), *path_args(a))
    hits = [dict(zip(["short", "author", "date", "subject"], l.split(SEP))) for l in raw.splitlines() if l]
    return {"ident": ident, "first": hits[0] if hits else None, "last": hits[-1] if hits else None,
            "changes": len(hits), "history": hits}


def scan_idents(a: argparse.Namespace) -> list[str]:
    try:
        pat = re.compile(a.ident_scan)
    except re.error as e:
        fail(f"--ident-scan 不是合法的正则：{e}")
    root = Path(git(a.repo, "rev-parse", "--show-toplevel").strip())
    tracked = git(a.repo, "ls-files", "-z", "--full-name", *(["--", a.path] if a.path else [])).split("\0")
    found: set[str] = set()
    for name in tracked:
        if not name:
            continue
        try:
            text = (root / name).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for m in pat.finditer(text):
            found.add(m.group(0))
    return sorted(found)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--repo", required=True, type=Path)
    p.add_argument("--path", default="")
    p.add_argument("--since")
    p.add_argument("--until")
    p.add_argument("--author", help="档案主人的作者名片段，用于按月统计本人提交")
    p.add_argument("--version-regex", default=r"(\d+\.\d+\.\d+(?:[.-][\w.]+)?)")
    p.add_argument("--ident", action="append", default=[])
    p.add_argument("--ident-scan")
    p.add_argument("--all-branches", action="store_true", help="统计所有分支（git log --all）；不加只统计当前分支")
    a = p.parse_args()

    rows = commits(a)
    by_author = collections.Counter(r["author"] for r in rows)
    by_month = collections.defaultdict(collections.Counter)
    for r in rows:
        by_month[r["date"][:7]][r["author"]] += 1
    mine = None
    if a.author:
        mine_rows = [r for r in rows if a.author in r["author"]]
        mine = {"commits": len(mine_rows), "share": round(len(mine_rows) / len(rows), 3) if rows else 0,
                "by_month": dict(sorted(collections.Counter(r["date"][:7] for r in mine_rows).items()))}

    try:
        vre = re.compile(a.version_regex)
    except re.error as e:
        fail(f"--version-regex 不是合法的正则：{e}")
    versions: dict[str, dict] = {}
    for r in reversed(rows):
        m = vre.search(r["subject"])
        if m and m.group(1) not in versions:
            versions[m.group(1)] = {"date": r["date"], "short": r["short"], "author": r["author"], "subject": r["subject"]}

    idents = list(dict.fromkeys(a.ident + (scan_idents(a) if a.ident_scan else [])))
    out = {
        "ok": True,
        "repo": str(a.repo), "path": a.path, "since": a.since, "until": a.until,
        "scope": "all branches" if a.all_branches else "current branch",
        "total_commits": len(rows),
        "first_commit": rows[-1] if rows else None, "last_commit": rows[0] if rows else None,
        "authors": dict(by_author.most_common()),
        "by_month": {k: dict(v.most_common()) for k, v in sorted(by_month.items())},
        "mine": mine,
        "tags": tags(a),
        "versions_in_subjects": versions,
        "idents": [ident_history(a, i) for i in idents],
    }
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
