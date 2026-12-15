"""Reproducible, synthetic samples. No production key import or wire format."""
import hashlib,json
import numpy as np
from rsam import Coins,choose,keygen,encrypt,decrypt,draw,pack,unpack
from screen import screened_plan,screened_key

def packed_key(p,pk):
    if p.w!=16:raise ValueError('16-bit tests only')
    W,M=pk
    return W.astype('<u2').tobytes()+np.packbits(M,axis=None,bitorder='little').tobytes()

def vectors():
    cases=[]
    for d in (128,256,512):
        for screen in (False,True):
            for steer in (False,True):
                seed=310078+10*d+2*screen+steer
                rng=Coins(seed)
                p=(screened_plan if screen else choose)(d,steer)
                pk,D,E=(screened_key(p,rng)[:3] if screen else keygen(p,rng))
                k=packed_key(p,pk)
                assert len(k)==p.pkbytes
                W=np.frombuffer(k,dtype='<u2',count=p.d*p.m).astype(np.int64).reshape(p.m,p.d)
                M=np.unpackbits(np.frombuffer(k[2*W.size:],dtype=np.uint8),bitorder='little')[:p.ell*p.d].reshape(p.ell,p.d).astype(np.int64)
                assert np.array_equal(pk[0],W) and np.array_equal(pk[1],M)
                mu=rng.sample(2,(p.ell,))
                coins=draw(p,rng,1)[0]
                c,score,u=encrypt(p,(W,M),mu,coins)
                wire=pack(c,p.k)
                assert len(wire)==p.nbytes
                assert np.array_equal(decrypt(p,D,unpack(wire,p)),mu)
                cases.append(dict(d=d,screened=screen,steered=steer,seed=seed,
                     message_lsb_hex=pack(mu,1).hex(),control_bits=u.tolist(),score=score,
                     pk_bytes=len(k),pk_sha256=hashlib.sha256(k).hexdigest(),
                     ct_bytes=len(wire),ciphertext_hex=wire.hex()))
    return dict(note='Public deterministic research samples with PCG64. Never use these keys.',samples=cases)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    print(json.dumps(vectors(),indent=2))
