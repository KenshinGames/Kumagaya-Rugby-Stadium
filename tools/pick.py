# blender -b build/kumagaya.blend -P pick.py -- EE x,y x,y ...  (元の写真の画素) : その画素に写っている物の名前・素材・位置
import bpy,sys,json,math
from mathutils import Vector
import os; sys.path.insert(0, os.path.join(os.path.dirname(bpy.data.filepath), '..', 'tools'))
from px3d import Cam
a=sys.argv[sys.argv.index('--')+1:]
c=Cam(a[0]); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for p in a[1:]:
    x,y=map(float,p.split(',')); o=Vector(c.loc); d=Vector(c.ray(x,y)); n=0
    while n<4:
        ok,loc,nrm,fi,ob,m=sc.ray_cast(dg,o,d)
        if not ok: print('PICK',p,'空'); break
        me=ob.evaluated_get(dg).data
        mat=me.materials[me.polygons[fi].material_index].name if me.materials else '-'
        print('PICK',p,ob.name,mat,'(%.2f %.2f %.2f)'%tuple(loc),'法線 (%.2f %.2f %.2f)'%tuple(nrm),'距離 %.2f'%(loc-Vector(c.loc)).length)
        o=loc+d*.01; n+=1
        if n>=2: break
