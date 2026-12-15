"""Generate measurements for the paper. All RNGs here are deterministic and public."""
import ctypes as ct, hashlib, subprocess, sys, json, os, platform, tempfile, time
from pathlib import Path
from dataclasses import asdict
from rsam import *

def exact_walsh(p,W,raw,a):
    # Independent NumPy scorer for exact-mode checks.
    masks=(1<<np.arange(p.s))@(W[:p.s]%2)
    hist=np.zeros(1<<p.s,dtype=np.int64)
    np.add.at(hist,masks,np.abs(center(raw,p.b))-p.b//4)
    hist[1<<np.arange(p.s)]+=a-p.b//4
    for bit in range(p.s):
        pair=hist.reshape(-1,2,1<<bit)
        u,v=pair[:,0].copy(),pair[:,1].copy()
        pair[:,0]=u+v;pair[:,1]=u-v
    return int(np.argmin(hist))

def quant(x):
    v=np.asarray(x);return [round(float(y),3) for y in np.quantile(v,[.5,.95],method='inverted_cdf')]

def execute(fn,p,pk,D,coins,msgs,mode):
    n=len(coins);W,M=pk
    args=[np.ascontiguousarray(v,dtype=t) for v,t in zip([W,M,D%p.Q,coins,msgs],
          [np.uint16,np.uint8,np.uint16,np.int16,np.uint8])]
    wires=np.empty((n,p.nbytes),dtype='uint8')
    flags=np.empty(n,dtype='int32');ns=np.empty((n,2),dtype='int64')
    ptrs=[ct.c_void_p(a.ctypes.data) for a in args+[wires,flags,ns]]
    rc=fn(p.d,p.ell,p.m,p.s,p.t,n,mode,*ptrs)
    if rc!=0: raise RuntimeError('native test failed at '+str(rc))
    return wires,flags,ns

def run(fn,R,count,warm,screened=False):
    from screen import screened_plan,screened_key,cert,tilts,screen_bound
    start=912014 if screened else 20261214;log={}
    for d in [128,256,512]:
        rng=Coins(start+d)
        select=screened_plan if screened else choose
        simple=select(d,False);full=select(d,True)
        for label,p in [('plain',simple),('greedy',full),('walsh',full)]:
            log[f'{d}-{label}']={'plan':asdict(p),'keys':[]}
        for rep in range(R):
            jobs=[]
            for p in (simple,full):
                before=time.perf_counter_ns()
                if screened:pk,D,E,_,_=screened_key(p,rng)
                else:pk,D,E=keygen(p,rng)
                keyns=time.perf_counter_ns()-before
                W,M=pk
                assert ((W@D-E)%p.q==0).all() and np.array_equal(M@D%2,np.eye(p.ell))
                coins=draw(p,rng,count+warm)
                msgs=rng.sample(2,(count+warm,p.ell))
                seq=[('greedy',1),('walsh',2)] if p.s else [('plain',0)]
                for label,mode in seq:jobs.append((p,label,mode,pk,D,E,keyns,coins,msgs))
            scoring={}
            for p,label,mode,pk,D,E,keyns,coins,msgs in [jobs[(j+rep)%3] for j in range(3)]:
                W,M=pk
                wires,flags,ns=execute(fn,p,pk,D,coins,msgs,mode)
                # Cross-check 4 ciphertexts per key and mode in a separate implementation.
                for j in range(warm,warm+4):
                    if mode!=2:
                        cy,_,u=encrypt(p,pk,msgs[j],coins[j])
                        chosen=int(u@(1<<np.arange(p.s)))
                    else:
                        chosen=exact_walsh(p,W,coins[j]@W,coins[j,:p.s])
                        z=coins[j].copy()
                        z[:p.s]-=p.b//2*((chosen>>np.arange(p.s))&1)
                        cy=((z@W+p.b//2)//p.b+p.Q//2*(msgs[j]@M))%p.Q
                    assert chosen==flags[j] and pack(cy,p.k)==wires[j].tobytes()
                    assert np.array_equal(decrypt(p,D,unpack(wires[j].tobytes(),p)),msgs[j])
                # Log cost before and after steering. The BLAS integer results fit exactly below 2^53.
                flags=flags[warm:].astype(np.int64)
                a=coins[warm:].copy()
                a[:,:p.s]-=p.b//2*((flags[:,None]>>np.arange(p.s))&1)
                raw=(a.astype(np.float64)@W.astype(np.float64)).astype(np.int64)
                cost=np.abs(a).sum(axis=1)+np.abs(center(raw,p.b)).sum(axis=1)
                assert cost.max()<=p.score_bound
                scoring[label]=cost
                # A sharper, key-dependent unsteered check using the sampled secret and errors.
                err_bykey=None
                if not p.s and not screened:
                    err_bykey=int(np.max(p.radii@np.abs(E)+p.b*np.abs(D).sum(axis=0)))
                log[f'{d}-{label}']['keys'].append({
                    'rep':rep,'key_ns_python':keyns,
                    'ns':ns[warm:].tolist(),'scores':cost.tolist(),
                    'wire_digest':hashlib.sha256(wires[warm:].tobytes()).hexdigest(),
                    'plain_one_more_drop_fixed_coins_norm_bound':err_bykey})
                if screened:
                    tr=log[f'{d}-{label}']
                    tr['keys'][-1]['certificate']=cert(p,D,E)
                    assert 4*tr['keys'][-1]['certificate']<p.q
                    if 'tilt' not in tr:
                        tr['tilt']=min(tilts(p))
                        u,v=screen_bound(p,tr['tilt'])
                        tr['log2_rejection_bound']=math.log2(u)-math.log2(v)
            assert (scoring['greedy']>=scoring['walsh']).all()
            print('validated',d,'key set',rep+1,file=sys.stderr,flush=True)
    for k,j in log.items():
        ns=np.vstack([r['ns'] for r in j['keys']])/1000
        score=np.hstack([r['scores'] for r in j['keys']])
        j['summary']={'enc_us':quant(ns[:,0]),'dec_us':quant(ns[:,1]),'total_us':quant(ns.sum(axis=1)),
          'avg_score':float(score.mean()),'max_score':int(score.max()),'count':len(ns)}
        print(k,j['summary'],file=sys.stderr)
    return dict(seed_base=start,keys=R,count=count,warm=warm,data=log)

def main(screened=False):
    if not __debug__:raise RuntimeError('Run without -O')
    with tempfile.TemporaryDirectory() as td:
        lib=Path(td)/'rsam.so'
        options=['g++','-std=c++17','-O3','-march=native','-Wall','-Wextra','-shared','-fPIC']
        subprocess.run(options+[str(Path(__file__).with_name('kernel.cpp')),'-o',str(lib)],check=True)
        so=ct.CDLL(str(lib));fn=so.experiment
        fn.argtypes=[ct.c_int]*7+[ct.c_void_p]*8;fn.restype=ct.c_int
        log=run(fn,5,200,30,screened)
        log.update(compiler=subprocess.check_output(['g++','--version']).decode().splitlines()[0],
           os=platform.system(),machine=platform.machine(),python=sys.version.split()[0],numpy=np.__version__,
           flags=options,affinity=sorted(os.sched_getaffinity(0)))
        print(json.dumps(log))
if __name__=='__main__':main()
