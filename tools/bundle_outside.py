import sys, json, math, numpy as np
sys.path.insert(0,'tools')
from bundle import project, lm, rob, basis
D=json.load(open('tools/cams/bundle.json')); sol=D['solved']
a=lambda s,x0,y0: (lambda X,Y:(x0+X/s,y0+Y/s))
k3a,k3b,k3c=a(1.2,0,1000),a(1.2,1200,1000),a(1.2,2150,1100)
b3a,b3b,b3c=a(1.15,0,1250),a(1.5,1050,1280),a(1.5,1950,1500)
f1b,f1c,f1d,f1e,f1a=a(1.15,0,1100),a(1.15,0,2000),a(1.15,1300,1450),a(1,2540,1450),a(.39,0,0)
O={
'K03':dict(RTs=(1429,728),GTs=(1587.5,743.8),TLs=(1781,990.6),RBs=(2942.5,610),SF1=(300,1026),SF3=(2286,1276.9),RBn=k3c(1423,450),
  SF2=k3b(940,163),PBt=k3c(1057,80),PNt=k3c(1172,245),P2t=k3c(1355,520),
  LLse=k3c(868,527),LLsw=k3c(713,530),ULse=k3c(838,147),ULsw=k3c(690,160),PJ1=k3c(690,368),PJ2=k3c(683,267),
  C1l=k3a(1110,380),C1r=k3a(1201,384),C2l=k3b(202,406),C2r=k3b(290,410),C0l=k3a(335,350),C0r=k3a(443,350),C3l=k3b(845,436),C3r=k3b(930,440),
  WLt=k3b(870,587),WRt=k3c(487,428),WS=k3c(513,455),L1=k3a(1110,590),L2=k3c(226,362),TKr=k3c(997,823),TKl=k3c(337,780),
  GBl=k3c(237,420),GBr=k3c(603,397),GTr=k3c(581,12)),
'B03':dict(RTs=(1070.6,1323.8),GTs=(1139,1341.9),GBs=(1276,1629),TLs=(1213.8,1489),RBs=(1650,1354),RBn=(2801,1673),SF1=b3a(465,392),
  SF2=b3a(1325,430),SF3=b3b(530,568),PBt=b3b(1250,455),PBj1=b3b(1250,560),PBj2=b3b(1243,703),PNt=b3c(245,190),PNj1=b3c(245,281),PNj2=b3c(243,409),
  WNtl=b3c(250,278),WNbl=b3c(248,378),OPt=b3c(245,438),OPb=b3c(245,503),P2t=b3c(988,340),
  LLse=b3b(855,785),LLsw=b3b(770,780),LLn=b3b(1135,620),LLe=b3b(1200,620),ULsw=b3b(780,550),ULse=b3b(865,553),
  C1l=b3a(763,525),C1r=b3a(803,525),C2l=b3a(986,533),C2r=b3a(1024,533),C0l=b3a(464,515),C0r=b3a(503,515),C3l=b3a(1270,544),C3r=b3a(1316,544),
  WLt=b3a(1253,610),WRt=b3b(395,750),WS=b3b(461,755),L1=b3a(630,652),L2=b3a(1003,652),TKr=b3b(648,962),TKl=b3a(1165,761),
  GBl=b3b(553,695),GBr=b3b(727,690),GTr=b3b(737,455),NMl=b3b(1003,185),NMr=b3b(1197,305),VNa=b3c(183,83),VNb=b3c(195,132)),
'F1':dict(RBs=f1a(222,83),PBt=f1d(1047,130),PBj1=f1d(1093,418),PBj2=f1d(1170,898),PNt=f1e(735,455),PNj1=f1e(805,665),
  WNtl=f1e(818,680),WNbl=f1e(908,915),OPt=f1e(970,1072),OPb=f1e(1040,1257),LLse=f1c(250,528),LLsw=f1c(175,650),LLn=f1d(708,610),LLe=f1d(1002,675),
  ULse=f1b(523,550),ULsw=f1b(437,712),PJ1=f1c(232,190),PJ2=f1b(305,972),NMl=f1a(418,215),NMr=f1a(748,425),VNa=(3022+0,1613),VNb=(3100,1737)),
'K02':{o[0]:tuple(o[1:3]) for o in D['obs']['K02']},
}
# F1 の換気口は左上の角と右下の角、B03 は読みにくいので軽くする
W={('B03','VNa'):.3,('B03','VNb'):.3,('B03','GTs'):.7,('B03','L1'):.4,('B03','ULse'):.5,('B03','LLse'):.6,('K03','GTr'):.5,('B03','GTr'):.5,('B03','PNj1'):.4}
PR={k:np.array(v[:3]) for k,v in sol['points'].items() if k in('RTs','GTs','GBs','TLs','RBs','RBn','SF1','SFw','TWtr','TWbr')}
names=['K03','B03','F1','K02']
C0=[]
for n in names:
    v=sol['cams'][n]; C0+=list(v['loc'])+[math.radians(v[k]) for k in('yaw','pitch','roll')]+[v['lens'],v['k1']]
C0=np.array(C0)
pts=sorted({k for n in names for k in O[n]})
ix={k:len(names)*8+3*i for i,k in enumerate(pts)}
X0={}
for k in pts:
    if k in PR: X0[k]=PR[k]; continue
    A=np.zeros((3,3)); b=np.zeros(3)
    for j,n in enumerate(names):
        if k in O[n]:
            c=C0[j*8:j*8+8]; r,u,f=basis(*c[3:6]); w=D['cams'][n]; g=c[6]/36*w['W']
            d=f+(O[n][k][0]-w['W']/2)/g*r+(w['H']/2-O[n][k][1])/g*u; d/=np.linalg.norm(d); M=np.eye(3)-np.outer(d,d); A+=M; b+=M@c[:3]
    X0[k]=np.linalg.solve(A+1e-6*np.eye(3),b)
p0=np.concatenate([C0]+[X0[k] for k in pts])
SAME=[ # 同じ鉛直線・同じ面・同じ高さ
 ('PBt','PBj1',0,.03),('PBt','PBj2',0,.03),('PBt','PBj1',1,.03),('PBt','PBj2',1,.03),('PNt','PNj1',0,.03),('PNt','PNj2',0,.03),('PNt','PNj1',1,.03),('PNt','PNj2',1,.03),
 ('PBt','PNt',1,.05),('PBt','PNt',2,.05),('PBj1','PNj1',2,.03),('PBj2','PNj2',2,.03),('PBt','P2t',1,.15),('PBt','P2t',2,.1),
 ('WNtl','WNbl',0,.05),('WNtl','WNbl',1,.05),('OPt','OPb',0,.05),('OPt','OPb',1,.05),('WNtl','OPt',0,.3),
 ('LLse','LLsw',0,.03),('LLse','LLsw',2,.03),('ULse','ULsw',0,.03),('ULse','ULsw',2,.03),('LLn','LLe',1,.03),('LLn','LLe',2,.03),('LLse','LLn',1,.05),('ULse','LLse',1,.1),
 ('ULsw','LLsw',1,.1),('PJ1','PJ2',0,.03),('PJ1','PJ2',1,.03),('GBl','GBr',0,.05),('GBl','GBr',2,.05),('GBr','GTr',0,.1),('GBr','GTr',1,.1),
 ('C1l','C1r',2,.03),('C2l','C2r',2,.03),('C1l','C2l',2,.05),('C0l','C0r',2,.05),('C3l','C3r',2,.05),('C3l','C2l',2,.15),('C0l','C1l',2,.15),
 ('SF1','SF2',2,.05),('SF2','SF3',2,.05),('SF1','SFw',0,.3),('SF1','SFw',2,.05),('RBs','RBn',1,.1),('RBs','RBn',2,.1),('WLt','WRt',0,.3),('WLt','WRt',2,.1),('TKl','TKr',2,.05),
 ('WS','WRt',1,.1),('L1','L2',2,.15)]
def fun(p):
    o=[]
    for j,n in enumerate(names):
        P=np.array([p[ix[k]:ix[k]+3] for k in O[n]]); q=np.array([O[n][k] for k in O[n]]); w=np.array([W.get((n,k),1.) for k in O[n]])[:,None]
        o.append(rob(((project(p[j*8:j*8+8],P,D['cams'][n]['W'],D['cams'][n]['H'])-q)*w/1.5).ravel()))
        o.append([(p[j*8+6]-{'K03':28.3,'B03':25.65,'F1':25.65,'K02':28.3}[n])/.25,p[j*8+7]/.012])
    for k in PR: 
        if k in ix: o.append((p[ix[k]:ix[k]+3]-PR[k])/.12)
    for s in SAME: o.append([(p[ix[s[0]]+s[2]]-p[ix[s[1]]+s[2]])/s[3]])
    return np.concatenate([np.ravel(v) for v in o])
p,r,J=lm(fun,p0,200)
cov=np.linalg.pinv(J.T@J); sd=np.sqrt(np.diag(cov))
for j,n in enumerate(names):
    c=p[j*8:j*8+8]; P=np.array([p[ix[k]:ix[k]+3] for k in O[n]]); q=np.array([O[n][k] for k in O[n]])
    e=project(c,P,D['cams'][n]['W'],D['cams'][n]['H'])-q
    print(n,'位置',np.round(c[:3],2),'±',np.round(sd[j*8:j*8+3],2),'角',np.round(np.degrees(c[3:6]),2),'焦点',round(c[6],2),'k1',round(c[7],4),'rms %.1f'%math.sqrt((e**2).sum(1).mean()),'悪い',sorted([(round(float(np.hypot(*v)),1),k) for v,k in zip(e,O[n])],reverse=True)[:5])
for k in pts: print('%-5s'%k,np.round(p[ix[k]:ix[k]+3],2),'±',np.round(sd[ix[k]:ix[k]+3],2),('前 %s'%np.round(PR[k],2) if k in PR else ''))
json.dump(dict(cams={n:p[j*8:j*8+8].tolist() for j,n in enumerate(names)},pts={k:p[ix[k]:ix[k]+3].tolist() for k in pts},obs={n:{k:list(v) for k,v in O[n].items()} for n in names}),open(sys.argv[1],'w'))
