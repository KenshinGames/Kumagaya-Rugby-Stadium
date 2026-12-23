import sys; sys.path[:0]=['tools/measure','tools']
from yz import *
def tri(o):
    A=np.zeros((3,3)); b=np.zeros(3)
    for k,p in o:
        c=cam(k); l=np.array(c.loc,float); r=np.array(c.ray(*p),float); r/=np.linalg.norm(r)
        M=np.eye(3)-np.outer(r,r); A+=M; b+=M@l
    s=np.linalg.solve(A,b)
    e=[]
    for k,p in o:
        q=cam(k).proj(tuple(s)); e.append(f"{k}({p[0]-q[0]:+.1f},{p[1]-q[1]:+.1f})")
    return s,e
W=lambda x,y:(2740+x/2.4,2420+y/2.4); K=lambda x,y:(1850+x/2.2,1650+y/2.2); SS=lambda x,y:(1750+x/3.4,1560+y/3.4)
if __name__=='__main__':
    inv={'WS':lambda q:((q[0]-2740)*2.4,(q[1]-2420)*2.4),'K07':lambda q:((q[0]-1850)*2.2,(q[1]-1650)*2.2),'SSs':lambda q:((q[0]-1750)*3.4,(q[1]-1560)*3.4)}
    for n,p in {'kink-out':(-63.8,42.7,2.05),'kink-in':(-69,42.75,3.27),'prow':(-71.55,42.8,3.27),'inner wall +X end':(-63.5,44.8,2.8),'inner wall top corner':(-68,45.2,2.8),'side wall front end':(-68.2,43.36,2.8)}.items():
        print(n,p,{k:tuple(round(float(v)) for v in f(cam(k).proj(p))) for k,f in inv.items()})
    T={'inner wall, corner w. side wall (outer top)':[('WS',W(85,520)),('K07',K(1345,860))],
       'rail corner side/front':[('WS',W(740,585)),('K07',K(1488,672))],
       'rail corner side/inner':[('WS',W(120,455)),('K07',K(1338,802))],
       'rail end inner':[('WS',W(305,315)),('K07',K(903,735))],
       'inner end return front':[('WS',W(720,260)),('K07',K(130,655)),('SSs',SS(960,615))],
       'inner end top corner':[('WS',W(612,150)),('K07',K(125,685))],
       'front rail kink (upper)':[('WS',W(520,860)),('K07',K(710,720))],
       'front hi-rail start':[('WS',W(1130,335)),('K07',K(290,628))],
       'front rail2 kink':[('WS',W(1005,525)),('K07',K(710,720))]}
    for n,o in T.items():
        s,e=tri(o); print(f"{n:45s} ({s[0]:.2f},{s[1]:.2f},{s[2]:.2f})",*e)
