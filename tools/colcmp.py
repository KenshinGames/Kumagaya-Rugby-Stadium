"""写真と描いた絵の、同じ場所の色を比べる(カメラは解いてあるので、同じ画素が同じ物)。
  <Blender の python> tools/colcmp.py 02 03 11      先に compare.py で out/compare/NN_*.jpg を描いておく
場所は PATCH に、幅 1500 の絵での (x, y, 幅, 高さ) で書く。出る数字は sRGB の平均(明るさは線形で平均)と、線形の比 写真/絵。"""
import glob, re, subprocess, sys
import numpy as np
PATCH = {
 "02": dict(空上=(700,60,300,60), 空中=(400,250,250,40), 空下=(330,430,250,25), 芝奥=(400,585,200,20), 芝中=(650,640,200,25), 芝手前=(420,830,150,20), 芝右=(1150,700,150,20), 緑帯=(66,720,20,60),
            前壁=(570,945,40,12), 前の床=(700,948,20,10), 北上段=(200,485,560,25), 北下段=(200,518,420,20), 東下段=(1080,570,180,20), 屋根の縁=(1100,352,60,5), 客席手前=(1000,960,300,80), 前の座席=(700,935,180,30)),
 "03": dict(空上=(500,60,400,60), 空下=(500,380,150,20), 芝中=(700,640,200,30), 芝手前=(900,800,200,30)),
 "11": dict(空上=(900,40,400,40), 空中=(1000,220,300,40), 空下=(1050,325,300,15), 山=(1050,372,250,8), 芝日なた=(1300,590,60,20), 芝日かげ=(1040,512,60,10), 北上段=(950,415,500,22), 北下段=(950,450,400,18), 西下段かげ=(1150,720,200,100),
            床かげ=(75,800,60,60), 床かげ2=(560,740,50,40), 通路=(895,670,30,25), 席かげ=(360,790,60,60), 箱の壁=(430,290,80,25), 箱の屋根の裏=(610,255,60,15), 出入口の壁=(740,690,80,10), 前の通路=(1340,703,6,3)),
 "09": {}, "04": {}, "05": {},
}
lin = lambda v: np.where(v <= .04045, v/12.92, ((v+.055)/1.055)**2.4)
srgb = lambda v: np.where(v <= .0031308, v*12.92, 1.055*np.maximum(v,1e-9)**(1/2.4)-.055)
def load(p, w=1500):
    a = [int(q) for q in subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=width,height","-of","csv=p=0",p],capture_output=True,text=True).stdout.strip().split(",")[:2]]
    h = round(w*a[1]/a[0])
    r = subprocess.run(["ffmpeg","-v","error","-i",p,"-vf","scale=%d:%d:flags=area"%(w,h),"-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(h,w,3)/255.0
src = open("scripts/compare.py",encoding="utf-8").read()
for n in sys.argv[1:]:
    ref = re.search(r'\("%s[^"]*", "([^"]+)"'%n,src).group(1)
    A = load("refs/commons/"+ref); B = load([f for f in glob.glob("out/compare/%s_*.jpg"%n) if "_blend" not in f][0])
    print("==", n)
    for k,(x,y,w,h) in PATCH[n].items():
        a, b = (lin(I[y:y+h,x:x+w].reshape(-1,3)).mean(0) for I in (A,B))
        print("  %-8s 写真 %s  絵 %s  比 %s" % (k, *(" ".join("%3d"%round(v*255) for v in srgb(q)) for q in (a,b)), " ".join("%.2f"%v for v in a/np.maximum(b,1e-4))))
