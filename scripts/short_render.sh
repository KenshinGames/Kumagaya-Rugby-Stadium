#!/bin/bash
# ショート動画の本番のコマを、Blender を起動し直しながら描く(描けたコマは飛ばすので、止まっても流し直せばよい)
# 使い方: scripts/short_render.sh [1 回に描くコマ数]
cd "$(dirname "$0")/.." || exit 1
export PATH="/Applications/Blender.app/Contents/MacOS:$PATH"
LIMIT=${1:-45}
count() { find build/short/"$1" -name 'f*.jpg' ! -name '*.part.jpg' 2>/dev/null | wc -l | tr -d ' '; }
mkdir -p build/short
for s in 1:180 2:90 3:90 4:90 5:90 6:90 7:180; do
  id=${s%%:*}; n=${s##*:}
  while have=$(count s0$id); [ "$have" -lt "$n" ]; do
    echo "$(date +%H:%M:%S) カット $id: $have / $n"
    caffeinate -i blender -b build/kumagaya.blend -P scripts/short.py -- --shots "$id" --limit "$LIMIT" >> build/short/render.log 2>&1
    if [ "$(count s0$id)" -le "$have" ]; then echo "カット $id が進まない。build/short/render.log を見る"; exit 1; fi
  done
done
echo "$(date +%H:%M:%S) 全部描けた"
