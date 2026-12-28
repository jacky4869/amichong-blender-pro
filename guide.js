'use strict';
const stages = [
 ['01-base','Foot and shaft','Set the foot at Z = 0. Stack two octagonal steps, the lower seat, a tapered shaft and the two collars. Use 1,500 mm as the assumed height of the complete lantern.','The first studio test hid the collar edges. Set the background to white for camera rays and reduce the three lights to 38% of their initial power. The same six meshes now read clearly.','745','344','exposure','Compare the exposure'],
 ['02-chamber','Chamber and openings','Place the tray between 831 and 878 mm. Cut a 170 mm square through the front wall and a 128 mm circle through the right wall.','Face the square opening. The circle belongs on your right. The reference hides the left and back, so both remain solid. The assembly now has 12 meshes.','1,100','632','reference','Check the reference'],
 ['03-blockout','Roof and finial','Build the roof from 1,100 mm up. Flare the four corners, then finish with a simple pointed bud. Keep the roof 556 mm wide along X. The angled reference also shows depth.','The user approved the 17-mesh v01 after checking six views. For a new object, get approval for that specific shape, scale and direction before adding detail.','1,500','1,060','six','Inspect the six views'],
 ['04-profiles','Stone profiles','Reopen the approved file. Hide the original collection and work on independent copies. Sweep four roof faces along one continuous profile. Round the collars and soften the edges.','Increase the circle from 16 to 96 segments. Keep the original 23 contact planes and recheck the width. The clay study uses a 164 mm lens, 22.5° to the right of the front.','1,500','69,572','hip','Inspect the roof correction'],
 ['05-carving','Grille and lotus','Recess the grille in the 24 mm front wall. Break the horizontal bars where they meet the uprights. Fit two thin diffusers behind the openings.','Vary the radius of the stone to carve 12 petals into each support and eight into the bud. In soft light the valleys between the lower petals almost disappear.','1,500','205,324','petals','Compare the petal edges'],
 ['06-relief','Deeper relief','Cut deeper into the valleys between petals and sharpen each raised rim. Leave the camera and neutral material in place to judge the form before applying colour.','Look for a thin highlight on each rim and a dark V between adjacent petals. Check the opening directions and roof span again. The finer mesh will need another inspection.','1,500','318,636','petals','Compare the relief'],
 ['07-granite','Dry granite','Build M_Granite with four Noise Texture scales at 8.2, 65, 305 and 903. Combine weathering, fissures, dark flakes and quartz. One Blender unit represents a metre.','Use a common object origin for consistent grain across the stone. Assign M_AgedBronze to the grille for contrast and M_Washi to the two paper panels.','1,500','318,636','moss','Compare the stone surface'],
 ['08-moss','Moss on the ledges','Multiply a height mask by the upward component of each surface normal. Break up the mask with noise and use it to mix olive moss into the granite.','Compare the dry and mossy versions under the same studio lights. Check that growth follows the roof and lower ledges while the vertical shaft stays mostly clear.','1,500','318,636','moss','Inspect the moss mask'],
 ['09-light','First light','In M_Washi, measure the distance from the chamber centre. Map 0.100–0.157 m to an emission falloff of 2.15–0.51 and modulate it with paper grain.','The key, fill and rim are 122, 36 and 75 W. Check the middle square and the round opening. The yellow centre is too bright, and a notch in the eave catches the eye.','1,500','318,636','light','Compare the paper light'],
 ['10-balance','Light and roof balance','Reduce paper emission to 1.34–0.30. Set key, fill and rim to 135, 45 and 75 W. Add 14 W of bounce below the tray. Increase world fill from 0.31 to 0.37.','Ease the hips into a rounded square. The sharp-edge warning count falls from 124 to zero. Two checks are still skipped because the mesh exceeds the inspection limit.','1,500','318,636','hip','Compare the roof corners'],
 ['11-density','Lower ring density','EL4CTEO skipped floating and z-fighting checks above 300,000 triangles. Reduce the two support rings from 576 to 504 samples and the bud from 432 to 384.','Run the whole-asset check again at its original tolerance. Both checks run now, revealing 5,503 possible coplanar triangle pairs at the tip of D17_Bud.','1,500','287,244','bud','Inspect the tip topology'],
 ['12-master','Studio master','Keep 384 samples around the widest part of the bud. Halve the ring count as the radius drops below 35, 18, 9 and 5 mm. Join the last ring at one apex.','Reopen the save. The final checks find zero flagged coplanar pairs and zero floating parts. Compare the result with the reference and read the remaining mesh warnings below.','1,500','273,278','reference','Compare with the reference']
];
const prompts = [
 'Use $amichong-blender-pro to block out this lantern at 1,500 mm tall. Save each stage. Show six labelled views with dimensions, then wait for my confirmation of the shape, proportions and orientation.',
 'Work on a copy of my approved blockout. Refine the eaves and collars, recess the grille and carve the lotus. Keep the dimensions fixed and show both carving passes in neutral clay from the same camera.',
 'Show the dry and mossed granite under identical light. Then switch on the paper diffusers and preserve the material nodes so I can adjust them. Save the three versions separately.',
 'Reopen my latest save. Run the full geometry checks with the original limits. Record skips and warnings, show the affected area, fix it in a new revision and repeat the same checks.'
];
const pairs = [
 ['exposure','Exposure','00-studio-initial','01-base','First test','01 · Corrected','Recover the stone edges','The first preview had a grey horizon and washed-out highlights. A white background for camera rays and 38% of the initial area-light power brought back the shadows.','Watch the two collars and the sloped seat. The geometry stays at six meshes and 344 triangles.'],
 ['petals','Lotus carving','petal-before','petal-after','05 · Shallow','06 · Refined','Separate the petals','In the first carving the shallow valleys disappear under soft light. Deeper cuts and tighter rims separate each petal in the same clay material.','Follow the V between two petals. The narrow shadow comes from the mesh itself.'],
 ['moss','Moss','07-granite','08-moss','07 · Dry stone','08 · Moss','Keep growth on the ledges','The camera and lights stay in place. Orientation and height guide the moss, and noise makes the edge irregular.','Look at the roof below the bud and at the stone steps. The shaft receives very little green.'],
 ['light','Paper light','lamp-before','lamp-after','09 · First light','10 · Balanced','Bring back the paper grain','With the first light, the centre of the paper glows yellow and loses texture. Reducing the falloff from 2.15–0.51 to 1.34–0.30 makes the fibres visible.','The fill and bounce lighting changed too. Look through the nine cells and along the inner edge of the circular opening.'],
 ['hip','Roof corner','hip-before','hip-after','09 · Pinched','10 · Rounded','Smooth the eave','The first profile folds inward at the right corner. Ease the rise into each hip and use a rounded square section to keep the edge continuous.','The lighting also changed here. The independent mesh check found 124 sharp transitions with smoothing before the fix and zero after it.'],
 ['bud','Bud topology','tip-before','tip-after','11 · Dense cap','12 · Single apex','Let the rings narrow','A uniform vertex count crowded the smallest rings. Reducing each ring as it approaches the tip and closing it at one point took the warning count from 5,503 potential pairs to zero.','This temporary overlay traces real mesh edges. The saved studio scene contains no overlay.'],
 ['reference','Reference','reference','12-master','AI reference','12 · Master','Return to the reference','Compare the width of the eaves and the alignment of the two windows. The unseen back and left were modelled as solid. Bronze gives the grille extra contrast.','The reference is one generated image. The final frame is a Blender render from a similar viewpoint. The two projections do not register exactly.']
];
const angles = [['01_front','Front · −Y'],['02_back','Back · +Y'],['03_left','Left · −X'],['04_right','Right · +X'],['05_top','Top · +Z'],['06_three_quarter','Three-quarter']];
const id = key => document.getElementById(key);
const write = (key,s) => {id(key).textContent=s};
const path = key => 'frames/'+key+'.png';
const two = n => String(n).padStart(2,'0');
function element(tag,text){
  const e=document.createElement(tag);
  if(text!==undefined)e.textContent=text;
  return e;
}
function photo(key,alt){
  const pic=element('img');pic.alt=alt;pic.src=path(key);
  return pic;
}
function initDivider(container,left,right){
  const input=container.querySelector('input');
  function show(){
    const amount=Number(input.value);
    container.style.setProperty('--pos',amount+'%');
    input.setAttribute('aria-valuetext',left+' '+amount+'%, '+right+' '+(100-amount)+'%');
  }
  input.setAttribute('aria-label',left+' on the left, '+right+' on the right');
  input.oninput=show;
  input.onchange=show;
  input.onkeydown=e=>{
    if(e.key==='Enter'){input.value=50;show()}
  };
  function drag(e){
    const r=container.getBoundingClientRect();
    input.value=Math.round(100*(e.clientX-r.left)/r.width);
    show();
  }
  input.onpointerdown=e=>{
    if(!e.isPrimary||e.button!==0)return;
    e.preventDefault();
    input.focus({preventScroll:true});
    input.setPointerCapture(e.pointerId);
    drag(e);
  };
  input.onpointermove=e=>{if(input.hasPointerCapture(e.pointerId))drag(e)};
  input.onpointerup=e=>{
    if(input.hasPointerCapture(e.pointerId)){
      drag(e);input.releasePointerCapture(e.pointerId);
    }
  };
  show();
}
let step=0,pair=3;
const track=id('track'),list=id('pairList'),viewer=id('viewer'),content=id('viewerContent');
function choose(which,n){
  Array.from(which.children).forEach((b,i)=>b.setAttribute('aria-pressed',i===n?'true':'false'));
}
function updateHash(value){
  if(location.hash===value)return;
  try{history.replaceState(null,'',value)}catch{/* local browsers can restrict file history */}
}
function scene(i,setURL=true){
  if(i<0||i>=stages.length)return;
  step=i;
  const [key,title,operation,check,height,triangles,target,link]=stages[i];
  choose(track,i);
  id('stageImage').src=path(key);id('stageImage').alt=title;
  write('stageCount','Stage '+two(i+1)+' / 12');
  write('stageTitle',title);write('operation',operation);write('check',check);
  write('height',height+' mm');write('triangles',triangles);
  write('prompt',prompts[Math.floor(i/3)]);
  write('related',link);
  id('related').href=target==='six'?'#six':'#compare-'+target;
  id('prev').disabled=i===0;id('next').disabled=i===stages.length-1;
  if(setURL)updateHash('#stage-'+two(i+1));
}
function selectPair(i,setURL=true){
  if(i<0||i>=pairs.length)return;
  pair=i;
  const [slug,label,a,b,first,last,title,body,watch]=pairs[i];
  choose(list,i);
  const board=id('board'),left=board.querySelector('.earlier'),right=board.querySelector('.later');
  left.alt=label+' — '+first;right.alt=label+' — '+last;
  left.src=path(a);right.src=path(b);
  board.classList.toggle('tall',['reference','exposure','moss'].includes(slug));
  board.querySelector('input').value=50;
  initDivider(board,first,last);
  write('labelBefore',first);write('labelAfter',last);
  write('pairCount','Comparison '+two(i+1)+' / 07');
  write('pairHeading',title);write('pairNote',body);write('pairWatch',watch);
  if(setURL)updateHash('#compare-'+slug);
}
function enlarge(title,body,note){
  write('viewerTitle',title);content.replaceChildren(body);
  if(note)content.append(element('p',note));
  viewer.showModal();viewer.scrollTop=0;
}
function openImage(key,title,caption){
  const img=photo(key,title);img.className='single';enlarge(title,img,caption);
}
function six(){
  const grid=element('div');grid.className='sixGrid';
  for(const [key,label] of angles){
    const f=element('figure');
    f.append(photo('views/'+key,label),element('figcaption',label));
    grid.append(f);
  }
  enlarge('Six views of v01',grid,'The front faces −Y. When you face the square window, the circle is on your right. Each view fits its own bounds.');
}
function wide(){
  const f=element('figure'),copy=id('board').cloneNode(true);
  copy.removeAttribute('id');
  const slider=copy.querySelector('input');
  slider.value=id('board').querySelector('input').value;
  slider.removeAttribute('aria-describedby');
  initDivider(copy,pairs[pair][4],pairs[pair][5]);
  const label=element('figcaption');label.append(element('span',pairs[pair][4]),element('span',pairs[pair][5]));
  f.append(copy,label);enlarge(pairs[pair][6],f,'Drag the divider, or use the arrow keys. Press Enter to centre the split.');
}
function syncLink(){
  const hash=location.hash.slice(1);
  if(/^stage-(0[1-9]|1[0-2])$/.test(hash)){
    scene(Number(hash.slice(6))-1,false);
    id('build').scrollIntoView({behavior:'instant'});
  }
  if(hash.startsWith('compare-')){
    const idx=pairs.findIndex(p=>'compare-'+p[0]===hash);
    if(idx!==-1){selectPair(idx,false);id('compare').scrollIntoView({behavior:'instant'})}
  }
}
stages.forEach(([key,title],i)=>{
  const btn=element('button');
  btn.type='button';btn.title=two(i+1)+' · '+title;btn.setAttribute('aria-label',btn.title);
  const t=element('img');t.alt='';t.loading='lazy';t.src=path(key);
  btn.append(t,element('span',two(i+1)));
  btn.onclick=()=>scene(i);track.append(btn);
});
pairs.forEach((p,i)=>{
  const btn=element('button',p[1]);btn.type='button';
  btn.onclick=()=>selectPair(i);list.append(btn);
});
for(const group of [track,list]){
  group.addEventListener('keydown',e=>{
    if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;
    const buttons=Array.from(group.children),now=buttons.indexOf(e.target);
    if(now<0)return;
    e.preventDefault();
    const i=e.key==='Home'?0:e.key==='End'?buttons.length-1:now+(e.key==='ArrowLeft'?-1:1);
    if(buttons[i]){buttons[i].focus({preventScroll:true});buttons[i].click()}
  });
}
id('source').onclick=()=>openImage('reference','The reference','One original image generated with OpenAI image generation. The roof spans about 49% of the visible height in projection. The model uses an assumed height of 1,500 mm.');
id('stepArt').onclick=()=>openImage(stages[step][0],two(step+1)+' · '+stages[step][1],stages[step][0]+'.blend · '+stages[step][5]+' triangles');
id('six').onclick=six;
id('related').onclick=e=>{
  if(stages[step][6]==='six'){e.preventDefault();six()}
  else if(location.hash===id('related').hash){e.preventDefault();syncLink()}
};
id('prev').onclick=()=>scene(step-1);
id('next').onclick=()=>scene(step+1);
id('enlargePair').onclick=wide;
id('reset').onclick=()=>{const r=id('board').querySelector('input');r.value=50;r.oninput()};
id('close').onclick=()=>viewer.close();
viewer.addEventListener('close',()=>content.replaceChildren());
viewer.addEventListener('click',e=>{
  const rect=viewer.getBoundingClientRect();
  if(e.target===viewer&&(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom))viewer.close();
});
for(const btn of document.querySelectorAll('[data-inspect]')){
  btn.onclick=()=>openImage(btn.dataset.inspect,btn.querySelector('img').alt,'Stage 12 · Evaluated studio model');
}
window.addEventListener('hashchange',syncLink);
initDivider(id('hero'),'Blockout','Studio master');
scene(0,false);selectPair(3,false);syncLink();
