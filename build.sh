#!/usr/bin/env bash
# macOS/Linux 构建：./build.sh [zanc 额外参数]  → build/mac/powder
set -euo pipefail
cd "$(dirname "$0")"
ZAN_HOME="${ZAN_HOME:-$HOME/Desktop/zan-lang}"
OUT="${OUT:-build/mac/powder}"
mkdir -p "$(dirname "$OUT")"
rm -f "$OUT"   # 先删旧产物：编译失败时 test -x 才能报错，不会误用旧二进制
"$ZAN_HOME/build/zanc" client/src ../common/kit ../common/platform/src --auto-stdlib --package-project "$ZAN_HOME" --publish --link-mode static "$@" -o "$OUT" 2>&1 \
  | grep -v -E "debug info with an invalid version|duplicate libraries|nounwind|^Optimization report|^  (Escape|ARC|DCE|Devirt):|static-driver library" || true
test -x "$OUT"
