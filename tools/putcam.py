import json,math,sys
sys.path.insert(0,'tools')
from bundle import basis
D=json.load(open('tools/cams/bundle.json')); m=json.load(open(sys.argv[1]))
for n in sys.argv[2].split(','):
    c=m['cams'][n]; f=basis(*c[3:6])[2]
    v=D['solved']['cams'][n]; old=dict(v)
    v.update(loc=[round(q,3) for q in c[:3]],target=[round(a+100*b,3) for a,b in zip(c[:3],f)],lens=round(c[6],3),roll=round(math.degrees(c[5]),3),k1=round(c[7],5),yaw=round(math.degrees(c[3]),3),pitch=round(math.degrees(c[4]),3))
    print(n,{k:(old[k],v[k]) for k in('loc','lens','roll')})
open('tools/cams/bundle.json','w').write(json.dumps(D,ensure_ascii=False,indent=1))
