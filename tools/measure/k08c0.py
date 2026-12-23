import sys,json; sys.path.insert(0,'tools')
import numpy as np
from px3d import Cam
c=Cam('K08'); L=json.load(open('build/seatlist.json'))
R={'27':((0,1260),3.4,('west_c0',4,9,0),[(328,866),(487,763),(625,668),(752,587),(862,516),(965,450),(1053,390),(1141,335),(1222,278),(1302,230)],(238,1510)),
   '26':((380,1340),3.4,('west_c0',4,8,0),[(450,933),(521,797),(592,692),(652,603),(710,508),(757,425),(800,360),(842,295),(880,232)],(402,1530))}
if len(sys.argv)>1: exec(open(sys.argv[1]).read())
for r,((ox,oy),sc,key,pt,lab) in R.items():
    G=sorted([a for a in L[key[0]] if tuple(a[:3])==key[1:]],key=lambda a:a[3]); 
    A,B=np.array(G[0][5:8]),np.array(G[-1][5:8]); e=(B-A)/np.linalg.norm(B-A); n=np.array([-e[1],e[0],0]); sgn=np.sign(np.array(G[0][8:10])@e[:2])
    h=np.array([c.hit(ox+x/sc,oy+y/sc,'z',A[2]-.752+.656) for x,y in pt])-A
    E=h@e-sgn*.088; N=h@n; k=np.arange(len(pt)); a,b=np.polyfit(k,E,1)
    print(r,'席数 モデル',len(G),'写真',len(pt),'間隔 %.3f(モデル %.3f)'%(a,np.linalg.norm(B-A)/(len(G)-1)),'最初の席 e %.3f 最後の席 e %.3f(モデル 0〜%.3f)'%(b,b+a*(len(pt)-1),np.linalg.norm(B-A)),'n',np.round(N,2),'残差',np.round(E-a*k-b,3))
    if lab: h=np.array(c.hit(ox+lab[0]/sc,oy+lab[1]/sc,'z',A[2]-.752+.2331))-A; print('   札 e %.3f n %.3f'%(h@e,h@n))
