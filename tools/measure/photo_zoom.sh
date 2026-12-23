# photo_zoom.sh KEY x y w h scale out [gamma]
P=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
F=$($P -c "
import sys; sys.path.insert(0,'tools')
from px3d import Cam
print(Cam('$1').file)")
WH=$(ffprobe -v error -select_streams v -show_entries stream=width,height -of csv=p=0 "$F")
python3 -c "
W,H=map(int,'$WH'.split(',')[:2])
assert $2+$4<=W and $3+$5<=H, ('はみ出し',W,H)" || exit 1
ffmpeg -v error -y -i "$F" -vf "crop=$4:$5:$2:$3,scale=iw*${6}:ih*${6}:flags=lanczos,eq=gamma=${8:-1.2}" "$7"
