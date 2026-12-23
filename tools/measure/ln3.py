# 3D の直線を、複数の写真の画素の列から解く(光線と直線の距離を 0 に)
from tri3 import *
V=lambda x,y:(1300+x*1700/1500,1900+y*1700/1500); KC=lambda x,y:(2350+x/1.35,1650+y/1.35)
def rays(o):
    R=[]
    for k,p in o:
        c=cam(k); l=np.array(c.loc,float); r=np.array(c.ray(*p),float); R.append((l,r/np.linalg.norm(r),k))
    return R
def fit(o,x0):
    R=rays(o)
    def res(v):
        a,b,c,d=v; q=np.array([x0,a,c]); u=np.array([1,b,d]); e=[]
        for l,r,k in R:
            m=np.cross(u,r); e.append(((q-l)@m)/np.linalg.norm(m))
        return np.array(e)
    v=np.array([44.0,-1.0,4.0,-.5])
    for _ in range(60):
        f=res(v); J=np.array([(res(v+np.eye(4)[i]*1e-5)-f)/1e-5 for i in range(4)]).T
        v=v-np.linalg.lstsq(J,f,rcond=None)[0]
    return v,res(v)
def rep(n,o,x0,xs):
    v,e=fit(o,x0); print(n,'cm:',' '.join(f"{k}{x*100:+.1f}" for (k,_),x in zip(o,e)))
    for x in xs: print('   X %.2f Y %.3f Z %.3f'%(x,v[0]+v[1]*(x-x0),v[2]+v[3]*(x-x0)),end='')
    print('  平面の向き',np.round(np.array([1,v[1]])/np.hypot(1,v[1]),3),'上り/水平1m %.4f'%(abs(v[3])/np.hypot(1,v[1])))
    return v
if __name__=='__main__':
    WU=[('WS',p) for p in (W(0,800),V(1100,705),V(575,535),V(245,430),V(0,355))]
    WL=[('WS',p) for p in (W(120,985),W(0,950),V(1040,740),V(575,585),V(240,482),V(0,405))]
    KU=[('K07',KC(*p)) for p in ((690,513),(804,515),(1040,516),(1335,518),(1705,520))]
    KI=[('K07',KC(*p)) for p in ((770,566),(1003,572),(1295,581),(1665,595))]
    SU=[('SSs',SS(*p)) for p in ((0,500),(60,535),(120,571))]
    xs=(-72.6,-74,-76,-78)
    rep('上の外の縁 WS+K07+SSs',WU+KU+SU,-75,xs); rep('上の外の縁 WS+K07',WU+KU,-75,xs); rep('上の外の縁 K07+SSs',KU+SU,-75,xs); rep('WS+SSs',WU+SU,-75,xs)
