#!/bin/sh
# 写真を切り出して拡大する: tools/crop.sh ファイル x y w h(0〜1) 出力 [幅]
ffmpeg -y -loglevel error -i "$1" -vf "crop=iw*$4:ih*$5:iw*$2:ih*$3,scale=${7:-1500}:-2" -q:v 3 "$6" && echo "$6"
