"""Finite checks for the paper. These tests are not a security proof."""
from collections import Counter
import sys,json,itertools
from pathlib import Path
from fractions import Fraction
from rsam import *
from bench import exact_walsh,quant

def worked():
    p=Plan(2,1,2,1,1,w=5,eta=1)
    p.check()
    W=np.array([[5,27],[10,23]]);M=np.array([[1,0]]);D=np.ones((2,1),dtype=np.int64)
    assert np.array_equal(center(W@D,32),[[0],[1]])
    ex=[]
    for a,x,bit in itertools.product(range(2),[-1,0,1],[0,1]):
        msg=np.array([bit])
        c,cost,flags=encrypt(p,(W,M),msg,np.array([a,x]))
        wire=pack(c,p.k)
        assert np.array_equal(unpack(wire,p),c)
        assert np.array_equal(decrypt(p,D,c),msg)
        assert np.array_equal(decrypt(p,D,(c+p.Q//2*M[0])%p.Q),msg^1)
        ex.append([a,x,bit,int(flags[0]),cost,c.tolist(),wire.hex()])
    assert ex[-1]==[1,1,1,1,3,[5,7],'3d']
    for z in [b'',b'\x00\x00',b'\x81',b'\xff']:
        try:unpack(z,p)
        except ValueError:continue
        raise AssertionError('malformed wire was accepted')
    return ex

def orbit():
    # Keep the low matrix fixed, vary every high matrix. The comparison uses integers only.
    G=np.array([[1,3],[2,3]])
    reps=[]
    for a,x in itertools.product(range(2),[-1,0,1]):
        base=np.array([a,x])
        u=steer(base@G%4,np.array([a]),G[:1],4)
        reps.append([a-2*int(u[0]),x])
    reps=np.array(reps)
    assert len(set(map(tuple,reps%8)))==6
    total=0
    for high in itertools.product(range(8),repeat=4):
        W=G+4*np.array(high).reshape(2,2)
        out=(reps@W+2)//4%8
        freq=Counter(map(tuple,out))
        diff=sum((freq[(i,j)]-freq[((i+4)%8,j)])**2 for i,j in itertools.product(range(8),repeat=2))
        total+=diff
    score=Fraction(total,4*6**2*8**4)
    assert score==Fraction(1,12)
    return dict(high_matrices=8**4,coins=6,squared_gap=str(score))

def check_masks():
    # All parity masks with nonzero columns and all formal scores for d=3,s=2,b=4.
    total=tight=miss=0
    for cols in itertools.product([1,2,3],repeat=3):
        U=(np.array(cols)[None,:]>>np.arange(2)[:,None])&1
        p=Plan(3,1,2,2,0,w=6,eta=1)
        for aa in itertools.product(range(2),repeat=2):
            a=np.array(aa)
            for vv in itertools.product(range(4),repeat=3):
                v=np.array(vv)
                def score(u):
                    return int(np.abs(a-2*u).sum()+np.abs(center(v-2*(u@U),4)).sum())
                greedy=score(steer(v,a,U,4))
                exact=exact_walsh(p,U,v,a)
                allcost=[score((z>>np.arange(2))&1) for z in range(4)]
                assert int(np.argmin(allcost))==exact and min(allcost)<=greedy<=5
                tight+=int(min(allcost)==5);miss+=int(min(allcost)<greedy);total+=1
    assert tight>0 and miss>0
    return dict(formal_instances=total,optimal_equals_bound=tight,greedy_above_optimum=miss)

def verify_distribution():
    # Enumerate the reduction in a tiny joint law, including the actual secret D.
    # q=4, d=2, ell=n=1 and one control row. This is a key-law check only.
    # Use exact weights for the three possible CBD(1) error values.
    q=4
    def weight(x):return {0:2,1:1,3:1}.get(x,0)
    def dot(u,v):return sum(i*j for i,j in zip(u,v))%q
    directs=Counter();mapped=Counter()
    for r,s in itertools.product([0,1,3],repeat=2):
        if not (r%2 or s%2):continue
        D=(r,s)
        for M in itertools.product(range(2),repeat=2):
            if dot(M,D)%2!=1:continue
            for W in itertools.product([1,3],repeat=2):
                v=weight(r)*weight(s)*weight(dot(W,D))
                if v:directs[(D,M,W)]+=v
        # The column operation cancelling S has already been applied.
        for a,b in itertools.product(range(4),repeat=2):
            det=(a*s-b*r)%4
            if det%2==0:continue
            inv=pow(det,-1,q)
            M=((-b*inv)%2,(a*inv)%2)
            for c,e in itertools.product(range(4),[0,1,3]):
                W=(((c*s-e*b)*inv)%q,((-c*r+e*a)*inv)%q)
                if W[0]%2 and W[1]%2:mapped[(D,M,W)]+=weight(r)*weight(s)*weight(e)
    A=sum(directs.values());B=sum(mapped.values())
    assert set(directs)==set(mapped) and all(directs[z]*B==mapped[z]*A for z in directs)
    return dict(support_size=len(directs),total_variation=0)

def small_opt():
    # Exhaustive radius choices from a tiny noise budget. Compare to the balanced-box optimizer.
    count=0
    for free in range(1,11):
        for f in range(1,min(4,free)+1):
            for bound in range(1,5):
                scores=[math.prod(2*r+1 for r in rr) for rr in itertools.product(range(1,bound+1),repeat=f) if sum(rr)<=free]
                r,j=divmod(min(free,bound*f),f)
                assert max(scores)==(2*r+1)**(f-j)*(2*r+3)**j
                count+=1
    return count

def check_results(data):
    runs=cross=0;normok=0;maxnorm=0
    for key,trial in data['data'].items():
        p=Plan(**trial['plan'])
        assert choose(p.d,p.s!=0)==p
        assert p.volume>=1<<(p.k*p.d+256) and 4*p.eta*p.score_bound<p.q
        assert len(trial['keys'])==data['keys']
        times=[];cost=[]
        for row in trial['keys']:
            runs+=len(row['ns']);cross+=4
            assert len(row['ns'])==len(row['scores'])==data['count']
            times+=row['ns'];cost+=row['scores']
            v=row['plain_one_more_drop_fixed_coins_norm_bound']
            if v is not None:
                normok+=int(v<p.q//4);maxnorm=max(maxnorm,v)
        z=np.array(times)/1000;s=trial['summary']
        assert np.all(z>0) and s['enc_us']==quant(z[:,0]) and s['dec_us']==quant(z[:,1])
        assert s['total_us']==quant(z.sum(axis=1)) and s['count']==len(cost)
        assert max(cost)==s['max_score']<=p.score_bound and np.mean(cost)==s['avg_score']
    return dict(roundtrips=runs,wire_crosschecks=cross,individual_norm_pass=normok,max_individual_norm=maxnorm)

def main():
    if not __debug__:raise RuntimeError('Assertions required')
    source=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent.parent/'results/bench.json'
    result=dict(example=worked(),orbit=orbit(),masks=check_masks(),distribution=verify_distribution(),
                radius_cases=small_opt(),timings=check_results(json.loads(source.read_text())))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
