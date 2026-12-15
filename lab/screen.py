"""RSAM 0.2 | exact comparison of two key screens, CBD(2), q=65536.
A floating-point search proposes the row count only. Integer checks prove the
minimum for the stated fixed t and s, two budgets, and the twelve fixed tilts.
"""
from functools import lru_cache
import math
import numpy as np
from rsam import Plan, keygen, choose

GRID=tuple(range(1,13))
@lru_cache(maxsize=None)
def mgf_terms(b,a,j,clipped):
    # z=1+a/b. E[z^(j |X|)] or E[z^(j (|X|-1)_+)], X~CBD(2)
    g=(b+a)**j;h=b**j
    if clipped:return 7*h+g,8*h
    return 3*h*h+4*g*h+g*g,8*h*h

def screen_bound(p,a):
    """Integer numerator and denominator of the upper bound on rejection."""
    if p.eta!=2 or p.w!=16 or a not in GRID:raise ValueError('unsupported screen')
    margin=p.q//4-((p.d+p.s)*p.b//4 if p.s else 0)
    if margin<=0:raise ValueError('no margin')
    u,v=2*p.ell*p.b**margin,(p.b+a)**margin
    for count,power,clip in [(p.d+p.s,p.b//2,bool(p.s)),(p.extra,p.radius+1,False),
                             (p.f-p.extra,p.radius,False)]:
        g,h=mgf_terms(p.b,a,power,clip)
        u*=g**count;v*=h**count
    return u,v

@lru_cache(maxsize=None)
def tilts(p):
    good=[]
    for a in GRID:
        u,v=screen_bound(p,a)
        if u<<130 < v:good.append(a)
    return tuple(good)

class Screened(Plan):
    def check(self):
        if not (self.d in (128,256,512) and self.ell==self.d//4 and self.w==16 and self.eta==2 and
                2<=self.t<=self.k and self.s>=0 and self.f>0 and
                0<=self.extra<self.f and 1<=self.radius and self.radius+bool(self.extra)<self.Q//2):
            raise ValueError('bad screened plan')
        if self.s and 8*((1<<self.s)-1)**self.d < 7*(1<<(self.s*self.d)):
            raise ValueError('coverage below threshold')
        if self.volume<1<<(self.k*self.d+256) or not tilts(self):
            raise ValueError('ineligible screened parameters')

def least_box(d,t,s,f):
    """For f rows, return the smallest balanced box satisfying the coin count."""
    goal=1<<((16-t)*d+256-(t-1)*s)
    lo=f;hi=f*((1<<(15-t))-1)
    def enough(total):
        r,j=divmod(total,f)
        return (2*r+1)**(f-j)*(2*r+3)**j>=goal
    if f<1 or not enough(hi):return None
    while lo<hi:
        mid=(lo+hi)//2
        if enough(mid):hi=mid
        else:lo=mid+1
    r,j=divmod(lo,f)
    return Screened(d,d//4,t,s,f,r,j)

def logbound(p,a):
    logz=math.log2(1+a/p.b)
    def moment(j,clipped=False):
        y=j*logz
        if clipped:return y+math.log2(7*2**(-y)+1)-3
        return 2*y+math.log2(3*2**(-2*y)+4*2**(-y)+1)-3
    return (math.log2(2*p.ell)-(p.q//4-((p.d+p.s)*p.b//4 if p.s else 0))*logz
            +(p.d+p.s)*moment(p.b//2,bool(p.s))
            +p.extra*moment(p.radius+1)+(p.f-p.extra)*moment(p.radius))

@lru_cache(maxsize=None)
def screened_plan(d,steer):
    base=choose(d);s=base.s if steer else 0;t=base.t
    lo=1;hi=math.ceil((base.k*d+256-(t-1)*s)/math.log2(3))
    while lo<hi:
        mid=(lo+hi)//2
        p=least_box(d,t,s,mid)
        if p and min(logbound(p,a) for a in GRID)<-130:hi=mid
        else:lo=mid+1
    p=least_box(d,t,s,lo)
    if p is None:raise ValueError('no such box')
    p.check()
    prev=least_box(d,t,s,lo-1)
    # Exact minimality certificate for the selected parameters, no floats.
    if prev is not None and (prev.radius==1 and prev.extra==0 or tilts(prev)):
        raise ArithmeticError('failed adjacent-row certificate')
    return p

def cert(p,D,E):
    data=p.radii@np.abs(E[p.s:])
    if p.s:
        tail=np.maximum(np.abs(D)-1,0).sum(axis=0)+np.maximum(np.abs(E[:p.s])-1,0).sum(axis=0)
        return int(np.max(data+p.b//2*tail)+(p.s+p.d)*p.b//4)
    return int(np.max(data+p.b//2*np.abs(D).sum(axis=0)))

def screened_key(p,rng):
    tries=0
    while True:
        tries+=1
        pk,D,E=keygen(p,rng)
        value=cert(p,D,E)
        if 4*value<p.q:return pk,D,E,tries,value

if __name__=='__main__':
    for d in (128,256,512):
        for st in (False,True):
            p=screened_plan(d,st)
            print(p,'m',p.m,'pk',p.pkbytes,'tilts',tilts(p),'bounds',[logbound(p,a) for a in tilts(p)])
