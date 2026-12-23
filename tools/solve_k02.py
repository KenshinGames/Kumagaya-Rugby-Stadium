import sys,json,math,numpy as np
sys.path.insert(0,'tools')
from bundle import project,lm,rob,basis
D=json.load(open('tools/cams/bundle.json')); v=D['solved']['cams']['K02']; W,H=3648,2432
c0=np.array(list(v['loc'])+[math.radians(v[k]) for k in('yaw','pitch','roll')]+[v['lens'],v['k1']])
a=lambda i,u,w:((350,1500,2498)[i]+u/1.3,880+w/1.3)
PR={k:np.array(q[:3]) for k,q in D['solved']['points'].items() if k in('RTs','GTs','RBs','TWtr','TWbr')}
ob={o[0]:o[1:3] for o in D['obs']['K02']}
# 柱の前の面の、上の左右の角
T=[(0,88,312,180,318),(0,855,368,931,372),None,(1,547,455,602,457),(1,1013,487,1060,489),(2,120,516,159,517),(2,474,541,507,543),(2,783,563,813,565),(2,1057,583,1086,585)]
# 帯の縦の目地(上の端, 水平の目地)
J=[(0,360,66,349,232),(0,741,106,730,265),(0,1088,141,1079,294),(0,1407,176,1396,322),(1,205,206,194,346),(1,473,234,464,369),(1,723,260,714,388),(1,954,283,946,409),(1,1168,307,1162,427),(1,1368,326,1362,443),(2,256,346,249,459)]
E_=[(0,110,40,96,212)]   # 西の端の角(上, 水平目地)
def unpack(p): return p[:8],p[8],p[9],p[10],p[11],p[12:12+len(J)],p[-4:]
def fun(p,full=False):
    c,y0,d,xf,zt,jy,(yw,xb,zb,zj)=unpack(p); o=[]
    P=[PR[k] for k in PR]; q=[ob[k] for k in PR]; w=[.35 if k.startswith('TW') else 1 for k in PR]; P.append((-90.93,-45.71,7.62)); q.append(a(2,1262,599)); w.append(1.5)
    for i,t in enumerate(T):
        if t is None: continue
        y=y0-d*i
        P+=[(xf,y+.525,zt),(xf,y-.525,zt)]; q+=[a(t[0],t[1],t[2]),a(t[0],t[3],t[4])]; w+=[.7,.7]
    for (i,u,m,u2,m2),yj in zip(J,jy):
        P+=[(xb,yj,zb),(xb+.33,yj,zj)]; q+=[a(i,u,m),a(i,u2,m2)]; w+=[.7,.7]
    for (i,u,m,u2,m2) in E_:
        P+=[(xb,yw,zb),(xb+.33,yw,zj)]; q+=[a(i,u,m),a(i,u2,m2)]; w+=[.7,.7]
    e=(project(c,np.array(P,float),W,H)-np.array(q,float))
    if full: return e
    o=[rob((e*np.array(w)[:,None]/1.5).ravel())]
    o.append([(c[6]-28.18)/.08,(c[7]+.007)/.003,(xf+90.91)/.15,(zb-11)/.05,(zj-8.86)/.05,(xb+90.75)/.2,(yw-39.3)/.1,(d-9.6)/.01])
    return np.concatenate([np.ravel(z) for z in o])
p0=np.concatenate([c0,[41,9.8,-90.91,7.5],np.linspace(38,-20,len(J)),[43,-90.75,11,8.85]])
best=None
for s in ((0,0,0),(-3,-5,1.5),(3,5,1.5),(0,-8,1.5)):
    q=p0.copy(); q[:3]+=s
    for _ in range(3): q,r,Jm=lm(fun,q,150)
    f=(fun(q)**2).sum()
    if best is None or f<best[0]: best=(f,q,Jm)
f,p,Jm=best; sd=np.sqrt(np.diag(np.linalg.pinv(Jm.T@Jm)))
c,y0,d,xf,zt,jy,(yw,xb,zb,zj)=unpack(p)
print('cost %.1f'%f,'位置',np.round(c[:3],2),'±',np.round(sd[:3],2),'角',np.round(np.degrees(c[3:6]),2),'焦点',round(c[6],2),'k1',round(c[7],4))
print('柱 y0 %.2f±%.2f 間隔 %.3f±%.3f xf %.2f 上 %.2f±%.2f'%(y0,sd[8],d,sd[9],xf,zt,sd[11]),'西の端 %.2f±%.2f'%(yw,sd[-4]),'帯 x %.2f z %.2f 目地 %.2f'%(xb,zb,zj))
print('目地',np.round(jy,2)); print('差',np.round(-np.diff(jy),2))
e=fun(p,True); print('残り rms %.2f'%math.sqrt((e**2).sum(1).mean())); print(dict(zip(list(PR)+['S6'],np.round(e[:6],1).tolist()))); print(np.round(e[6:],1).tolist())
json.dump({'cams':{'K02':c.tolist()}},open('out/k02.json','w'))
