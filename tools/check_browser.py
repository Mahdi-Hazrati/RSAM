"""Verify independent JS key generation and byte-level equivalence with the paper.
Node and Python/NumPy are required. Synthetic private keys live in a temporary directory.
"""
import json,sys,subprocess,tempfile
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'lab'))
from rsam import choose,encrypt,pack,unpack,center,decrypt
from screen import screened_plan,cert
from bench import exact_walsh

def check(test, why):
    if not test:raise AssertionError(why)
def run(t):
    subprocess.run(['node',str(root/'tests/fixture.cjs'),str(t)],check=True)
    total=0
    data=json.loads((t/'fixtures.json').read_text())
    for item in data:
        info=item['p']
        tag=item['tag']
        screened=info['study']=='screened'
        plan=(screened_plan if screened else choose)(info['d'],bool(info['s']))
        for name in ['s','f','m','k','b','radius','extra','Q']:
            check(getattr(plan,name)==info[name],name)
        blob=(t/(tag+'.pub')).read_bytes()
        check(len(blob)==plan.pkbytes==info['pkBytes'],tag)
        dim=plan.d*plan.m
        W=np.frombuffer(blob,'<u2',count=dim).astype('int64').reshape(plan.m,plan.d)
        M=np.unpackbits(np.frombuffer(blob[dim*2:],dtype='uint8'),bitorder='little').astype('int64').reshape(plan.ell,plan.d)
        D=np.fromfile(t/(tag+'.sec'),dtype='int8').astype('int64').reshape(plan.d,plan.ell)
        check(np.abs(D).max()<=2 and np.array_equal((M@D)%2,np.eye(plan.ell)),tag+' left inverse')
        E=center((W.astype('d')@D.astype('d')).astype('int64'),plan.q)
        check(np.abs(E).max()<=2,tag+' WD')
        if plan.s:check((W[:plan.s]&1).any(axis=0).all(),tag+' control coverage')
        bound=cert(plan,D,E) if screened else 2*plan.score_bound
        check(bound==item['limit']<plan.q//4,tag+' certificate')
        for c in item['cases']:
            msg=np.unpackbits(np.array(c['msg'],dtype='uint8'),bitorder='little').astype('int64')
            coins=np.array(c['coins'],dtype='int64')
            if c['mode']=='walsh':
                flags=exact_walsh(plan,W,coins@W,coins[:plan.s])
                used=coins.copy()
                used[:plan.s]-=plan.b//2*((flags>>np.arange(plan.s))&1)
                raw=used@W
                score=np.abs(used).sum()+np.abs(center(raw,plan.b)).sum()
                cy=((raw+plan.b//2)//plan.b+plan.Q//2*(msg@M))%plan.Q
            else:
                cy,score,bits=encrypt(plan,(W,M),msg,coins)
                flags=int(bits@(1<<np.arange(plan.s)))
            check(int(flags)==c['flags'] and int(score)==c['score'],tag+' steering')
            check(pack(cy,plan.k).hex()==c['wire'],tag+' ciphertext')
            check(np.array_equal(decrypt(plan,D,unpack(bytes.fromhex(c['wire']),plan)),msg),tag+' decode')
            total+=1
    check(total==72 and len(data)==12,'Unexpected test count')
    print(f'PASS | {len(data)} key pairs | 18 profiles | {total} exact ciphertext and decryption checks')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:run(Path(d))
