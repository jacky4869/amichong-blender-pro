'use strict';
const by=id=>document.getElementById(id);
const {stages,pairs,fixes,panels}=JSON.parse(by('data').textContent);
const pathFor=k=>k[0]==='@'?document.body.dataset.old+k.slice(1)+'.png':'v02/'+k+'.png';
const el=(tag,cl='',txt='')=>{const e=document.createElement(tag);if(cl)e.className=cl;e.textContent=txt;return e};
const icon=k=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg'),u=document.createElementNS(s.namespaceURI,'use');s.setAttribute('class','icon');s.setAttribute('aria-hidden','true');u.setAttribute('href','#'+k);s.append(u);return s};
function button(label,action,cls=''){
 const b=el('button',cls,label);b.type='button';b.onclick=action;return b;
}
function photo(key,label){const im=el('img');im.src=pathFor(key);im.alt=label;im.draggable=false;return im}
const text=(key,value)=>{by(key).textContent=value};
const num=i=>String(i).padStart(2,'0');
const modal=by('viewer'),large=by('large');
function openViewer(title,child){
 text('viewTitle',title);large.replaceChildren(child);
 if(!modal.open)modal.showModal();
 modal.scrollTop=0;by('dismiss').focus({preventScroll:true});
}
by('dismiss').onclick=()=>modal.close();
modal.addEventListener('click',e=>{if(e.target===modal){const r=modal.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)modal.close()}});
modal.onclose=()=>large.replaceChildren();
function inspect(key,label,dark=false){const img=photo(key,label);if(dark)img.className='dark';openViewer(label,img)}
function sheet(i){
 const [name,items]=panels[i],box=el('div','gridView');
 for(const [k,h] of items){
 const b=button('',()=>inspect(k,name+' · '+h));b.append(photo(k,''),el('span','',h));box.append(b);
 }
 openViewer(i===0?'v02 blockout · six approval views':'Shape trials · gray overlap, red missing, blue excess',box);
}
by('reference').onclick=()=>inspect('@reference','Original reference · generated with OpenAI');
by('delivered').onclick=()=>inspect('@12-master','v01 · original delivery framing');
by('six').onclick=()=>sheet(0);by('trials').onclick=()=>sheet(4);

function swipe(container,row,initial=50,zoom=true){
 const [label,l,r,left,right]=row;
 const area=el('div','swipe'),layer=el('div','layer'),line=el('div','divider'),handle=el('span');
 area.tabIndex=0;area.setAttribute('role','slider');
 area.setAttribute('aria-label',label+' · drag or use arrow keys to compare '+left+' with '+right);
 area.setAttribute('aria-valuemin','0');area.setAttribute('aria-valuemax','100');
 layer.append(photo(l,left+' · '+label));
 handle.append(icon('both'));line.append(handle);
 area.append(photo(r,right+' · '+label),layer,line);
 let pos=initial,drag=null;
 function set(v){
  pos=Math.round(Math.min(100,Math.max(0,v)));
  area.style.setProperty('--pos',pos+'%');
  area.dataset.edge=String(pos===0||pos===100);
  area.setAttribute('aria-valuenow',String(pos));
  area.setAttribute('aria-valuetext',pos+'% '+left+', '+(100-pos)+'% '+right);
 }
 function move(e){const box=area.getBoundingClientRect();if(box.width)set(100*(e.clientX-box.left)/box.width)}
 area.onpointerdown=e=>{
  if(e.button!==0||drag!==null)return;
  drag=e.pointerId;
  if(area.hasPointerCapture&&area.setPointerCapture){try{area.setPointerCapture(drag)}catch{}}
  area.focus({preventScroll:true});move(e);
 };
 area.onpointermove=e=>{if(drag===e.pointerId)move(e)};
 area.onpointerup=e=>{if(drag===e.pointerId){move(e);drag=null}};
 area.onpointercancel=area.onlostpointercapture=e=>{if(drag===e.pointerId)drag=null};
 area.onkeydown=e=>{
  const inc=e.shiftKey?10:2;
  const map={ArrowLeft:pos-inc,ArrowDown:pos-inc,ArrowRight:pos+inc,ArrowUp:pos+inc,PageUp:pos+10,PageDown:pos-10,Home:0,End:100,' ':50};
  if(e.key==='Enter'){e.preventDefault();set(50)}
  else if(Object.hasOwn(map,e.key)){e.preventDefault();set(map[e.key])}
 };
 const bar=el('div','plateBar'),reset=button('Drag to compare',()=>{set(50);area.focus({preventScroll:true})});
 reset.prepend(icon('both'));reset.setAttribute('aria-label','Center the comparison divider');
 const showL=button(left,()=>set(100)),showR=button(right,()=>set(0));
 showL.setAttribute('aria-label','Show only '+left);showR.setAttribute('aria-label','Show only '+right);
 bar.append(showL,reset,showR);container.replaceChildren(area,bar);
 if(zoom){
 const more=button('',()=>{const plate=el('div','plate');swipe(plate,row,pos,false);openViewer(label+' · '+left+' / '+right,plate)},'expand');
 more.setAttribute('aria-label','Enlarge '+label+' comparison');more.append(icon('expand'));container.append(more);
 }
 set(pos);
}
function mark(id,i){
 const key={versions:'edition-',repairs:'repair-',track:'v02-stage-',inspections:'inspect-'}[id];
 const h='#'+key+num(i+(id==='track'?0:1));
 try{history.replaceState(null,'',h)}catch{}
}
function group(id,items,render,number=false){
 const box=by(id);
 function choose(i){render(i);mark(id,i)}
 items.forEach((name,i)=>{
  const b=button(name,()=>choose(i));
  if(number)b.prepend(el('b','',num(i)));
  b.onkeydown=e=>{
   const map={ArrowLeft:i-1,ArrowUp:i-1,ArrowRight:i+1,ArrowDown:i+1,Home:0,End:items.length-1};
   if(Object.hasOwn(map,e.key)){
    e.preventDefault();const n=(map[e.key]+items.length)%items.length;
    choose(n);box.children[n].focus();
   }
  };box.append(b);
 });
}
function select(id,n){Array.from(by(id).children).forEach((b,i)=>{b.setAttribute('aria-pressed',String(i===n));b.tabIndex=i===n?0:-1})}
function edition(i){
 select('versions',i);swipe(by('hero'),pairs[i]);text('versionNote',pairs[i][5]);
}
let active=0;
function stage(i){
 active=i;select('track',i);
 const [name,count,short,title,action,check,prompt,repair]=stages[i];
 const art=by('art');art.src=pathFor(name);art.alt='Stage '+num(i)+' · '+title;
 text('save',name+'.blend');text('stepNo','Stage '+num(i)+'  ·  '+count.toLocaleString('en-US')+' triangles');
 text('stepTitle',title);text('action',action);text('check',check);text('prompt',prompt);
 by('prev').disabled=i===0;by('next').disabled=i===stages.length-1;
 by('enlargeStage').onclick=()=>inspect(name,num(i)+' · '+title);
 const related=by('related');
 related.textContent=repair===null?'Compare studio and dusk ↑':'Compare '+fixes[repair][0].toLowerCase()+' ↓';
 related.href=repair===null?'#edition-09':'#repair-'+num(repair+1);
 related.onclick=()=>{if(repair===null)edition(8);else fix(repair)};
}
by('prev').onclick=()=>{stage(Math.max(active-1,0));mark('track',active)};
by('next').onclick=()=>{stage(Math.min(active+1,stages.length-1));mark('track',active)};
function fix(i){
 select('repairs',i);swipe(by('board'),fixes[i]);
 text('pairNo','Repair '+num(i+1)+' / 09');text('pairTitle',fixes[i][0]);text('change',fixes[i][5]);text('observe',fixes[i][6]);
 const n=[0,1,3,4,4,6,8,10,11][i];text('backStage','Open save '+num(n)+' ↑');by('backStage').href='#v02-stage-'+num(n);by('backStage').onclick=()=>stage(n);
}
function panel(i){
 select('inspections',i);
 const [name,pics,note]=panels[i],box=by('gallery');text('galleryText',note);
 box.dataset.set=String(i);
 box.replaceChildren(...pics.map(([k,h])=>{
  const b=button('',()=>inspect(k,name+' · '+h,i===3)),im=photo(k,'');im.loading='lazy';b.append(im,el('span','',h));return b;
 }));
}
group('versions',pairs.map(p=>p[0]),edition);
group('track',stages.map(p=>p[2]),stage,true);
group('repairs',fixes.map(p=>p[0]),fix);
group('inspections',panels.map(p=>p[0]),panel);
edition(0);stage(0);fix(7);panel(0);
function follow(){
 if(/^#(?:stage-(?:0[1-9]|1[0-2])|compare-(?:exposure|petals|moss|light|hip|bud|reference))$/.test(location.hash)){
  location.replace('v01.html'+location.hash);return;
 }
 const m=location.hash.match(/^#(?:v02-)?(stage|repair|edition|inspect)-(\d{1,2})$/);
 if(!m)return;
 const [fn,items,id,offset]={stage:[stage,stages,'build',0],repair:[fix,fixes,'compare',1],edition:[edition,pairs,'top',1],inspect:[panel,panels,'review',1]}[m[1]];
 const i=Number(m[2])-offset;if(!items[i])return;
 fn(i);by(id).scrollIntoView();
}
window.addEventListener('hashchange',follow);follow();
