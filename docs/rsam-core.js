/* RSAM 0.2 — numerical reference, fixed published profiles only.
   Research inputs only. Variable-time, malleable, no production security.
   The factory is self-contained so a blob worker also works under file://. */
function createRsam(randomSource) {
  'use strict';
  const profiles = {
    // Each tuple is [k, controls, free rows, radius, enlarged radii].
    uniform: {
      128: [[10,0,327,12,171],[9,10,281,13,122]],
      256: [[11,0,938,4,343],[10,11,809,4,683]],
      512: [[12,0,3989,1,106],[11,12,3412,1,587]]
    },
    screened: {
      128: [[9,0,286,14,194],[9,10,230,28,130]],
      256: [[10,0,638,10,105],[10,11,548,15,512]],
      512: [[11,0,1719,4,1517],[11,12,1484,7,234]]
    }
  };
  function ensure(ok, text) { if (!ok) throw new Error(text); }
  function plan(d, study, selector) {
    ensure([128,256,512].includes(d) && ['uniform','screened'].includes(study)
      && ['plain','greedy','walsh'].includes(selector),'Unknown research profile.');
    const [k,s,f,radius,extra]=profiles[study][d][Number(selector!=='plain')];
    const m=s+f, b=1<<(16-k), Q=1<<k, l=d/4, h=b/2;
    const cost=s ? (d+s)*b/4 : d*h;
    const scoreBound=f*radius+extra+cost;
    if(study==='uniform')ensure(8*scoreBound<65536,'Invalid uniform certificate.');
    return Object.freeze({d,study,selector,k,s,f,radius,extra,m,b,Q,h,l,cost,scoreBound,
      messageBytes:l/8, pkBytes:2*m*d+l*d/8, skBytes:d*l, ctBytes:k*d/8});
  }
  // Draw independent unsigned words, rejecting the biased endpoint for a non-power of two.
  const pool=new Uint16Array(16384);
  let pos=pool.length;
  function word() {
    if(pos===pool.length) {
      ensure(randomSource && typeof randomSource.getRandomValues==='function','Browser randomness unavailable.');
      randomSource.getRandomValues(pool); pos=0;
    }
    const a=pool[pos]; pool[pos++]=0;
    return a;
  }
  function sample(n) {
    const ceiling=65536-(65536%n);
    let z; do {z=word();} while(z>=ceiling);
    return z%n;
  }
  function cbd(length) {
    const x=new Int8Array(length);
    for(let i=0;i<length;i++){
      const a=word();
      x[i]=(a&1)+((a>>>1)&1)-((a>>>2)&1)-((a>>>3)&1);
    }
    return x;
  }
  function pivots(D,d,l){
    const t=new Uint8Array(d*l), J=new Int32Array(l), marked=new Uint8Array(d);
    for(let j=0;j<l;j++)for(let i=0;i<d;i++)t[j*d+i]=D[i*l+j]&1;
    for(let j=0;j<l;j++){
      let i=0;
      while(i<d && !t[j*d+i])i++;
      if(i===d)return null;
      J[j]=i; marked[i]=1;
      for(let r=0;r<l;r++)if(r!==j && t[r*d+i]){
        for(let c=0;c<d;c++)t[r*d+c]^=t[j*d+c];
      }
    }
    return [J,Int32Array.from(marked.keys()).filter(i=>!marked[i])];
  }
  function inverse(D,J,l){
    // Gauss–Jordan elimination over Z/(2^16) using odd pivots.
    const n=2*l, tmp=new Uint16Array(l*n);
    for(let i=0;i<l;i++){
      tmp.set(D.subarray(J[i]*l,J[i]*l+l),n*i);
      tmp[i*n+l+i]=1;
    }
    for(let j=0;j<l;j++){
      let r=j;
      while(r<l && !(tmp[r*n+j]&1))r++;
      ensure(r<l,'Invalid pivot.');
      if(r!==j)for(let k=0;k<n;k++){
        const a=tmp[j*n+k];tmp[j*n+k]=tmp[r*n+k];tmp[r*n+k]=a;
      }
      const unit=tmp[j*n+j];
      let inv=1;
      for(let i=0;i<4;i++)inv=Math.imul(inv,2-Math.imul(unit,inv))&65535;
      for(let k=0;k<n;k++)tmp[j*n+k]=Math.imul(tmp[j*n+k],inv);
      for(let i=0;i<l;i++)if(i!==j){
        const scale=tmp[i*n+j];
        for(let k=0;k<n;k++)tmp[i*n+k]-=Math.imul(scale,tmp[j*n+k]);
      }
    }
    const V=new Uint16Array(l*l);
    for(let i=0;i<l;i++)V.set(tmp.subarray(i*n+l,i*n+n),i*l);
    tmp.fill(0); return V;
  }
  function complete(rhs,rows,mask,D,V,I,J,p) {
    const {d,l}=p;
    const W=new Uint16Array(rows*d), delta=new Int32Array(l), acc=new Int32Array(l);
    for(let r=0;r<rows;r++){
      delta.set(rhs.subarray(r*l,r*l+l));acc.fill(0);
      for(let u=0;u<I.length;u++){
        const i=I[u], z=word()&mask;
        W[r*d+i]=z;
        for(let j=0;j<l;j++)delta[j]-=z*D[i*l+j];
      }
      // Only low 16 bits are needed. imul and the signed buffer preserve them.
      for(let j=0;j<l;j++){
        const z=delta[j]&mask;
        for(let k=0;k<l;k++)acc[k]+=Math.imul(z,V[j*l+k]);
      }
      for(let k=0;k<l;k++)W[r*d+J[k]]=acc[k]&mask;
    }
    delta.fill(0);acc.fill(0);return W;
  }
  function certificate(p,D,E){
    const {l,s,d,f,h,cost,extra,radius}=p;
    if(p.study==='uniform')return 2*p.scoreBound;
    let maximum=0;
    for(let j=0;j<l;j++){
      let z=s?cost:0;
      for(let i=0;i<d;i++)z+=h*Math.max(0,Math.abs(D[i*l+j])-(s?1:0));
      for(let i=0;i<s;i++)z+=h*Math.max(0,Math.abs(E[i*l+j])-1);
      for(let i=0;i<f;i++)z+=(radius+(i<extra?1:0))*Math.abs(E[(s+i)*l+j]);
      maximum=Math.max(maximum,z);
    }
    return maximum;
  }
  function initPublic(p,W,M){
    const {s,d,m,l}=p;
    ensure(W.length===m*d && M.length===l*d,'Wrong public key shape.');
    const masks=new Int32Array(d), groups=Array.from({length:s},()=>[]);
    if(s)for(let i=0;i<d;i++){
      for(let j=0;j<s;j++)masks[i]|=(W[j*d+i]&1)<<j;
      ensure(masks[i]!==0,'Control coverage failed.');
      groups[31-Math.clz32(masks[i])].push(i);
    }
    return {W,M,masks,groups};
  }
  function keygen(p) {
    const {d,l,m,s,f}=p;
    let trials=0,coverageTrials=0;
    while(++trials<=128){
      const D=cbd(d*l), pivot=pivots(D,d,l);
      if(!pivot){D.fill(0);continue;}
      const [J,I]=pivot, V=inverse(D,J,l);
      const identity=new Uint8Array(l*l);
      for(let i=0;i<l;i++)identity[i*l+i]=1;
      const M=Uint8Array.from(complete(identity,l,1,D,V,I,J,p));
      const W=new Uint16Array(m*d), E=new Int8Array(m*l);
      if(s){
        let covered=false;
        while(!covered){
          ensure(++coverageTrials<=2048,'Too many coverage attempts.');
          const errors=cbd(s*l), rows=complete(errors,s,65535,D,V,I,J,p);
          E.set(errors);errors.fill(0);W.set(rows);
          covered=true;
          for(let i=0;i<d;i++){
            let odd=0;
            for(let j=0;j<s;j++)odd|=rows[j*d+i]&1;
            if(!odd){covered=false;break;}
          }
        }
      }
      const residual=cbd(f*l);
      E.set(residual,s*l);
      W.set(complete(residual,f,65535,D,V,I,J,p),s*d);
      residual.fill(0);V.fill(0);
      const limit=certificate(p,D,E);
      E.fill(0);
      if(limit<16384)return {publicKey:initPublic(p,W,M),privateKey:D,limit,trials,coverageTrials};
      D.fill(0);
    }
    throw new Error('Key generation exhausted its attempt limit.');
  }
  function draw(p){
    const a=new Int16Array(p.m);
    for(let j=0;j<p.s;j++)a[j]=word()&(p.h-1);
    for(let j=0;j<p.f;j++){
      const R=p.radius+Number(j<p.extra);
      a[p.s+j]=sample(2*R+1)-R;
    }
    return a;
  }
  function message(p){
    const msg=new Uint8Array(p.messageBytes);
    for(let i=0;i<msg.length;i++)msg[i]=word()&255;
    return msg;
  }
  function parity(n){
    n^=n>>>8; n^=n>>>4;
    return (0x6996>>>(n&15))&1;
  }
  function select(p,pk,y,a){
    const {s,d,h,b}=p;
    if(!s)return 0;
    const {groups,masks}=pk;
    const weights=new Int32Array(d);
    for(let i=0;i<d;i++)weights[i]=Math.abs(((y[i]+h)&(b-1))-h)-b/4;
    if(p.selector==='greedy'){
      let flags=0;
      for(let j=0;j<s;j++){
        let delta=a[j]-b/4;
        for(const i of groups[j])delta+=parity(masks[i]&flags)?-weights[i]:weights[i];
        if(delta>0)flags|=1<<j;
      }
      return flags;
    }
    const hist=new Int32Array(1<<s);
    for(let i=0;i<d;i++)hist[masks[i]]+=weights[i];
    for(let j=0;j<s;j++)hist[1<<j]+=a[j]-b/4;
    for(let h=1;h<hist.length;h*=2)for(let start=0;start<hist.length;start+=2*h){
      for(let i=start;i<start+h;i++){
        const t=hist[i],u=hist[i+h];
        hist[i]=t+u;hist[i+h]=t-u;
      }
    }
    let best=0;
    for(let i=1;i<hist.length;i++)if(hist[i]<hist[best])best=i;
    return best;
  }
  // LSB-first byte layout, matching the paper's NumPy implementation.
  function pack(values,k){
    const out=new Uint8Array(Math.ceil(values.length*k/8));
    let buf=0,bits=0,at=0;
    for(let j=0;j<values.length;j++){
      buf|=values[j]<<bits;bits+=k;
      while(bits>=8){out[at++]=buf&255;buf>>>=8;bits-=8;}
    }
    if(bits)out[at]=buf;
    return out;
  }
  function unpack(bytes,k,count){
    ensure(bytes.length===Math.ceil(count*k/8),'Invalid packed length.');
    const out=new Uint16Array(count);
    let buf=0,bits=0,at=0;
    for(let j=0;j<count;j++){
      while(bits<k){buf|=bytes[at++]<<bits;bits+=8;}
      out[j]=buf&((1<<k)-1);buf>>>=k;bits-=k;
    }
    ensure(buf===0,'Noncanonical padding.');
    return out;
  }
  function packPublic(p,pk){
    const bytes=new Uint8Array(p.pkBytes), W=pk.W;
    for(let i=0;i<W.length;i++){bytes[2*i]=W[i]&255;bytes[2*i+1]=W[i]>>>8;}
    bytes.set(pack(pk.M,1),2*W.length);return bytes;
  }
  function encrypt(p,pk,msg,a){
    const {s,m,d,b,h,Q,l,k}=p, {W,M}=pk;
    ensure(msg.length===p.messageBytes && a.length===m,'Wrong input width.');
    const y=new Int32Array(d);
    let score=0;
    for(let j=0;j<m;j++){
      const v=a[j];
      if(j>=s)score+=Math.abs(v);
      for(let i=0;i<d;i++)y[i]+=Math.imul(v,W[j*d+i]);
    }
    const flags=select(p,pk,y,a);
    for(let j=0;j<s;j++){
      const step=((flags>>>j)&1)*h;
      score+=Math.abs(a[j]-step);
      if(step)for(let i=0;i<d;i++)y[i]-=step*W[j*d+i];
    }
    for(let i=0;i<d;i++){
      const rem=((y[i]+h)&(b-1))-h;
      score+=Math.abs(rem);
      y[i]=((y[i]-rem)/b)&(Q-1);
    }
    ensure(score<=p.scoreBound,'Steering certificate failed.');
    for(let j=0;j<l;j++)if((msg[j>>>3]>>>(j&7))&1){
      for(let i=0;i<d;i++)y[i]^=M[j*d+i]*(Q>>>1);
    }
    return {wire:pack(y,k),score,flags};
  }
  function decrypt(p,D,wire){
    ensure(D.length===p.d*p.l,'Wrong secret size.');
    const c=unpack(wire,p.k,p.d), y=new Int32Array(p.l);
    for(let i=0;i<p.d;i++)for(let j=0;j<p.l;j++)y[j]+=Math.imul(c[i],D[i*p.l+j]);
    for(let j=0;j<p.l;j++)y[j]=((y[j]+p.Q/4)>>(p.k-1))&1;
    return pack(y,1);
  }
  function same(x,y){return x.length===y.length && x.every((a,i)=>y[i]===a);}
  return {plan,keygen,draw,message,initPublic,packPublic,unpack,pack,encrypt,decrypt,same};
}
if(typeof module!=='undefined' && module.exports)module.exports=createRsam;

