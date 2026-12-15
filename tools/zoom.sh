#!/bin/sh
# 写真の一部を拡大し、原寸の step 画素ごとに線を引く(画素を読むため)。x0, y0 は step の倍数に丸める。
#   tools/zoom.sh 写真 x0 y0 幅 高さ 倍率 step 出力
#   線は step ごとに薄い黄、5*step ごとに赤。左上の線が (x0, y0)。
set -e
p="$1"; s="$6"; st="$7"
x0=$(( $2 / st * st )); y0=$(( $3 / st * st ))
g=$(( st * s )); G=$(( st * s * 5 ))
ffmpeg -y -loglevel error -i "$p" -vf "crop=$4:$5:$x0:$y0,scale=iw*$s:ih*$s:flags=neighbor,drawgrid=w=$g:h=$g:t=1:c=yellow@0.45,drawgrid=w=$G:h=$G:t=1:c=red@0.8" "$8"
echo "左上 = ($x0, $y0)、黄 $st 画素ごと、赤 $((st*5)) 画素ごと"
