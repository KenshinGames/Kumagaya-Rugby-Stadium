#!/bin/sh
# 目盛りつきの拡大: tools/zg.sh 写真 x y w h 出力 [倍率] [目盛り(元の画素)]
S=${7:-2.5}; G=${8:-50}
ffmpeg -y -loglevel error -i "$1" -vf "crop=$4:$5:$2:$3,scale=iw*$S:ih*$S:flags=lanczos,drawgrid=w=$G*$S:h=$G*$S:t=1:c=yellow@0.55,setsar=1" -q:v 2 "$6"
