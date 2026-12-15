/* UI for the local RSAM 0.2 research demo. No access to storage or the network. */
(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const number=n=>n.toLocaleString('en-US');
  const bytes=n=>number(n)+' B';
  const cap=s=>s[0].toUpperCase()+s.slice(1);
  const hex=a=>Array.from(a,x=>x.toString(16).padStart(2,'0')).join('');
  const engine=createRsam(globalThis.crypto);
  const sizes=[...document.querySelectorAll('[data-size]')];
  let d=128, p, tab='keys', generator, bench, currentTrial, report, ready=false, busy=false;
  const format=(v,digits)=>v===0?'below resolution':v<10**(-digits)?'<'+(10**(-digits)).toFixed(digits):v.toFixed(digits);
  const status=(state,text)=>{$('workerStatus').dataset.state=state;$('workerStatus').textContent=text;};
  const err=text=>{$('labError').textContent=text;$('labError').hidden=!text;};
  const download=(name,data,type)=>{
    const a=document.createElement('a');
    const blob=new Blob([data],{type}),url=URL.createObjectURL(blob);
    a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),20000);
  };
  const id=()=>['RSAM-0.2',p.study,p.d,p.selector].join('-');
  function lock(value){
    busy=value;
    $('parameters').disabled=value;
    $('generate').disabled=value;
    $('roundTrip').disabled=value;
    $('randomize').disabled=value;
    $('msg').disabled=value;
    $('runBench').disabled=value;
    for(const id of ['publicDownload','reveal','privateDownload','wireDownload'])$(id).disabled=value;
    $('keysTab').disabled=value;
    $('benchTab').disabled=value;
    $('clear').disabled=!ready&&!value;
    $('settings').setAttribute('aria-busy',String(value));
  }
  function hideSecret(){
    $('secretTools').hidden=true;$('secret').textContent='•••• •••• •••• ••••';
    $('reveal').textContent='Reveal';$('reveal').setAttribute('aria-pressed','false');
  }
  function invalidate(){
    currentTrial=null;
    $('trialResult').hidden=true;
    $('match').textContent='';
    for(const id of ['score','flags','ciphertext','recovered','msgError'])$(id).textContent='';
    $('msg').removeAttribute('aria-invalid');
    document.querySelector('.cipher').open=false;
  }
  function clearPair(){
    if(generator){generator.onmessage=null;generator.onerror=null;generator.terminate();}
    generator=null;ready=false;
    $('clear').textContent='Clear';
    hideSecret();invalidate();
    $('keyOutput').hidden=true;$('empty').hidden=false;
    $('keyStatus').textContent='No keys yet';
    $('msg').value='';
    $('fingerprint').textContent='';
    $('generation').textContent='';
    $('certificate').textContent='';
    $('generate').querySelector('span').textContent='Generate keys';
    lock(false);status('ready','Local only');
    err('');
  }
  function emptyReport(){
    report=null;
    $('benchOutput').hidden=true;$('benchBars').replaceChildren();$('liveTable').replaceChildren();
    $('benchMessage').textContent='';$('progressBox').hidden=true;
    $('runBench').querySelector('span').textContent='Run benchmark';
  }
  function refreshBench(){
    const total=Number($('runs').value)*3*({128:128,256:48,512:16})[p.d];
    const all=$('allModes').checked;
    $('selector').disabled=tab==='bench' && all;
    $('benchInfo').textContent=(all?'Compare plain rounding, greedy steering and exact Walsh. ':'Measure '+p.selector+' only. ')+
      'Three fresh keys and '+number(total)+' verified pairs per selector. Key generation runs separately from pair timing.';
  }
  function updatePlan(){
    clearPair();emptyReport();
    p=engine.plan(d,$('study').value,$('selector').value);
    sizes.forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.size)===d)));
    $('pkSize').textContent=bytes(p.pkBytes);
    $('skSize').textContent=bytes(p.skBytes);
    $('ctSize').textContent=bytes(p.ctBytes);
    $('msgLabel').textContent='Test message · '+p.l+' bits · '+(2*p.messageBytes)+' hex digits';
    $('msg').parentElement.classList.toggle('longMessage',p.messageBytes===16);
    $('paramNote').textContent='q = 65,536  ·  '+p.l+' message bits';
    refreshBench();
  }
  function switchTab(next,updateUrl){
    if(busy)return;
    const measuring=next==='bench';
    tab=next;hideSecret();err('');
    $('keysPanel').hidden=measuring;$('benchPanel').hidden=!measuring;
    $('keysTab').setAttribute('aria-pressed',String(!measuring));
    $('benchTab').setAttribute('aria-pressed',String(measuring));
    $('benchOptions').hidden=!measuring;
    $('expiry').textContent=measuring?'A run uses separate keys. Changing the profile clears any playground keys.':'Changing the profile clears the key pair.';
    refreshBench();
    if(updateUrl){
      try{history.replaceState(null,'',measuring?'#benchmark':'#lab');}catch{}
    }
  }
  function setTrial(trial){
    currentTrial=trial;
    $('msg').value=trial.msg;
    $('trialResult').hidden=false;
    $('match').textContent='✓ Verified';
    $('recovered').textContent=trial.out;
    $('ciphertext').textContent=trial.wire;
    $('score').textContent=number(trial.score);
    $('flags').textContent=trial.flags;
    $('cipherSummary').textContent='Packed ciphertext · '+bytes(p.ctBytes);
  }
  function restore(){
    lock(false);
    status('ready','Local only');
  }
  function failGen(text){
    clearPair();err(text);status('error','Retry');
  }
  function handleKey({data}){
    if(data.type==='error'){failGen(data.message);return;}
    if(data.type==='key'){
      ready=true;
      $('generate').querySelector('span').textContent='Regenerate keys';
      $('keyOutput').hidden=false;$('empty').hidden=true;
      $('fingerLabel').textContent=data.fingerprint?'Public key · SHA-256':'Public key · first 32 bytes';
      $('fingerprint').textContent=data.fingerprint||data.head;
      $('generation').textContent='Keygen '+format(data.elapsed,2)+' ms';
      $('keyStatus').textContent='Generated';
      $('certificate').textContent='Error bound '+number(data.limit)+' < 16,384  ·  '+p.m+' rows  ·  '+p.s+' controls';
      setTrial(data.trial);restore();
    }else if(data.type==='round'){setTrial(data.trial);restore();}
    else if(data.type==='peek'){
      if(!$('keysPanel').hidden && $('reveal').getAttribute('aria-pressed')==='true'){
        $('secret').textContent=data.head;$('secretTools').hidden=false;
      }
    }else if(data.type==='download'){
      download(id()+(data.secret?'-private-demo.bin':'-public.bin'),data.bytes,'application/octet-stream');
      if(data.secret)hideSecret();
    }
  }
  function generate(){
    if(busy)return;
    clearPair();lock(true);status('busy','Generating keys');
    $('generate').querySelector('span').textContent='Generating…';
    $('clear').textContent='Cancel';
    try{
      generator=newRsamWorker();
      generator.addEventListener('message',e=>{
        if(e.currentTarget!==generator)return;
        $('clear').textContent='Clear';handleKey(e);
      });
      generator.onerror=()=>failGen('Unable to start the key worker. Use a recent browser or serve docs on localhost.');
      generator.postMessage({action:'keygen',d:p.d,study:p.study,selector:p.selector});
    }catch(e){failGen(e.message);}
  }
  function runRound(){
    const msg=$('msg').value.trim();invalidate();
    if(!ready||busy)return;
    if(!/^[a-f0-9]+$/i.test(msg)||msg.length!==p.messageBytes*2){
      $('msgError').textContent='Use exactly '+p.messageBytes*2+' hex digits (0–9, a–f).';
      $('msg').setAttribute('aria-invalid','true');$('msg').focus();return;
    }
    lock(true);status('busy','Verifying');
    generator.postMessage({action:'round',hex:msg});
  }
  function drawReport(data){
    report=data;
    $('benchMessage').textContent='✓ '+number(data.verified)+' pairs verified · '+data.failed+' failures · '+(data.wallMs/1000).toFixed(2)+' s elapsed';
    $('benchOutput').hidden=false;
    const worst=Math.max(...data.rows.map(r=>r.timing.pairUs.median));
    const metric=(t,unit)=>t===0?'Below resolution':format(t,unit==='ms'?2:3)+' '+unit;
    $('benchBars').innerHTML=data.rows.map(r=>
      '<div class="speed"><b>'+cap(r.selector)+'</b><div><i style="width:'+(worst?100*r.timing.pairUs.median/worst:0)+'%"></i></div><code>'+metric(r.timing.pairUs.median,'µs')+'</code></div>'
    ).join('');
    const list=[
      ['Keygen · median',r=>metric(r.timing.keygenMs.median,'ms')],
      ['Encrypt · median',r=>metric(r.timing.encryptUs.median,'µs')],
      ['Decrypt · median',r=>metric(r.timing.decryptUs.median,'µs')],
      ['Pair · p95',r=>metric(r.timing.pairUs.p95,'µs')],
      ['Pairs per second',r=>r.pairsPerSecond?number(Math.round(r.pairsPerSecond)):'Unavailable'],
      ['Public key',r=>bytes(r.pkBytes)],
      ['Ciphertext',r=>bytes(r.ctBytes)],
      ['Verified pairs',r=>number(r.verified)]
    ];
    $('liveTable').innerHTML='<table><caption class="sr-only">Local measurements</caption><thead><tr><th>Metric</th>'+
      data.rows.map(r=>'<th scope="col">'+cap(r.selector)+'</th>').join('')+'</tr></thead><tbody>'+
      list.map(([name,fn])=>'<tr><th scope="row">'+name+'</th>'+data.rows.map(r=>'<td>'+fn(r)+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
  }
  function stopBench(message){
    if(bench){bench.onmessage=null;bench.onerror=null;bench.terminate();}bench=null;
    $('stop').hidden=true;$('progressBox').hidden=true;
    $('runBench').querySelector('span').textContent='Run again';
    restore();
    if(message)$('benchMessage').textContent=message;
  }
  function startBench(){
    if(busy)return;
    emptyReport();err('');lock(true);
    $('stop').hidden=false;
    $('runBench').querySelector('span').textContent='Running…';
    $('progressBox').hidden=false;$('progress').value=0;
    $('phase').textContent='Preparing worker';$('count').textContent='';status('busy','Measuring');
    try{
      bench=newRsamWorker();
      bench.onmessage=event=>{
        if(event.currentTarget!==bench)return;
        const {data}=event;
        if(data.type==='progress'){
          $('progress').value=data.done/data.total;
          $('phase').textContent=cap(data.phase);
          $('count').textContent=number(data.done)+' / '+number(data.total);
        }else if(data.type==='bench'){
          stopBench();drawReport(data.report);
        }else if(data.type==='error'){stopBench();err(data.message);}
      };
      bench.onerror=()=>{stopBench();err('Benchmark worker stopped. Try a smaller dimension or a recent browser.');};
      bench.postMessage({action:'benchmark',d:p.d,study:p.study,selector:p.selector,
        batches:Number($('runs').value),scope:$('allModes').checked?'all':'selected'});
    }catch(e){stopBench();err(e.message);}
  }
  function saveReport(mode){
    if(!report)return;
    const name='RSAM-benchmark-'+p.study+'-'+d+'-'+report.createdAt.replace(/[:.]/g,'-');
    if(mode==='json'){download(name+'.json',JSON.stringify(report,null,2),'application/json');return;}
    const lines=['created_utc,d,study,selector,public_bytes,private_bytes,ciphertext_bytes,key_index,keygen_ms,batch_index,pairs,encrypt_mean_us,decrypt_mean_us,pair_mean_us,verified'];
    for(const row of report.rows)for(const sample of row.samples){
      lines.push([report.createdAt,d,p.study,row.selector,row.pkBytes,row.skBytes,row.ctBytes,sample.key,
        row.keygenMs[sample.key-1],sample.batch,report.params.batchSize,sample.encryptUs,sample.decryptUs,sample.pairUs,report.params.batchSize].join(','));
    }
    download(name+'.csv',lines.join('\r\n')+'\r\n','text/csv;charset=utf-8');
  }
  $('keysTab').onclick=()=>switchTab('keys',true);
  $('benchTab').onclick=()=>switchTab('bench',true);
  sizes.forEach(b=>b.onclick=()=>{if(!busy&&Number(b.dataset.size)!==d){d=Number(b.dataset.size);updatePlan();}});
  $('settings').onsubmit=e=>e.preventDefault();
  $('study').onchange=updatePlan;
  $('selector').onchange=updatePlan;
  for(const name of ['runs','allModes'])$(name).onchange=()=>{emptyReport();refreshBench();};
  $('generate').onclick=generate;
  $('clear').onclick=()=>{clearPair();$('clear').textContent='Clear';};
  $('reveal').onclick=()=>{
    if($('reveal').getAttribute('aria-pressed')==='true'){hideSecret();return;}
    $('reveal').textContent='Hide';$('reveal').setAttribute('aria-pressed','true');
    generator.postMessage({action:'peek'});
  };
  $('publicDownload').onclick=()=>generator.postMessage({action:'export',secret:false});
  $('privateDownload').onclick=()=>generator.postMessage({action:'export',secret:true});
  $('msg').oninput=invalidate;
  $('msg').onkeydown=event=>{if(event.key==='Enter')runRound()};
  $('randomize').onclick=()=>{invalidate();$('msg').value=hex(engine.message(p));};
  $('roundTrip').onclick=runRound;
  $('wireDownload').onclick=()=>{if(currentTrial)download(id()+'-ciphertext.bin',
    Uint8Array.from(currentTrial.wire.match(/../g),v=>parseInt(v,16)),'application/octet-stream');};
  $('runBench').onclick=startBench;
  $('stop').onclick=()=>stopBench('Stopped. Partial measurements discarded.');
  $('json').onclick=()=>saveReport('json');
  $('csv').onclick=()=>saveReport('csv');
  function route(){
    const id=location.hash;
    if(!busy && ['#lab','#benchmark'].includes(id)){
      switchTab(id==='#benchmark'?'bench':'keys',false);
      if(id==='#benchmark')$('lab').scrollIntoView();
    }
  }
  window.addEventListener('hashchange',route);
  window.addEventListener('pagehide',()=>{
    if(bench)stopBench('Stopped when the page closed.');
    clearPair();
  });
  document.addEventListener('visibilitychange',()=>{if(document.hidden)hideSecret();});
  updatePlan();route();
  if(!globalThis.crypto?.getRandomValues||!globalThis.Worker){
    lock(true);$('clear').disabled=true;status('error','Unavailable');
    err('A modern browser with local randomness and Web Workers is required.');
  }
})();
