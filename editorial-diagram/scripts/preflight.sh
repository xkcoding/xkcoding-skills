#!/bin/sh
# 第一次画图前的检查：渲染器在不在、渲染器能不能用上 Inter、有没有 ffmpeg。只检查，不安装。
# 输出三行：
#   renderer=ok <版本> | renderer=missing
#   font=installed | font=skipped | font=missing | font=unknown（没有渲染器时无从判断）
#   ffmpeg=ok <版本> | ffmpeg=missing（只影响动图：静态图、时间线检查、关键帧预览都不需要它）
# 字体检查是实际渲染一段文字，和一个不存在的字体名的渲染结果比较：两者相同，说明渲染器找不到这个字体。
# fc-list / fc-match 的结果不代表 rsvg-convert 实际用的字体，所以不用它们。
# 可选参数：要检查的字体名（默认 Inter）。

family=${1:-Inter}

ffmpeg_line() {
  if command -v ffmpeg >/dev/null 2>&1; then
    echo "ffmpeg=ok $(ffmpeg -version 2>/dev/null | head -n 1 | awk '{print $3}')"
  else
    echo "ffmpeg=missing"
  fi
}

if ! command -v rsvg-convert >/dev/null 2>&1; then
  echo "renderer=missing"
  echo "font=unknown"
  ffmpeg_line
  exit 0
fi
echo "renderer=ok $(rsvg-convert --version 2>/dev/null | head -n 1 | awk '{print $NF}')"

tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

probe() {
  printf '<svg xmlns="http://www.w3.org/2000/svg" width="320" height="60"><rect width="320" height="60" fill="#fff"/><text x="10" y="40" font-family="%s" font-size="28">Scheduler 0123</text></svg>' "$1" > "$tmp/p.svg"
  rsvg-convert "$tmp/p.svg" -o "$tmp/$2.png"
}

if probe "$family" a && probe "NoSuchFont-editorial-diagram" b && ! cmp -s "$tmp/a.png" "$tmp/b.png"; then
  echo "font=installed"
elif [ -f "$HOME/.config/editorial-diagram/skip-inter" ]; then
  echo "font=skipped"
else
  echo "font=missing"
fi
ffmpeg_line
