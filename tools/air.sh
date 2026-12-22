#!/bin/sh
# 空中写真(refs/map/grid10m.png、10 m の目盛り入り)の一部を拡大: tools/air.sh Xmin Xmax Ymin Ymax 倍率 出力   (上が +X、左が +Y)
x=$(python3 -c "print(1250-5*($4))"); y=$(python3 -c "print(1250-5*($2))"); w=$(python3 -c "print(5*($4-($3)))"); h=$(python3 -c "print(5*($2-($1)))")
ffmpeg -y -loglevel error -i refs/map/grid10m.png -vf "crop=$w:$h:$x:$y,scale=iw*$5:ih*$5:flags=lanczos,drawgrid=w=25*$5:h=25*$5:t=1:c=yellow@0.35,setsar=1" -q:v 2 "$6" && echo "$6 ($w x $h) 左上 = X $2, Y $4、線は 5 m ごと"
