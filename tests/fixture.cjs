// Temporary test vectors for cross-language verification. Never run on private data.
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const r=require('../docs/rsam-core.js')(require('node:crypto').webcrypto);
const tmp=process.argv[2];
assert.throws(()=>r.plan(80,'screened','greedy'));
assert.throws(()=>r.unpack(new Uint8Array([0x81]),3,2));
const rows=[];
for(const d of [128,256,512])for(const study of ['uniform','screened'])for(const steered of [false,true]){
  const p=r.plan(d,study,steered?'greedy':'plain'), key=r.keygen(p);
  const bytes=r.packPublic(p,key.publicKey);
  const tag=[d,study,p.selector].join('-');
  assert.equal(bytes.length,p.pkBytes);
  fs.writeFileSync(path.join(tmp,tag+'.pub'),bytes);
  fs.writeFileSync(path.join(tmp,tag+'.sec'),key.privateKey);
  const cases=[];
  for(let i=0;i<4;i++){
    const msg=r.message(p), coins=r.draw(p);
    if(i===0)msg.fill(0);
    if(i===1)msg.fill(255);
    if(i===2)coins.fill(0);
    if(i===3)for(let j=0;j<p.m;j++)
      coins[j]=j<p.s?p.h-1:((j%2)?1:-1)*(p.radius+(j<p.s+p.extra?1:0));
    let greedy;
    for(const mode of steered?['greedy','walsh']:['plain']){
      const plan=r.plan(d,study,mode);
      const result=r.encrypt(plan,key.publicKey,msg,coins);
      if(mode==='greedy')greedy=result.score;
      if(mode==='walsh')assert.ok(greedy>=result.score);
      assert.ok(r.same(msg,r.decrypt(plan,key.privateKey,result.wire)));
      assert.equal(result.wire.length,plan.ctBytes);
      cases.push({mode,msg:Array.from(msg),coins:Array.from(coins),wire:Buffer.from(result.wire).toString('hex'),
                  flags:result.flags,score:result.score});
    }
  }
  rows.push({tag,p,limit:key.limit,cases});
}
fs.writeFileSync(path.join(tmp,'fixtures.json'),JSON.stringify(rows));
