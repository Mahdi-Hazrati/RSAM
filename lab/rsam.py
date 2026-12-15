"""RSAM 0.2 | experimental encryption equations. NOT for real secrets.
Unsigned little-endian bit packing at k bits per coordinate. Variable time.
The seeded mode makes test data only. The unseeded demonstration uses OS bytes.
"""
from __future__ import annotations
from dataclasses import dataclass
import itertools, math, secrets
import numpy as np

def center(x,b):
    return (x+b//2)%b-b//2

@dataclass(frozen=True)
class Plan:
    d:int
    ell:int
    t:int
    s:int
    f:int
    radius:int=1
    extra:int=0
    w:int=16
    eta:int=2
    @property
    def k(self): return self.w-self.t
    @property
    def b(self): return 1<<self.t
    @property
    def q(self): return 1<<self.w
    @property
    def Q(self): return 1<<self.k
    @property
    def m(self): return self.f+self.s
    @property
    def volume(self):
        return ((2*self.radius+1)**(self.f-self.extra)*(2*self.radius+3)**self.extra) << ((self.t-1)*self.s)
    @property
    def budget(self):return self.f*self.radius+self.extra
    @property
    def radii(self):
        v=np.full(self.f,self.radius,dtype=np.int64)
        v[:self.extra]+=1
        return v
    @property
    def score_bound(self):
        return self.budget+((self.s+self.d)*self.b//4 if self.s else self.d*self.b//2)
    @property
    def certified(self): return 4*self.eta*self.score_bound<self.q
    @property
    def nbytes(self): return (self.k*self.d+7)//8
    @property
    def pkbytes(self): return (self.w*self.d*self.m+self.ell*self.d+7)//8
    @property
    def mask_gap_bits(self): return (math.log2(self.volume)-self.k*self.d)/2
    def check(self):
        if not (0<self.ell<self.d and 2<=self.t<=self.k and 4<=self.w<=20 and self.f>=0 and self.s>=0 and self.m>0 and self.eta>0 and self.certified):
            raise ValueError('invalid plan or no worst-case correctness certificate')
        if self.radius<1 or self.extra<0 or (self.extra and self.extra>=self.f) or self.radius+bool(self.extra)>=self.Q//2:
            raise ValueError('invalid free-coordinate box')

def min_controls(d):
    s=1
    while 8*((1<<s)-1)**d < 7*(1<<(s*d)): s+=1
    return s

def fixed(d,ell,w,t,eta,lam,s):
    cap=((1<<w)-1)//(4*eta)
    b=1<<t
    k=w-t
    maxradius=(1<<(k-1))-1
    free=cap-(b*(s+d)//4 if s else b*d//2)
    if free<0:return None
    target=1<<(k*d+2*lam)
    def candidate(f):
        r,j=divmod(min(free,maxradius*f),f) if f else (1,0)
        return Plan(d,ell,t,s,f,r,j,w,eta)
    if candidate(free).volume<target:return None
    lo,hi=0,free
    while lo<hi:
        mid=(lo+hi)//2
        if candidate(mid).volume>=target:hi=mid
        else:lo=mid+1
    p=candidate(lo);p.check()
    return p

def choose(d,steer=True,lam=128,ell=None,w=16,eta=2):
    """Minimize coordinate width, then total rows, then control count.
    The integer checks concern entropy, coverage probability and noise only.
    """
    if ell is None:ell=d//4
    s=min_controls(d) if steer else 0
    for t in range(w//2,1,-1):
        p=fixed(d,ell,w,t,eta,lam,s)
        if p is not None:return p
    raise ValueError('no eligible plan')

class Coins:
    def __init__(self,seed=None):
        self.gen=np.random.Generator(np.random.PCG64(seed)) if seed is not None else None
    def sample(self,n,shape):
        if self.gen is not None: return self.gen.integers(0,n,size=shape,dtype=np.int64)
        if n>2**32: raise ValueError('OS sampler limited to 32-bit ranges')
        count=math.prod(shape)
        if not count:return np.empty(shape,dtype=np.int64)
        cutoff=(2**32//n)*n
        parts=[]
        while count:
            z=np.frombuffer(secrets.token_bytes(4*count),dtype='<u4').astype(np.int64)
            z=z[z<cutoff]%n
            parts.append(z);count-=z.size
        return np.concatenate(parts).reshape(shape)
    def cbd(self,eta,shape):
        # A sum of eta independent bit differences. Its parity is uniform.
        z=np.zeros(shape,dtype=np.int64)
        for _ in range(eta): z+=self.sample(2,shape)-self.sample(2,shape)
        return z

def pivot_rows(A):
    V=(A.T%2).copy()
    J=[]
    for i in range(V.shape[0]):
        ids=np.flatnonzero(V[i])
        if not len(ids):return None
        j=int(ids[0]);J.append(j)
        rows=V[:,j].astype(bool);rows[i]=False
        V[rows]^=V[i]
    return np.array(J,dtype=int)

def inverse(A,q):
    n=len(A)
    V=np.concatenate([A%q,np.eye(n,dtype=np.int64)],axis=1)
    for i in range(n):
        k=i+int(np.flatnonzero(V[i:,i]&1)[0])
        V[[i,k]]=V[[k,i]]
        V[i]=(V[i]*pow(int(V[i,i]),-1,q))%q
        r=V[:,i].copy(); r[i]=0
        V=(V-r[:,None]*V[i])%q
    return V[:,n:]

def keygen(p,rng):
    p.check()
    d,l,q=p.d,p.ell,p.q
    while True:
        D=rng.cbd(p.eta,(d,l));J=pivot_rows(D)
        if J is not None:break
    I=np.setdiff1d(np.arange(d),J)
    V=inverse(D[J],q)
    def complete(rhs,modulus):
        N=len(rhs)
        W=np.empty((N,d),dtype=np.int64)
        W[:,I]=rng.sample(modulus,(N,d-l))
        W[:,J]=(((rhs-W[:,I]@D[I])%modulus)@(V%modulus))%modulus
        return W
    M=complete(np.eye(l,dtype=np.int64),2)
    while True:
        E0=rng.cbd(p.eta,(p.s,l)); W0=complete(E0,q)
        if not p.s or (W0%2).any(axis=0).all():break
    E1=rng.cbd(p.eta,(p.f,l));W1=complete(E1,q)
    return (np.vstack([W0,W1]),M),D,np.vstack([E0,E1])

def draw(p,rng,count):
    x=rng.sample(p.b//2,(count,p.s))
    hi=rng.sample(2*p.radius+3,(count,p.extra))-p.radius-1
    lo=rng.sample(2*p.radius+1,(count,p.f-p.extra))-p.radius
    return np.concatenate([x,hi,lo],axis=1)

def steer(low,a,U,b):
    """Fix flags in row order. Charge a residual at the last row affecting it."""
    s=len(a)
    if not s:return np.zeros(0,dtype=np.int64)
    par=U&1
    if not par.any(axis=0).all():raise ValueError('uncovered coordinate')
    last=s-1-np.argmax(par[::-1],axis=0)
    cost0=np.abs(center(low,b))
    flags=np.zeros(s,dtype=np.int64)
    for j in range(s):
        idx=(last==j)
        no=a[j]+cost0[idx].sum()
        yes=b//2*(1+int(idx.sum()))-no
        if yes<no:
            flags[j]=1
            cost0=np.where(par[j],b//2-cost0,cost0)
    return flags

def encrypt(p,pk,msg,coins):
    W,M=pk
    if msg.shape!=(p.ell,) or not np.isin(msg,[0,1]).all():raise ValueError('invalid message')
    if coins.shape!=(p.m,) or not ((coins[:p.s]>=0)&(coins[:p.s]<p.b//2)).all() or (np.abs(coins[p.s:])>p.radii).any():
        raise ValueError('invalid coins')
    base=coins@W
    flags=steer(base%p.b,coins[:p.s],W[:p.s],p.b)
    used=coins.copy();used[:p.s]-=p.b//2*flags
    raw=base-p.b//2*(flags@W[:p.s])
    rem=center(raw,p.b)
    score=int(np.abs(used).sum()+np.abs(rem).sum())
    if score>p.score_bound:raise ArithmeticError('score exceeds certificate')
    c=((raw-rem)//p.b+p.Q//2*(msg@M))%p.Q
    return c,score,flags

def decrypt(p,D,c):
    return ((c@D+p.Q//4)//(p.Q//2))%2

def pack(c,k):
    if not ((c>=0)&(c<(1<<k))).all():raise ValueError('coordinate out of range')
    return np.packbits(((c[:,None]>>np.arange(k))&1).astype('uint8'),bitorder='little',axis=None).tobytes()

def unpack(blob,p):
    if len(blob)!=p.nbytes:raise ValueError('incorrect length')
    bits=np.unpackbits(np.frombuffer(blob,dtype='uint8'),bitorder='little')
    if bits[p.d*p.k:].any():raise ValueError('noncanonical padding')
    return bits[:p.d*p.k].reshape(p.d,p.k)@(1<<np.arange(p.k))

def demo():
    # Local, randomly generated test messages only. The small point is intentionally insecure.
    rng=Coins();p=choose(128)
    pk,D,_=keygen(p,rng)
    msg=rng.sample(2,(p.ell,))
    c,cost,_=encrypt(p,pk,msg,draw(p,rng,1)[0])
    wire=pack(c,p.k)
    recovered=decrypt(p,D,unpack(wire,p))
    if not np.array_equal(msg,recovered):raise RuntimeError('mismatch')
    print('Research only | synthetic inputs')
    print('Input  ',np.packbits(msg,bitorder='little').tobytes().hex())
    print('Output ',np.packbits(recovered,bitorder='little').tobytes().hex())
    print('Wire bytes',len(wire),'| score',cost,'| limit',p.score_bound)
if __name__=='__main__':demo()
