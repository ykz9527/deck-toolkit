/* A screen-local narration player. It projects component state, never changes page history. */
(function(root){
  'use strict';
  function create(options) {
    const layer=document.createElement('div');layer.className='lecture-layer';layer.hidden=true;
    layer.innerHTML=`<svg class="lecture-spotlight" aria-hidden="true"><defs><mask id="lecture-cutouts"><rect class="lecture-mask-base" fill="white" width="100%" height="100%"/><g class="lecture-holes"></g></mask><marker id="lecture-directed-arrow" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" orient="auto" markerUnits="userSpaceOnUse"><path d="M1 1L11 6L1 11Z" style="fill:var(--accent-line)"/></marker></defs><rect class="lecture-dimmer" width="100%" height="100%" mask="url(#lecture-cutouts)"/><g class="lecture-rings"></g><g class="lecture-lines"></g></svg><section class="lecture-panel" role="dialog" aria-modal="false" aria-labelledby="lecture-heading" aria-describedby="lecture-text"><div class="lecture-heading"><h2 id="lecture-heading"></h2><span class="lecture-progress"></span><button class="lecture-exit">结束讲解</button></div><p id="lecture-text" aria-live="polite"></p><div class="lecture-actions"><button class="lecture-previous">上一步</button><button class="lecture-next">下一步</button><button class="lecture-skip" hidden>跳过实例</button><button class="lecture-evidence">查看依据</button></div></section>`;
    document.body.append(layer);
    const panel=layer.querySelector('.lecture-panel'),next=layer.querySelector('.lecture-next'),previous=layer.querySelector('.lecture-previous');
    const replay=document.createElement('button');replay.className='lecture-replay';replay.textContent='重新讲解';replay.hidden=true;
    document.querySelector('.topbar-row').insertBefore(replay,document.querySelector('.evidence-button'));
    let screen=null,index=0,elements=[],component=null,section=null,frame=0,returnFocus=null,active=false;
    const key=s=>`${options.key}:${s.id}`;
    function seen(s){try{return sessionStorage.getItem(key(s))==='seen';}catch{return false;}}
    function remember(s){try{sessionStorage.setItem(key(s),'seen');}catch{}}
    function svg(tag,attrs){const e=document.createElementNS('http://www.w3.org/2000/svg',tag);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,String(v)));return e;}
    function targets(){
      const rectangles=[],paths=[];
      elements.forEach(el=>{
        if(el instanceof SVGElement){
          const ps=el.tagName.toLowerCase()==='path'?[el]:[...el.querySelectorAll('path')];paths.push(...ps);
          el.querySelectorAll('.architecture-relation-label,.process-edge-label').forEach(label=>rectangles.push(label.getBoundingClientRect()));
        }else rectangles.push(el.getBoundingClientRect());
      });return {rectangles:rectangles.filter(r=>r.width&&r.height),paths};
    }
    function paint(ensure=false){
      if(!active)return;
      const content=section.querySelector('.screen-content'),cr=content.getBoundingClientRect();
      panel.style.left=`${cr.left+8}px`;panel.style.width=`${Math.max(320,cr.width-16)}px`;
      section.style.setProperty('--lecture-panel-height',`${panel.offsetHeight}px`);
      let {rectangles,paths}=targets();
      const floor=panel.getBoundingClientRect().top-16,ceiling=document.querySelector('.topbar').getBoundingClientRect().bottom+12;
      if(ensure&&rectangles.length){
        const top=Math.min(...rectangles.map(r=>r.top)),bottom=Math.max(...rectangles.map(r=>r.bottom));
        if(bottom>floor)content.scrollTop+=bottom-floor;
        if(top<ceiling&&bottom-top<floor-ceiling)content.scrollTop-=ceiling-top;
        ({rectangles,paths}=targets());
      }
      const holes=layer.querySelector('.lecture-holes'),rings=layer.querySelector('.lecture-rings'),lines=layer.querySelector('.lecture-lines');holes.replaceChildren();rings.replaceChildren();lines.replaceChildren();
      rectangles.forEach(r=>{
        const x=Math.max(4,r.left-5),y=Math.max(ceiling-8,r.top-5),right=Math.min(innerWidth-4,r.right+5),bottom=Math.min(floor+8,r.bottom+5);
        if(bottom<=y||right<=x)return;
        const shape={x,y,width:right-x,height:bottom-y,rx:8};holes.append(svg('rect',{...shape,fill:'black'}));rings.append(svg('rect',{...shape,fill:'none',style:'stroke:var(--accent-line)','stroke-width':2}));
      });
      paths.forEach(path=>{
        const matrix=path.getScreenCTM();if(!matrix)return;
        const attrs={d:path.getAttribute('d'),transform:`matrix(${matrix.a},${matrix.b},${matrix.c},${matrix.d},${matrix.e},${matrix.f})`,fill:'none',style:'stroke:var(--accent-line)','stroke-width':3,'vector-effect':'non-scaling-stroke'};
        if(path.hasAttribute('marker-end'))attrs['marker-end']='url(#lecture-directed-arrow)';
        const clone=svg('path',attrs);lines.append(clone);
      });
      layer.dataset.targets=String(elements.length);
    }
    function schedule(){cancelAnimationFrame(frame);frame=requestAnimationFrame(()=>paint());}
    function project(){
      if(!active)return;
      const step=screen.lecture.steps[index];
      component.inert=false;
      try{elements=options.project(component,screen.component,step);}catch(error){close();console.error(error);return;}
      component.inert=true;
      layer.querySelector('#lecture-heading').textContent=screen.nav;
      layer.querySelector('.lecture-progress').textContent=`第 ${index+1} 步，共 ${screen.lecture.steps.length} 步`;
      layer.querySelector('#lecture-text').innerHTML=options.text(step.text);
      layer.querySelector('.lecture-skip').hidden=step.view!=='example';
      previous.disabled=index===0;next.textContent=index===screen.lecture.steps.length-1?'完成讲解':'下一步';
      layer.dataset.step=String(index);layer.dataset.screen=screen.id;
      requestAnimationFrame(()=>paint(true));
    }
    function close(restoreFocus=true){
      if(!active)return;
      active=false;layer.hidden=true;component.inert=false;section.classList.remove('under-lecture');section.style.removeProperty('--lecture-panel-height');
      document.documentElement.classList.remove('lecture-open');section.querySelector('.screen-content').scrollTop=0;
      cancelAnimationFrame(frame);if(restoreFocus&&returnFocus?.isConnected)returnFocus.focus({preventScroll:true});
    }
    function start(s){
      if(!s?.lecture)return;
      close(false);screen=s;index=0;component=options.component(s);section=document.getElementById(s.id);returnFocus=document.activeElement;
      active=true;remember(s);section.classList.add('under-lecture');document.documentElement.classList.add('lecture-open');layer.hidden=false;
      section.querySelector('.screen-content').scrollTop=0;project();next.focus({preventScroll:true});
    }
    function enter(s){
      if(active&&screen?.id!==s?.id)close(false);
      screen=s;replay.hidden=!s?.lecture;
      if(s?.lecture&&!seen(s))start(s);
    }
    function advance(){if(!active)return;if(index===screen.lecture.steps.length-1)close();else{index++;project();}}
    function back(){if(active&&index>0){index--;project();}}
    replay.addEventListener('click',()=>start(screen));next.addEventListener('click',advance);previous.addEventListener('click',back);
    layer.querySelector('.lecture-exit').addEventListener('click',()=>close());
    layer.querySelector('.lecture-skip').addEventListener('click',()=>{component.inert=false;component.lectureView?.('abstract');close();});
    layer.querySelector('.lecture-evidence').addEventListener('click',()=>{const refs=screen.lecture.steps[index].claims;close(false);options.evidence(screen,refs);});
    document.addEventListener('keydown',event=>{
      if(!active||event.ctrlKey||event.metaKey||event.altKey)return;
      if(event.key==='Escape'){event.preventDefault();event.stopImmediatePropagation();close();}
      else if(['ArrowRight','ArrowDown','PageDown'].includes(event.key)){event.preventDefault();event.stopImmediatePropagation();advance();}
      else if(['ArrowLeft','ArrowUp','PageUp'].includes(event.key)){event.preventDefault();event.stopImmediatePropagation();back();}
    },true);
    document.addEventListener('transitionend',event=>{if(active&&event.target===section)paint(true);});
    document.addEventListener('scroll',schedule,true);window.addEventListener('resize',schedule);new ResizeObserver(schedule).observe(panel);
    return {get active(){return active;},enter,start,close,next:advance,previous:back};
  }
  root.BookLecture={create};
})(window);
