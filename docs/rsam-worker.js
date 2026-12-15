/* Browser worker entry. Its only inputs come from the research UI.
 * Each benchmark runs in a fresh worker, separate from the key playground. */
function rsamWorkerEntry() {
  'use strict';
  const engine=createRsam(self.crypto);
  const now=()=>performance.now();
  const hex=bytes=>Array.from(bytes,v=>v.toString(16).padStart(2,'0')).join('');
  const post=(type,info={})=>self.postMessage({type,...info});
  let state=null;
  function verify(msg,back) {
    if(!engine.same(msg,back))throw new Error('Verification failed. Run stopped. No timing result was recorded.');
  }
  function round(p,key,msg) {
    const coins=engine.draw(p);
    const enc=engine.encrypt(p,key.publicKey,msg,coins);
    const back=engine.decrypt(p,key.privateKey,enc.wire);
    verify(msg,back);
    return {msg:hex(msg),out:hex(back),wire:hex(enc.wire),score:enc.score,
      flags:p.s?enc.flags.toString(2).padStart(p.s,'0').split('').reverse().join(''):'none'};
  }
  function stats(list){
    const sorted=list.slice().sort((x,y)=>x-y);
    const q=n=>sorted[Math.ceil(n*sorted.length)-1];
    return {min:sorted[0],median:q(0.5),p95:q(0.95),
      mean:sorted.reduce((a,b)=>a+b,0)/sorted.length,max:sorted[sorted.length-1]};
  }
  function batch(p,key,n,inputs) {
    const enc=new Array(n),back=new Array(n);
    const start=now();
    for(let i=0;i<n;i++)enc[i]=engine.encrypt(p,key.publicKey,inputs[i].msg,inputs[i].coins);
    const mid=now();
    for(let i=0;i<n;i++)back[i]=engine.decrypt(p,key.privateKey,enc[i].wire);
    const end=now();
    for(let i=0;i<n;i++)verify(inputs[i].msg,back[i]);
    return {encryptUs:1000*(mid-start)/n,decryptUs:1000*(end-mid)/n,pairUs:1000*(end-start)/n};
  }
  const inputBatch=(p,n)=>Array.from({length:n},()=>({msg:engine.message(p),coins:engine.draw(p)}));
  function benchmark({d,study,batches,scope,selector}) {
    if(![5,12,24].includes(batches))throw new Error('Invalid batch count.');
    const started=now();
    const tests=scope==='all'?['plain','greedy','walsh']:[selector];
    const plans=tests.map(s=>engine.plan(d,study,s));
    const keyCount=3;
    const batchSize={128:128,256:48,512:16}[d];
    const total=tests.length*batches*batchSize*keyCount;
    const rows=plans.map(p=>({selector:p.selector,pkBytes:p.pkBytes,ctBytes:p.ctBytes,skBytes:p.skBytes,
      k:p.k,controls:p.s,free:p.f,keygenMs:[],samples:[],verified:0}));
    // Greedy and Walsh share keys and input batches. Rotate execution order by key and batch.
    const groups=[plans.filter(p=>p.s===0),plans.filter(p=>p.s!==0)].filter(a=>a.length);
    let done=0;
    for(let rep=0;rep<keyCount;rep++){
      for(const group of rep%2?groups.slice().reverse():groups){
        const p=group[0];
        post('progress',{done,total,phase:'Generating '+(p.s?'steered':'plain')+' key '+(rep+1)+' of '+keyCount});
        const start=now(),key=engine.keygen(p),keyMs=now()-start;
        for(const target of group)rows[plans.indexOf(target)].keygenMs.push(keyMs);
        for(let i=-1;i<batches;i++){
          const input=inputBatch(p,batchSize);
          for(const target of (i+rep)%2?group.slice().reverse():group){
            const measured=batch(target,key,batchSize,input);
            if(i<0)continue;
            const row=rows[plans.indexOf(target)];
            row.samples.push({key:rep+1,batch:i+1,...measured});
            row.verified+=batchSize;
            done+=batchSize;
            post('progress',{done,total,phase:target.selector+' · key '+(rep+1)+' of '+keyCount});
          }
        }
        key.privateKey.fill(0);
      }
    }
    for(const row of rows){
      row.timing={keygenMs:stats(row.keygenMs)};
      for(const field of ['encryptUs','decryptUs','pairUs']){
        row.timing[field]=stats(row.samples.map(v=>v[field]));
      }
      const mean=row.timing.pairUs.mean;
      row.pairsPerSecond=mean>0?1e6/mean:null;
    }
    post('bench',{report:{version:'RSAM 0.2',createdAt:new Date().toISOString(),engine:'Browser JavaScript worker',
      params:{d,study,selectors:tests,keysPerSelector:keyCount,batchesPerKey:batches,batchSize,warmupBatchesPerKey:1},
      notes:'Quantiles use inverse empirical CDF over per-batch means. Key generation includes randomness, sampling, key checks and mask setup. Pair timing includes packing, unpacking and the score check. Inputs, verification and worker startup are outside pair timing. Greedy and Walsh share keys and inputs when both are run. Zero means below the browser timer resolution.',
      verified:done,failed:0,wallMs:now()-started,rows}});
  }
  self.onmessage=async({data})=>{
    try{
      if(data.action==='benchmark'){benchmark(data);return;}
      if(data.action==='keygen'){
        const p=engine.plan(data.d,data.study,data.selector);
        if(state)state.key.privateKey.fill(0);
        state=null;
        const t=now(),key=engine.keygen(p),elapsed=now()-t;
        const bytes=engine.packPublic(p,key.publicKey);
        const fingerprint=self.crypto.subtle?hex(new Uint8Array(await self.crypto.subtle.digest('SHA-256',bytes))):null;
        const trial=round(p,key,engine.message(p));
        state={p,key,bytes};
        post('key',{fingerprint,elapsed,head:hex(bytes.subarray(0,32)),trial,limit:key.limit,trials:key.trials,
          coverageTrials:key.coverageTrials});
        return;
      }
      if(!state)throw new Error('Generate a key pair first.');
      const {p,key,bytes}=state;
      switch(data.action) {
        case 'round': {
          if(typeof data.hex!=='string'||data.hex.length!==2*p.messageBytes||!/^[a-f0-9]+$/i.test(data.hex)) {
            throw new Error('Enter exactly '+(2*p.messageBytes)+' hexadecimal digits.');
          }
          const msg=Uint8Array.from(data.hex.match(/../g),n=>parseInt(n,16));
          post('round',{trial:round(p,key,msg)});break;
        }
        case 'peek':post('peek',{head:hex(new Uint8Array(key.privateKey.buffer,0,32))});break;
        case 'export':{
          const part=data.secret?new Uint8Array(key.privateKey.buffer.slice(0)):bytes.slice();
          self.postMessage({type:'download',secret:!!data.secret,bytes:part.buffer},[part.buffer]);
          break;
        }
        default:throw new Error('Unexpected request.');
      }
    }catch(error){post('error',{message:error.message});}
  };
}

function newRsamWorker(){
  const text=createRsam.toString()+'\n('+rsamWorkerEntry.toString()+')();';
  const url=URL.createObjectURL(new Blob([text],{type:'text/javascript'}));
  try{return new Worker(url,{name:'RSAM research lab'});}
  finally{URL.revokeObjectURL(url);}
}

