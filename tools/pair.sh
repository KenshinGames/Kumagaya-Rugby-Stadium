#!/bin/sh
# 参考写真と描いた絵の同じ所を大きく切り出して上下に並べる(細部の見比べ用)
#   tools/pair.sh 番号 [x y w h] [出力名]     x y w h は 0〜1 の割合(省くと全体)
# 例: tools/pair.sh 06 0.4 0.3 0.4 0.5
cd "$(dirname "$0")/.."
N=$1; X=${2:-0}; Y=${3:-0}; W=${4:-1}; H=${5:-1}; T=${6:-}
R=$(ls out/compare/$N*.jpg | grep -v _blend | head -1)
F=$(python3 - "$N" <<'PY'
import re,sys
s=open("scripts/compare.py",encoding="utf-8").read()
m=re.search(r'\("%s[^"]*", "([^"]+)"'%sys.argv[1],s); print(m.group(1))
PY
)
mkdir -p out/pair
O=out/pair/$N$T.jpg
C="crop=iw*$W:ih*$H:iw*$X:ih*$Y,scale=1500:-2,setsar=1"
ffmpeg -y -loglevel error -i "refs/commons/$F" -i "$R" -filter_complex "[0]$C[a];[1]$C[b];[b][a]scale2ref=iw:ih[b2][a2];[a2][b2]vstack" -q:v 3 "$O" && echo "$O"
