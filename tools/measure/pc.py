# pc.py 並べた切り抜き.jpg 名前=x,y,w,h …(上=写真 の座標)[名前=x,y,w,h@x2,y2(絵の側の位置)]
import sys,subprocess,json,numpy as np
f=sys.argv[1]; W,H=map(int,subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',f],capture_output=True,text=True).stdout.strip().split(',')[:2])
I=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout,np.uint8).reshape(H,W,3)/255.
lin=lambda v:np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4); srgb=lambda v:np.where(v<=.0031308,v*12.92,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)
tall=H<W*.9 and False
for q in sys.argv[2:]:
    k,v=q.split('='); a=v.split('@'); x,y,w,h=map(int,a[0].split(',')); x2,y2=map(int,a[1].split(',')) if len(a)>1 else (x,y)
    p=lin(I[y:y+h,x:x+w].reshape(-1,3)).mean(0); r=lin(I[H//2+y2:H//2+y2+h,x2:x2+w].reshape(-1,3)).mean(0)
    t=lambda c:' '.join('%3d'%round(float(u)*255) for u in srgb(c)); print('%-8s 写真 %s 絵 %s 比 %s'%(k,t(p),t(r),' '.join('%.2f'%u for u in p/np.maximum(r,1e-4))))
