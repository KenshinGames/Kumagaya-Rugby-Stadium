import sys,subprocess; sys.path.insert(0,'tools')
import numpy as np
from px3d import Cam
# 使い方: ov3.py KEY x y w h scale out gamma  — 床の線を重ねる
key,x,y,w,h,s,out,g=sys.argv[1],*map(float,sys.argv[2:7]),sys.argv[7],sys.argv[8]
C=Cam(key); W,H=int(w*s)//2*2,int(h*s)//2*2
r=subprocess.run(['ffmpeg','-v','error','-i',C.file,'-vf',f'crop={int(w)}:{int(h)}:{int(x)}:{int(y)},eq=gamma={g},scale={W}:{H}','-f','rawvideo','-pix_fmt','rgb24','-'],stdin=subprocess.DEVNULL,capture_output=True)
im=np.frombuffer(r.stdout,np.uint8).reshape(H,W,3).copy()
def line(p,q,c):
    a=[C.proj(tuple(p[i]+(q[i]-p[i])*t for i in range(3))) for t in np.linspace(0,1,400)]
    for u in a:
        X,Y=(u[0]-x)*s,(u[1]-y)*s
        if 1<=X<W-2 and 1<=Y<H-2: im[int(Y):int(Y)+2,int(X):int(X)+2]=c
E_=dict(r=(255,0,0),g=(0,255,0),b=(0,160,255),y=(255,255,0),m=(255,0,255),c=(0,255,255))
exec(open(sys.argv[9]).read())
subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-i','-','-q:v','2',out],input=im.tobytes())
