'use strict';
const byId=id=>document.getElementById(id);
const view=document.querySelectorAll('.step');
const slider=byId('residue');
const distance=n=>Math.min(n,8-n);
let previous=1,turn=1;
function setPair(value){
  const z=(value+8)%8, shifted=(z+4)%8;
  const a=distance(z), b=distance(shifted);
  const move=((z-previous+12)%8)-4;
  turn+=move; previous=z;
  byId('pointer').style.transform='rotate('+(turn*45)+'deg)';
  document.querySelector('.art').style.setProperty('--twist',((turn-1)*15)+'deg');
  byId('pair').innerHTML='z = '+z+' <b>↔</b> z′ = '+shifted;
  document.querySelectorAll('.ring span').forEach((el,i)=>{
    el.classList.toggle('first',i===z);
    el.classList.toggle('second',i===shifted);
  });
  byId('distanceA').textContent=a;
  byId('distanceB').textContent=b;
  byId('current').value=z;
  slider.value=z;
  byId('fill').style.width=(25*a)+'%';
  const unit=n=>n===1?' step':' steps';
  byId('explain').textContent='The nearest multiples of 8 are '+a+unit(a)+' from residue '+z+' and '+b+unit(b)+' from residue '+shifted+'.';
}
view.forEach(button=>{
  button.hidden=false;
  button.addEventListener('click',()=>setPair(Number(slider.value)+Number(button.dataset.shift)));
});
document.querySelector('.controls').hidden=false;
slider.addEventListener('input',()=>setPair(Number(slider.value)));
setPair(1);
const measurements={128:[2.054,2.255,4.849],256:[7.705,7.304,12.743],512:[41.858,43.331,54.101]};
const buttons=document.querySelectorAll('[data-d]');
function setDimension(d) {
  const values=measurements[d];
  const change=100*(values[1]/values[0]-1);
  buttons.forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.d===String(d))));
  document.querySelectorAll('.metric').forEach((el,i)=>{
    el.querySelector('output').value=values[i].toFixed(3)+' µs';
    el.querySelector('span').style.width=(values[i]*100/Math.max(...values))+'%';
  });
  byId('compare').textContent='At dimension '+d+', greedy steering took '+Math.abs(change).toFixed(1)+'% '+(change>0?'longer':'less time')+' than plain rounding.';
}
document.querySelector('.switch').hidden=false;
buttons.forEach(b=>b.addEventListener('click',()=>setDimension(b.dataset.d)));
setDimension(512);
const copy=byId('copy');
copy.hidden=false;
copy.addEventListener('click',async()=>{
  const text=byId('bibtex');
  try {
    await navigator.clipboard.writeText(text.textContent.trim());
    byId('copied').textContent='Copied';
  }catch{
    const range=document.createRange();
    range.selectNodeContents(text);
    window.getSelection().removeAllRanges();
    window.getSelection().addRange(range);
    byId('copied').textContent='Selected. Use Ctrl+C or ⌘C.';
  }
});
const menu=byId('menu'), toggle=byId('menuButton');
toggle.hidden=false;
function nav(open){
  toggle.setAttribute('aria-expanded',String(open));
  menu.classList.toggle('open',open);
}
document.documentElement.classList.add('js');
toggle.addEventListener('click',()=>nav(!menu.classList.contains('open')));
menu.addEventListener('click',()=>nav(false));
document.addEventListener('click',event=>{if(!event.target.closest('header'))nav(false)});
document.addEventListener('keydown',event=>{
  if(event.key==='Escape'&&menu.classList.contains('open')){nav(false);toggle.focus()}
});
