#!/usr/bin/env bash
# macOS/Linux 构建：./build.sh [zanc 额外参数]  → build/mac/powder
set -euo pipefail
cd "$(dirname "$0")"
ZAN_HOME="${ZAN_HOME:-$HOME/Desktop/zan-lang}"
OUT="${OUT:-build/mac/powder}"
mkdir -p "$(dirname "$OUT")"
python3 ../tools/lang.py gen client/src >/dev/null
rm -f "$OUT"   # 先删旧产物：编译失败时 test -x 才能报错，不会误用旧二进制
# common/kit/KitWin.zan 在当前 zanc 下 GuiHost 有歧义，改用 client/src/PwWin.zan（本地副本），其余 kit 文件照常编译
KIT_FILES=$(ls ../common/kit/*.zan | grep -v KitWin.zan)
"$ZAN_HOME/build/zanc" client/src $KIT_FILES ../common/platform/src --auto-stdlib --package-project "$ZAN_HOME" --publish --link-mode static "$@" -o "$OUT" 2>&1 \
  | grep -v -E "debug info with an invalid version|duplicate libraries|nounwind|^Optimization report|^  (Escape|ARC|DCE|Devirt):|static-driver library" || true
test -x "$OUT"
