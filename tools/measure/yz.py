# X に平行な線の (Y, z) を、複数の写真の線の交わりで出す
import sys; sys.path[:0]=['tools']
import numpy as np
from px3d import Cam
C={}
def cam(k):
    if k not in C: C[k]=Cam(k)
    return C[k]
def line(k,p):
    c=cam(k); r=np.array(c.ray(*p),float); l=np.array(c.loc,float)
    return l[1],l[2],r[1],r[2],l,r
def solve(obs):
    A=[];b=[]
    for k,p in obs:
        y,z,ry,rz,_,_=line(k,p); n=np.array([rz,-ry]); n/=np.hypot(*n)
        A.append(n); b.append(n@np.array([y,z]))
    s,*_=np.linalg.lstsq(np.array(A),np.array(b),rcond=None); return s,np.array(A)@s-np.array(b)
def at(k,p,Y=None,z=None):
    y0,z0,ry,rz,l,r=line(k,p)
    t=(Y-y0)/ry if Y is not None else (z-z0)/rz
    return l+t*r
