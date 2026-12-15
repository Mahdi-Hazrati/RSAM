"""Regenerate the measured ciphertexts in NumPy and audit both native logs.
This test uses no native benchmark functions and no stored private material.
It shares the key and coin samplers with the experiment. No time comparison.
"""
from pathlib import Path
import math,sys,hashlib,json
import numpy as np
from rsam import Coins,choose,keygen,draw,pack,center
from screen import screened_key,screened_plan,screen_bound,cert,least_box,tilts
from dataclasses import asdict

def dot(x,y):
    # All products and partial sums are exact integers even as binary64 here.
    assert x.shape[-1]*int(np.abs(x).max())*int(np.abs(y).max())<2**53
    return (x.astype('d')@y.astype('d')).astype(np.int64)

def quant(z):return [round(float(x),3) for x in np.quantile(z,[.5,.95],method='inverted_cdf')]

def variants(p,W,raw,coins):
    c=p.b//4
    if not p.s:
        yield 'plain',coins
        return
    U=W[:p.s]&1
    assert U.any(axis=0).all()
    parity=(1<<np.arange(p.s))@U
    last=p.s-1-np.argmax(U[::-1],axis=0)
    cost0=np.abs(center(raw,p.b))
    table=cost0.copy()
    greedy=coins.copy()
    for j in range(p.s):
        idx=(last==j)
        no=coins[:,j]+table[:,idx].sum(axis=1)
        yes=2*c*(1+int(idx.sum()))-no
        flag=yes<no
        greedy[flag,j]-=2*c
        jj=np.ix_(flag,U[j].astype(bool))
        table[jj]=2*c-table[jj]
    yield 'greedy',greedy
    hist=np.zeros((len(coins),1<<p.s),dtype='int64')
    for i,mask in enumerate(parity):
        hist[:,mask]+=cost0[:,i]-c
    hist[:,1<<np.arange(p.s)]+=coins[:,:p.s]-c
    for bit in range(p.s):
        view=hist.reshape(len(coins),-1,2,1<<bit)
        left,right=view[:,:,0].copy(),view[:,:,1].copy()
        view[:,:,0]=left+right
        view[:,:,1]=left-right
    exact=coins.copy()
    u=np.argmin(hist,axis=1)
    exact[:,:p.s]-=2*c*((u[:,None]>>np.arange(p.s))&1)
    yield 'walsh',exact

def audit(file,screen):
    data=json.loads(file.read_text())
    assert data['keys']==5 and data['count']==200 and data['warm']==30
    checks=hashes=pairs=key_count=0
    for d in (128,256,512):
        rng=Coins(data['seed_base']+d)
        for rep in range(5):
            for st in (False,True):
                if screen:
                    p=screened_plan(d,st)
                    prev=least_box(d,p.t,p.s,p.f-1)
                    assert prev is not None and not tilts(prev)
                    assert prev.radius>1 or prev.extra>0
                    pk,D,E,_,_=screened_key(p,rng)
                else:
                    p=choose(d,st)
                    assert p.certified
                    pk,D,E=keygen(p,rng)
                key_count+=1
                W,M=pk
                assert ((dot(W,D)-E)%p.q==0).all() and np.array_equal(M@D%2,np.eye(p.ell))
                assert p.volume>=1<<(p.k*d+256)
                samples=draw(p,rng,230)[30:]
                messages=rng.sample(2,(230,p.ell))[30:]
                base=dot(samples,W)
                previous=None
                for mode,r in variants(p,W,base,samples):
                    run=data['data'][f'{d}-{mode}']
                    assert asdict(p)==run['plan']
                    row=run['keys'][rep]
                    assert row['rep']==rep
                    if screen:
                        u,v=screen_bound(p,run['tilt'])
                        assert u<<130 < v and abs(math.log2(u)-math.log2(v)-run['log2_rejection_bound'])<1e-8
                        assert cert(p,D,E)==row['certificate']<p.q//4
                    raw=base+dot(r[:,:p.s]-samples[:,:p.s],W[:p.s]) if p.s else base
                    e=center(raw,p.b)
                    cost=np.abs(r).sum(axis=1)+np.abs(e).sum(axis=1)
                    assert cost.tolist()==row['scores'] and cost.max()<=p.score_bound
                    if st:
                        assert (cost-np.abs(r[:,p.s:]).sum(axis=1)<=(p.s+d)*p.b//4).all()
                        if previous is not None:
                            assert (previous>=cost).all()
                            pairs+=len(cost)
                        previous=cost
                    c=((raw-e)//p.b+(p.Q//2)*(messages@M))%p.Q
                    numerator=dot(r,E)-dot(e,D)
                    assert (numerator%p.b==0).all()
                    assert int(np.abs(numerator).max())*4<p.q
                    assert ((dot(c,D)-messages*(p.Q//2)-numerator//p.b)%p.Q==0).all()
                    decoded=((dot(c,D)+p.Q//4)//(p.Q//2))%2
                    assert np.array_equal(messages,decoded)
                    blob=b''.join(pack(z,p.k) for z in c)
                    assert hashlib.sha256(blob).hexdigest()==row['wire_digest']
                    hashes+=1;checks+=len(c)
    for run in data['data'].values():
        rows=run['keys']
        z=np.vstack([k['ns'] for k in rows])/1000
        score=np.hstack([k['scores'] for k in rows])
        summ=run['summary']
        assert len(rows)==5 and z.shape==(1000,2) and (z>0).all()
        assert summ==dict(enc_us=quant(z[:,0]),dec_us=quant(z[:,1]),total_us=quant(z.sum(axis=1)),
                        avg_score=float(score.mean()),max_score=int(score.max()),count=len(z))
    return dict(ciphertexts=checks,wire_sha256_batches=hashes,generated_key_pairs=key_count,
                greedy_walsh_pairs=pairs,numerators_verified=checks,log_summaries=len(data['data']))

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent.parent/'results'
    print(json.dumps({stem:audit(root/(stem+'.json'),stem=='screen') for stem in ('bench','screen')},indent=2))
