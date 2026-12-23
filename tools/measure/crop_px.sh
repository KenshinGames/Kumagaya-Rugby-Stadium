# crop_px.sh ITEM KEY x y w h out : 写真の画素の枠を、並べて描く切り抜きの割合へ直して描く
P=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
R=$($P -c "
import sys; sys.path.insert(0,'tools')
from px3d import Cam
c=Cam('$2'); print('%.4f,%.4f,%.4f,%.4f'%($3/c.W,$4/c.H,$5/c.W,$6/c.H))")
zsh tools/measure/build_crop.sh - $1 ${7:-900} ${8:-24} "$R"
