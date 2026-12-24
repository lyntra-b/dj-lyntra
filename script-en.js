'use strict';
const $ = s => document.querySelector(s);
const reel = $('.reel'), track = $('.rail'), tools = $('.rail-tools');
const all = $('#all-covers'), toggle = $('#rotate');
const allLabel=all.textContent, backLabel=all.dataset.backLabel || 'Back to slideshow';
const localeLabels={
  en:{pause:'Pause autoplay',play:'Play autoplay',count:'covers'},
  pt:{pause:'Pausar reprodução automática',play:'Iniciar reprodução automática',count:'capas'},
  es:{pause:'Pausar reproducción automática',play:'Iniciar reproducción automática',count:'portadas'}
};
const labels=localeLabels[document.documentElement.lang]||localeLabels.en;
const viewer = $('dialog[aria-labelledby="caption"]');
const photo = viewer.querySelector('img'), playLink = viewer.querySelector('.play-link');
const [back, forward] = viewer.querySelectorAll('.controls button');
const motion = matchMedia('(prefers-reduced-motion: reduce)');
const order = [...track.children];
let running = true, expanded = false, moving = false, timer, inView = true;
let group = [], index = 0, touchStart = null, blockClickUntil = 0;

function update(){
  const count = parseInt(getComputedStyle(reel).getPropertyValue('--count'),10);
  const pos = order.indexOf(track.firstElementChild) + 1;
  [...track.children].forEach((item,i)=>{item.inert = !expanded && i >= count});
  $('#position').textContent = expanded ? order.length+' '+labels.count : String(pos).padStart(2,'0')+' / '+order.length;
  $('.progress i').style.width = 100*pos/order.length+'%';
  toggle.setAttribute('aria-label',running ? labels.pause : labels.play);
  toggle.title = toggle.getAttribute('aria-label');
  toggle.querySelector('svg').innerHTML = running ? '<path d="M8 6v12m8-12v12"/>' : '<use href="#play"/>';
  schedule();
}
function schedule(){
  clearTimeout(timer);
  if(running && !expanded && !moving && inView && !document.hidden && !viewer.open &&
     !touchStart && !track.querySelector(':focus-visible')){
    timer = setTimeout(()=>advance(1),3000);
  }
}
async function advance(direction){
  if(expanded || moving)return;
  moving=true;
  clearTimeout(timer);
  const dx = track.children[1].getBoundingClientRect().left-track.children[0].getBoundingClientRect().left;
  if(direction<0)track.prepend(track.lastElementChild);
  const frames=[{transform:'translateX(0)'},{transform:'translateX(-'+dx+'px)'}];
  if(!motion.matches && track.animate){
    try{await track.animate(direction>0?frames:frames.reverse(),{duration:490,easing:'cubic-bezier(.2,.7,.25,1)'}).finished}catch{}
  }
  if(direction>0)track.append(track.firstElementChild);
  moving=false;
  update();
}
$('#prev').onclick=()=>advance(-1);
$('#next').onclick=()=>advance(1);
toggle.onclick=()=>{running=!running;update()};
all.onclick=()=>{
  if(moving)return;
  expanded=!expanded;
  reel.classList.toggle('expanded',expanded);
  all.setAttribute('aria-expanded',String(expanded));
  all.textContent=expanded?backLabel:allLabel;
  track.replaceChildren(...order);
  update();
};

window.addEventListener('resize',update);
document.addEventListener('visibilitychange',schedule);


track.addEventListener('focusin',schedule);
track.addEventListener('focusout',()=>queueMicrotask(schedule));
if('IntersectionObserver' in window){
  new IntersectionObserver(([entry])=>{inView=entry.isIntersecting;schedule()}).observe(track);
}
function swipe(area, action){
  area.addEventListener('touchstart',e=>{
    touchStart=e.touches.length===1?e.touches[0]:null;
    schedule();
  },{passive:true});
  area.addEventListener('touchend',e=>{
    if(touchStart && !e.touches.length){
      const dx=e.changedTouches[0].clientX-touchStart.clientX;
      const dy=e.changedTouches[0].clientY-touchStart.clientY;
      if(Math.abs(dx)>40 && Math.abs(dx)>Math.abs(dy)*1.35){
        blockClickUntil=performance.now()+400;
        action(dx>0?-1:1);
      }
    }
    touchStart=null;schedule();
  },{passive:true});
  area.addEventListener('touchcancel',()=>{touchStart=null;schedule()});
}
swipe(track,advance);
swipe(photo,d=>showImage(index+d));
function showImage(n){
  index=(n+group.length)%group.length;
  const a=group[index];
  const title=a.dataset.title||a.querySelector('img').alt;
  photo.src=viewer.querySelector('.full').href=a.href;
  photo.alt=title;
  $('#caption').textContent=title;
  back.hidden=forward.hidden=group.length===1;
  const link=a.parentElement.querySelector('.listen');
  playLink.hidden=!link;
  if(link){
    playLink.href=link.href;
    playLink.innerHTML=link.innerHTML;
    playLink.setAttribute('aria-label',link.getAttribute('aria-label'));
  }
}
document.addEventListener('click',e=>{
  if(performance.now()<blockClickUntil && e.target.closest('.rail, .viewer')){e.preventDefault();return}
  const a=e.target.closest('a.art');
  if(!a||a.hasAttribute('data-popular-link')||!viewer.showModal||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
  e.preventDefault();
  group=track.contains(a)?order.map(c=>c.querySelector('.art')).filter(a=>!a.hasAttribute('data-popular-link')):a.closest('.covers')?[...a.closest('.covers').querySelectorAll('.art')]:[a];
  showImage(group.indexOf(a));
  viewer.showModal();schedule();
});
back.onclick=()=>showImage(index-1);
forward.onclick=()=>showImage(index+1);
viewer.onkeydown=e=>{
  if(e.key==='ArrowLeft')back.click();
  if(e.key==='ArrowRight')forward.click();
};
for(const dlg of [viewer]){
  dlg.querySelector('.close').onclick=()=>dlg.close();
  dlg.onclick=e=>{if(e.target===dlg)dlg.close()};
  dlg.onclose=schedule;
}
tools.hidden=false;reel.classList.add('ready');
all.textContent=allLabel;
update();


// Local previews stay in this tab. The deployed catalogue is built from jackets/.
const seen = new Set(order.map(el=>decodeURIComponent(el.querySelector('img').src.split('/').pop())));
const validName=file=>typeof file==='string' && /^[^/\\]+\.(jpg|jpeg|webp|png|avif)$/i.test(file) && !seen.has(file);
function addCover(file,url){
    seen.add(file);
    const name=file.replace(/\.[^.]+$/,'').replaceAll('_',' ');
    const card=order[0].cloneNode(true);
    card.removeAttribute('id');
    const a=card.querySelector('.art'), cover=card.querySelector('img'), link=card.querySelector('.listen');
    a.removeAttribute('data-popular-link');
    a.style.removeProperty('cursor');
    card.removeAttribute('data-rank');
    a.href=cover.src=url;
    cover.removeAttribute("srcset");
    cover.removeAttribute("sizes");
    a.dataset.title=name;
    a.setAttribute('aria-label',name+' cover: enlarge');
    cover.alt='DJ LYNTRA “'+name+'” cover';
    const heading=card.querySelector('h3 a');
    heading.textContent=name;
    heading.href=link.href=$('#music .heading a').href;
    link.firstChild.nodeValue='Explore all releases ';
    link.setAttribute('aria-label',name+' — Explore all releases');

    track.append(card);order.push(card);
}
if(location.protocol==='file:'){
  $('#preview-tools').hidden=false;
  $('#choose').onclick=()=>$('#preview-files').click();
  $('#preview-files').onchange=async e=>{
    const files=Array.from(e.target.files);
    let added=0;
    for(const file of files){
      if(!validName(file.name))continue;
      const url=URL.createObjectURL(file);
      const image=new Image();
      image.src=url;
      try{await image.decode()}catch{URL.revokeObjectURL(url);continue}
      if(!validName(file.name)){URL.revokeObjectURL(url);continue}
      addCover(file.name,url);added++;
    }
    e.target.value='';
    $('#preview-result').textContent=added?added+' added (preview only)':'No new images';
    update();
  };
}else if(!track.hasAttribute('data-popular-ranking')){
  fetch('jackets.json',{cache:'no-cache'}).then(r=>r.ok?r.json():[]).then(names=>{
    if(!Array.isArray(names))return;
    for(const file of names)if(validName(file))addCover(file,'jackets/'+encodeURIComponent(file));
    update();
  }).catch(()=>{/* Keep all pre-rendered covers on static hosts without Jekyll. */});
}
