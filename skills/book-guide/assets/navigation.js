/* Document motion is separate from vertical screen navigation. */
(() => {
  'use strict';
  const key='book-guide:document-motion';
  const root=document.documentElement;
  // 暗色 / 暖纸主题：与 deck 模板共用存储键 deck_theme，翻页前就设好，避免闪烁
  const THEME_KEY='deck_theme';
  function applyTheme(t){if(t==='warm')root.setAttribute('data-theme','warm');else root.removeAttribute('data-theme');const b=document.querySelector('.theme-toggle');if(b){b.textContent=t==='warm'?'☾':'☀';b.setAttribute('aria-pressed',String(t==='warm'));}}
  try{applyTheme(localStorage.getItem(THEME_KEY));}catch{}
  document.addEventListener('click',event=>{if(!event.target.closest('.theme-toggle'))return;const next=root.getAttribute('data-theme')==='warm'?'dark':'warm';applyTheme(next);try{localStorage.setItem(THEME_KEY,next);}catch{}});
  document.addEventListener('DOMContentLoaded',()=>{try{applyTheme(localStorage.getItem(THEME_KEY));}catch{}});
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  let pending=false, arrivalTimer;
  function read(){try{return JSON.parse(sessionStorage.getItem(key)||'null');}catch{return null;}}
  function arrive(direction){
    clearTimeout(arrivalTimer);
    delete root.dataset.pageDeparture;
    pending=false;
    if(reduced.matches)return;
    root.dataset.pageArrival=direction;
    arrivalTimer=setTimeout(()=>delete root.dataset.pageArrival,380);
  }
  function restore(){
    const record=read();
    try{sessionStorage.removeItem(key);}catch{}
    delete root.dataset.pageDeparture;pending=false;
    if(record && Date.now()-record.at<5000 && record.path===location.pathname)arrive(record.direction);
  }
  function leave(action,url,direction='forward'){
    if(pending)return;
    if(reduced.matches){action();return;}
    pending=true;
    try{sessionStorage.setItem(key,JSON.stringify({path:new URL(url,location.href).pathname,direction,at:Date.now()}));}catch{}
    root.dataset.pageDeparture=direction;
    setTimeout(action,180);
  }
  window.BookNavigation={
    go:(url,direction='forward')=>leave(()=>location.assign(url),url,direction),
    traverse:(delta,url)=>leave(()=>history.go(delta),url,delta<0?'back':'forward'),
    arrive
  };
  restore();
  addEventListener('pageshow',event=>{if(event.persisted)restore();});
  reduced.addEventListener('change',()=>{if(reduced.matches){delete root.dataset.pageArrival;delete root.dataset.pageDeparture;}});
})();
