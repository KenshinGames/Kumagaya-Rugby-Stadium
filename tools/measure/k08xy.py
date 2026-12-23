import sys,json; sys.path.insert(0,'tools')
import numpy as np
from px3d import Cam
c=Cam('K08'); L=json.load(open('build/seatlist.json'))['west_c0_2']; idx={tuple(a[:4]):a for a in L}
pic={(4,7,1):[(424,112),(518,190),(630,272),(757,370),(900,488),(1072,620),(1280,775)],(4,6,1):[(987,242),(1123,328),(1280,428),(1462,543)],(4,8,1):[(96,342),(215,488),(366,666),(553,890)]}
start={(4,7,1):8,(4,6,1):7,(4,8,1):4}
a=idx[(4,7,1,8)]; e=np.array([idx[(4,7,1,8)][5]-idx[(4,7,1,0)][5],idx[(4,7,1,8)][6]-idx[(4,7,1,0)][6]]); e/=np.hypot(*e); n=np.array([-e[1],e[0]])
print('e',e,'角',np.degrees(np.arctan2(e[1],e[0])),a[5:])
for k,v in pic.items():
    A=[]
    for i,(x,y) in enumerate(v):
        s=idx[(*k,start[k]-i)]; h=c.hit(500+x/1.36364,1750+y/1.36364,'z',s[7]) if True else 0
        A.append(h[:2])
        m=np.array(s[5:7]); 
        print(k,start[k]-i,'写真 e %.3f n %.3f'%(np.dot(h[:2],e),np.dot(h[:2],n)),'模型 e %.3f n %.3f'%(m@e,m@n))
    A=np.array(A); d=np.diff(A,axis=0); print('  間隔',np.round(np.hypot(*d.T),3),'向き',np.round(np.degrees(np.arctan2(-d[:,1],-d[:,0])),1))
