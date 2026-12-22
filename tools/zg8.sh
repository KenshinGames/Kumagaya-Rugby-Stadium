#!/bin/sh
# 1 枚の写真から 600x400 の窓を 8 枚、目盛り(50 画素)つきで 2 列に並べる: tools/zg8.sh 写真 出力 "x,y" ×8
P=$1; OUT=$2; shift 2; D=$(mktemp -d); i=0
for w in "$@"; do i=$((i+1)); X=${w%,*}; Y=${w#*,}; "$(dirname "$0")/zg.sh" "$P" $X $Y 600 400 $D/$i.png 1.6 50 & done; wait
ffmpeg -y -loglevel error -i $D/1.png -i $D/2.png -i $D/3.png -i $D/4.png -i $D/5.png -i $D/6.png -filter_complex "[0][1]hstack[x];[2][3]hstack[y];[4][5]hstack[z];[x][y][z]vstack=3" -q:v 2 "$OUT"
