#!/usr/bin/env bash
# 多语言巡演截图：client/tools/tour-lang.sh <lang>...  → shots/i18n/<lang>/*.png
# 输出里出现 "[lang] missing" 说明该语言缺键。
set -u
cd "$(dirname "$0")/../.."
ROOT="$(pwd)"
for L in "$@"; do
  D="$ROOT/shots/i18n/$L"
  mkdir -p "$D"
  find "$D" -maxdepth 1 -type f \( -name '*.png' -o -name '*.zpx' \) -delete
  KIT_LANG="$L" KIT_MUTE=1 KIT_OFFSCREEN=1 PW_TOUR="$D" timeout 300 ./build/mac/powder 2>&1 | grep -E "\[lang\]|rror" | head -20
  python3 ../tools/mac/zpx2png.py "$D"/*.zpx >/dev/null
  find "$D" -maxdepth 1 -type f -name '*.zpx' -delete
  echo "$L: $(ls "$D" | wc -l | tr -d ' ') shots"
done
