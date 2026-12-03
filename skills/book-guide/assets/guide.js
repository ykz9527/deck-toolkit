/* A data-driven, dependency-free runtime. Works with file:// and without network. */
(() => {
  'use strict';
  const data = JSON.parse(document.getElementById('guide-data').textContent);
  const references = data.references;
  const componentFocus = new Map();
  const contentScreens = (data.page.storylines || []).flatMap(story => story.screens);
  const screens = data.page.kind === 'home' ? [{id:'home', nav:'本页首页'}, ...contentScreens] : contentScreens;
  const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const plain = text => text.replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, (_, id, label) => label || references[id].label);
  const stored = (key, value) => {
    try {
      if (value !== undefined) sessionStorage.setItem(`book-guide:${data.guide}:${key}`, JSON.stringify(value));
      else return JSON.parse(sessionStorage.getItem(`book-guide:${data.guide}:${key}`) || 'null');
    } catch { return null; }
  };
  const href = target => `${target.page}.html${target.focus?`?focus=${encodeURIComponent(target.focus)}`:''}#${target.screen}`;
  const mentions = new Map(Object.entries(references).flatMap(([id,c]) => [c.label,...(c.mentions || [])].map(word => [word,id])));
  const regexEscape = text => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const mentionPattern = new RegExp([...mentions.keys()].sort((a,b)=>b.length-a.length).map(word => `${/^[A-Za-z0-9_]/.test(word)?'(?<![A-Za-z0-9_])':''}${regexEscape(word)}${/[A-Za-z0-9_]$/.test(word)?'(?![A-Za-z0-9_])':''}`).join('|')||'(?!)','g');  // 没有术语时永不匹配
  const termLink = (id,label) => {
    const r=references[id];
    const attributes=r.kind==='concept'?`data-concept="${esc(id)}" aria-describedby="concept-preview"`:`title="${r.kind==='component'?'部件':r.kind==='capability'?'能力':'参见'}：${esc(r.label)}"`;
    return `<a class="term" data-reference="${esc(id)}" data-reference-kind="${r.kind}" ${attributes} href="${href(r)}">${esc(label)}</a>`;
  };
  function autoTerms(text, seen = new Set()) { // 同一段文字里，一个术语只在第一次出现时链接
    let result = '', last = 0; mentionPattern.lastIndex = 0;
    for (const match of text.matchAll(mentionPattern)) {
      const id = mentions.get(match[0]); if (seen.has(id)) continue; seen.add(id);
      result += esc(text.slice(last,match.index)) + termLink(id,match[0]);
      last = match.index + match[0].length;
    }
    return result + esc(text.slice(last));
  }
  function rich(text) {
    const pattern = /\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g;
    let result = '', last = 0, seen = new Set();
    for (const match of text.matchAll(pattern)) {
      const c = references[match[1]]; seen.add(match[1]);
      result += autoTerms(text.slice(last, match.index), seen) + termLink(match[1], match[2] || c.label);
      last = match.index + match[0].length;
    }
    return result + autoTerms(text.slice(last), seen);
  }
  // 已退役组件（topology、flow、state-diagram、observation-map、concept-index）的函数体已删，空行保留以免场景证据引用的行号移动。





















































  function capabilityReferences(refs=[],owner='部件') {
    if(!refs.length)return '';
    return `<nav class="part-capabilities" aria-label="${esc(owner)}的关联能力">${refs.map(ref=>`<a data-page-link href="${href(ref.target)}">${esc(ref.label)}</a>`).join('')}</nav>`;
  }

  function architectureMap(el, c) {
    const lookup = new Map(c.nodes.map(node => [node.id,node]));
    const height = c.height || 400;
    const box = c.boundary_box || {x:200,y:0,width:800,height:height-25};
    const names = {event:'事件输入',read:'读取依赖',write:'结果写入',call:'调用依赖',lifecycle:'管理与装配'};
    const position = n => `left:${n.x/10}%;top:${n.y/height*100}%;width:${n.width/10}%;height:${n.height/height*100}%`;
    const marker = kind => `${el.dataset.id}-${kind}-arrow`;
    const edgeMarkup = (edge,i) => {
      const labelWidth = [...edge.label].reduce((width,char)=>width+(/[\x00-\x7f]/.test(char)?7:12),16);
      return `<g data-relation="${i}" data-relation-kind="${edge.kind}"><title>${esc(lookup.get(edge.from).label)} → ${esc(lookup.get(edge.to).label)}：${esc(edge.label)}</title><path class="relation-line" d="${esc(edge.path)}" marker-end="url(#${marker(edge.kind)})"/><g class="architecture-relation-label" transform="translate(${edge.x} ${edge.y})"><rect x="${-labelWidth/2}" y="-16" width="${labelWidth}" height="23" rx="5"/><text text-anchor="middle">${esc(edge.label)}</text></g></g>`;
    };
    el.innerHTML = `<div class="architecture-toolbar"><button class="architecture-reset" aria-pressed="true">显示全部部件</button><div class="architecture-legend">${[...new Set(c.relations.map(r=>r.kind))].map(kind=>`<span data-relation-kind="${kind}"><i></i>${names[kind]}</span>`).join('')}</div></div><div class="architecture-canvas" style="aspect-ratio:1000/${height}"><div class="architecture-boundary" style="${position(box)}"><strong>${esc(c.boundary)}</strong></div><svg class="architecture-edges" viewBox="0 0 1000 ${height}" role="img" aria-label="部件及有向关系"><defs>${Object.keys(names).map(kind=>`<marker id="${marker(kind)}" data-relation-kind="${kind}" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" markerUnits="userSpaceOnUse" orient="auto"><polygon points="1,1 11,6 1,11"/></marker>`).join('')}</defs>${c.relations.map(edgeMarkup).join('')}</svg>${c.nodes.map(node=>`<div class="architecture-part ${node.external?'external':''} ${node.layout==='band'?'part-band':''}" data-part="${esc(node.id)}" data-has-target="${Boolean(node.target)}" style="${position(node)}"><button class="part-select" aria-label="${esc(node.label)}" aria-pressed="false"><span class="part-title"><i class="part-glyph glyph-${esc(node.icon||'core')}" aria-hidden="true"></i><strong>${esc(node.label)}</strong></span><span class="part-detail">${esc(node.detail)}</span>${node.items?`<span class="part-contents">${node.items.map(item=>`<span>${esc(item)}</span>`).join('')}</span>`:''}</button>${node.target?`<a class="architecture-explore" data-page-link href="${href(node.target)}" aria-label="展开${esc(node.label)}部件">展开部件</a>`:''}${capabilityReferences(node.capabilities,node.label)}</div>`).join('')}</div>`;
    function focus(id) {
      if (id && !lookup.has(id)) return;
      const related = new Set([id]);
      c.relations.forEach(edge=>{if(edge.from===id || edge.to===id){related.add(edge.from);related.add(edge.to);}});
      el.querySelectorAll('[data-part]').forEach(part=>{
        part.querySelector('.part-select').setAttribute('aria-pressed',String(part.dataset.part===id));
        part.classList.toggle('selected',part.dataset.part===id);
        part.classList.toggle('dimmed',Boolean(id) && !related.has(part.dataset.part));
        part.classList.toggle('related',Boolean(id) && related.has(part.dataset.part));
      });
      el.querySelectorAll('[data-relation]').forEach(group=>{
        const edge=c.relations[Number(group.dataset.relation)];
        const active=edge.from===id || edge.to===id;
        group.classList.toggle('highlighted',active);
        group.classList.toggle('dimmed',Boolean(id) && !active);
      });
      el.querySelector('.architecture-reset').setAttribute('aria-pressed',String(!id));
      stored(`${data.page.id}:${el.dataset.id}:part`,id);
    }
    el.querySelectorAll('.part-select').forEach(button=>button.addEventListener('click',()=>focus(button.getAttribute('aria-pressed')==='true'?null:button.closest('[data-part]').dataset.part)));
    el.querySelector('.architecture-reset').addEventListener('click',()=>focus(null));
    el.lectureState=()=>focus(null);
    componentFocus.set(el.dataset.id,focus);
    const saved = new URLSearchParams(location.search).get('focus') || stored(`${data.page.id}:${el.dataset.id}:part`);
    focus(lookup.has(saved) ? saved : null);
  }


  function leaseHandoff(el,c) {
    let active = Number(stored(`${data.page.id}:${el.dataset.id}:holder`))===1?1:0;
    el.innerHTML = `<div class="lease-board"><div class="lease-resource"><span>${esc(c.resource)}</span><strong></strong></div><div class="lease-wires"><i></i><i></i></div><div class="lease-instances">${c.instances.map((name,i)=>`<div class="lease-instance" data-instance="${i}"><div class="instance-heading"><i aria-hidden="true"></i><h3>${esc(name)}</h3></div><dl><div><dt>${esc(c.grantLabel||'执行资格')}</dt><dd class="lease-status"></dd></div><div><dt>${esc(c.workLabel||'独占工作')}</dt><dd class="work-status"></dd></div></dl></div>`).join('')}</div><div class="lease-controls"><button class="transfer-lease">交接${esc(c.grantLabel||'执行资格')}</button><span role="status"></span></div></div>`;
    function update(){
      el.querySelector('.lease-resource strong').textContent=c.instances[active];
      el.querySelectorAll('.lease-instance').forEach((card,i)=>{card.classList.toggle('is-holder',i===active);card.querySelector('.lease-status').textContent=i===active?'持有':'未持有';card.querySelector('.work-status').textContent=(c.workStates||['正在执行','未执行'])[i===active?0:1];});
      el.querySelectorAll('.lease-wires i').forEach((wire,i)=>wire.classList.toggle('is-holder',i===active));
      el.querySelector('[role=status]').textContent=`${c.instances[active]} ${c.workStatus||'执行工作'}`;
      stored(`${data.page.id}:${el.dataset.id}:holder`,active);
    }
    el.lectureState=s=>{active=s.holder;update();};
    el.querySelector('.transfer-lease').addEventListener('click',()=>{active=1-active;update();});update();
  }












  function pageMap(el,c) {
    const nodes = data.pages.filter(p=>p.id!==data.page.id).map(p=>({...p,children:[]}));
    const byId = new Map(nodes.map(p=>[p.id,p]));
    nodes.forEach(p=>{if(byId.has(p.parent))byId.get(p.parent).children.push(p);});
    let row=0; const depthGap=230, rowGap=92, width=200, height=76;
    function layout(p,depth){p.x=depth*depthGap+20;if(p.children.length){p.children.forEach(child=>layout(child,depth+1));p.y=(p.children[0].y+p.children.at(-1).y)/2;}else{p.y=row++*rowGap+22;}}
    layout(byId.get('index'),0);
    const mapWidth=Math.max(...nodes.map(p=>p.x))+width+20, mapHeight=Math.max(...nodes.map(p=>p.y))+height+22;
    el.innerHTML=`<div class="page-map-tools"><div class="page-map-key"><button data-map-fit>适合窗口</button><span class="map-key-line">主线前后页</span><span class="map-key-out">链出</span><span class="map-key-in">链入</span><output class="map-focus-note"></output></div><div><span class="map-fit-note"></span><button data-map-zoom="out" aria-label="缩小纵览">−</button><output></output><button data-map-zoom="in" aria-label="放大纵览">＋</button></div></div><div class="page-map-viewport"><div class="page-map-space"><div class="page-map-canvas" style="width:${mapWidth}px;height:${mapHeight}px"><svg viewBox="0 0 ${mapWidth} ${mapHeight}" aria-hidden="true">${nodes.filter(p=>byId.has(p.parent)).map(p=>{const parent=byId.get(p.parent),x1=parent.x+width,y1=parent.y+height/2,x2=p.x,y2=p.y+height/2,m=(x1+x2)/2;return `<path d="M${x1} ${y1} C${m} ${y1},${m} ${y2},${x2} ${y2}"/>`;}).join('')}</svg><svg class="page-map-links" viewBox="0 0 ${mapWidth} ${mapHeight}" aria-hidden="true"><defs>${['line','out','in'].map(k=>`<marker id="map-arrow-${k}" class="map-arrow-${k}" viewBox="0 0 10 10" markerWidth="9" markerHeight="9" refX="9" refY="5" orient="auto"><path d="M1 1 9 5 1 9z"/></marker>`).join('')}</defs><g></g></svg>${nodes.map(p=>`<a class="page-map-node ${p.id==='index'?'map-root':''}" data-page-link data-map-page="${esc(p.id)}" href="${href({page:p.id,screen:p.first})}" title="${esc(p.summary||p.title)}" style="left:${p.x}px;top:${p.y}px;width:${width}px;height:${height}px"><strong>${esc(p.title)}</strong>${p.summary&&p.summary!==p.title?`<small>${esc(p.summary)}</small>`:''}</a>`).join('')}</div></div></div>`;
    const view=mapView(el,()=>[mapWidth,mapHeight],()=>nodes.map(p=>[p.x,p.y,width,height,p.id==='index'?'mini-root':'']));
    requestAnimationFrame(()=>{view.fit(false);const root=byId.get('index');view.viewport.scrollTop=(root.y+height/2)*view.scale-view.viewport.clientHeight/2;});mapFocus(el,byId,width,height); // 初始让根页停在视口中间
  }


  function mindMap(el) { // 知识导图：术语、主题和句子组成的树（实线），加上带说明的横向关系（虚线）；节点可展开收起，悬停一个节点只亮出它的关系
    const mind=data.mindMap||{nodes:[],links:[]},nodes=mind.nodes.map(n=>({...n,children:[]})),byId=new Map(nodes.map(n=>[n.id,n]));
    nodes.forEach(n=>{if(byId.has(n.parent))byId.get(n.parent).children.push(n);});
    const root=nodes.find(n=>!n.parent);if(!root)return;
    const sentence=n=>n.kind==='sentence',boxW=140,boxH=34,textW=340,depthGap=boxW+44,gap=10;
    const W=n=>sentence(n)?textW:boxW,H=n=>sentence(n)?(n.h||boxH):boxH;
    const depthOf=n=>n.parent&&byId.has(n.parent)?depthOf(byId.get(n.parent))+1:0,hidden=n=>n.children.reduce((s,c)=>s+1+hidden(c),0);
    nodes.forEach(n=>{n.depth=depthOf(n);});
    // 初始展开：只数术语和主题节点，在约 28 个以内尽量多展开几整层；展开的节点连同它下面的句子一起显示
    const terms=nodes.filter(n=>!sentence(n));let shown=0;
    for(let d=0;d<=Math.max(...terms.map(n=>n.depth));d++){if(d>0&&terms.filter(n=>n.depth<=d).length>28)break;shown=d;}
    let open=new Set(nodes.filter(n=>n.children.length&&n.depth<shown).map(n=>n.id));
    const links=(mind.links||[]).filter(l=>byId.has(l.from)&&byId.has(l.to));
    el.innerHTML=`<div class="page-map-tools"><div class="page-map-key"><button data-map-fit>适合窗口</button><button data-mind-all="open">全部展开</button><button data-mind-all="close">全部收起</button><span class="map-key-tree">包含</span><span class="map-key-rel">有关联，悬停节点查看</span><output class="map-focus-note"></output></div><div><span class="map-fit-note"></span><button data-map-zoom="out" aria-label="缩小导图">−</button><output></output><button data-map-zoom="in" aria-label="放大导图">＋</button></div></div><div class="page-map-viewport"><div class="page-map-space"><div class="page-map-canvas"></div></div></div><ul class="mind-relations" hidden></ul><div class="mind-measure" aria-hidden="true"></div>`;
    const viewport=el.querySelector('.page-map-viewport'),space=el.querySelector('.page-map-space'),canvas=el.querySelector('.page-map-canvas'),note=el.querySelector('.map-focus-note'),panel=el.querySelector('.mind-relations'),measurer=el.querySelector('.mind-measure');
    const sentenceBody=n=>`${n.tag?`<em>${esc(n.tag)}</em>`:''}${esc(n.label)}`;
    function measure(){ // 句子节点按实际排版量高度，字体加载完再量一次
      const list=nodes.filter(sentence);measurer.innerHTML=list.map(n=>`<span class="page-map-node mind-node mind-sentence" style="width:${textW}px">${sentenceBody(n)}</span>`).join('');
      [...measurer.children].forEach((x,i)=>{list[i].h=Math.ceil(x.getBoundingClientRect().height)+2;});measurer.innerHTML='';
    }
    let mapWidth=0,mapHeight=0,shownList=[],shownIds=new Set(),relCount=new Map(); // relCount：当前可见节点各有几条关系线，有的在角上标一个小点
    const view=mapView(el,()=>[mapWidth,mapHeight],()=>shownList.map(n=>[n.x,n.y,W(n),H(n),n===root?'mini-root':sentence(n)?'mini-text':'']));
    const visible=id=>{let n=byId.get(id);while(n&&!shownIds.has(n.id))n=byId.get(n.parent);return n;}; // 收起时，关系线落到最近的可见上级
    const curve=(a,b)=>{const ay=a.y+H(a)/2,by=b.y+H(b)/2;let x1,x2,c1,c2;if(Math.abs(a.x-b.x)<1){x1=a.x+W(a);x2=b.x+W(b);const bend=40+Math.min(160,Math.abs(ay-by)/5);c1=x1+bend;c2=x2+bend;}else{const fwd=b.x>a.x;x1=fwd?a.x+W(a):a.x;x2=fwd?b.x:b.x+W(b);c1=c2=(x1+x2)/2;}return `M${x1} ${ay} C${c1} ${ay},${c2} ${by},${x2} ${by}`;};
    const node=n=>{const style=`left:${n.x}px;top:${n.y}px;width:${W(n)}px;height:${H(n)}px`;if(sentence(n))return `<span class="page-map-node mind-node mind-sentence" data-mind="${esc(n.id)}" style="${style}">${sentenceBody(n)}</span>`;const r=n.concept&&data.references[n.concept],cls=`page-map-node mind-node ${n===root?'map-root':''} ${r?'':'mind-topic'} ${relCount.get(n.id)?'mind-has-rel':''}`;return r?`<a class="${cls}" data-page-link data-mind="${esc(n.id)}" href="${href(r)}" style="${style}"><strong>${esc(n.label)}</strong></a>`:`<span class="${cls}" data-mind="${esc(n.id)}" tabindex="0" style="${style}"><strong>${esc(n.label)}</strong></span>`;};
    const toggle=n=>{const on=open.has(n.id);return `<button class="mind-toggle" data-mind-toggle="${esc(n.id)}" aria-expanded="${on}" aria-label="${on?'收起':'展开'}「${esc(n.label)}」" style="left:${n.x+W(n)-4}px;top:${n.y+H(n)/2}px">${on?'−':`+${hidden(n)}`}</button>`;};
    function render(){
      let cursor=20;const list=[];
      (function lay(n,d){list.push(n);n.x=d*depthGap+20;const kids=open.has(n.id)?n.children:[];if(kids.length){kids.forEach(c=>lay(c,d+1));const mid=(kids[0].y+H(kids[0])/2+kids.at(-1).y+H(kids.at(-1))/2)/2;n.y=mid-H(n)/2;}else{n.y=cursor;cursor+=H(n)+gap;}})(root,0);
      shownList=list;shownIds=new Set(list.map(n=>n.id));
      mapWidth=Math.max(...list.map(n=>n.x+W(n)))+48;mapHeight=Math.max(...list.map(n=>n.y+H(n)))+20;
      const drawn=new Set();relCount=new Map();const lines=links.map(l=>{const a=visible(l.from),b=visible(l.to),key=`${a.id}>${b.id}`;if(a===b||drawn.has(key))return '';drawn.add(key);[a.id,b.id].forEach(id=>relCount.set(id,(relCount.get(id)||0)+1));const folded=a.id!==l.from||b.id!==l.to;return `<g class="map-link-out mind-link ${folded?'mind-link-folded':''}" data-a="${esc(a.id)}" data-b="${esc(b.id)}"><path d="${curve(a,b)}" marker-end="url(#mind-arrow)"/></g>`;}).join('');
      canvas.style.width=`${mapWidth}px`;canvas.style.height=`${mapHeight}px`;
      canvas.innerHTML=`<svg viewBox="0 0 ${mapWidth} ${mapHeight}" aria-hidden="true">${list.filter(n=>n!==root).map(n=>{const p=byId.get(n.parent),x1=p.x+W(p),y1=p.y+H(p)/2,x2=n.x,y2=n.y+H(n)/2,m=(x1+x2)/2;return `<path d="M${x1} ${y1} C${m} ${y1},${m} ${y2},${x2} ${y2}"/>`;}).join('')}</svg><svg class="page-map-links mind-links" viewBox="0 0 ${mapWidth} ${mapHeight}" aria-hidden="true"><defs><marker id="mind-arrow" class="map-arrow-out" viewBox="0 0 10 10" markerWidth="9" markerHeight="9" refX="9" refY="5" orient="auto"><path d="M1 1 9 5 1 9z"/></marker></defs>${lines}</svg>${list.map(node).join('')}${list.filter(n=>n.children.length).map(toggle).join('')}`;
      view.zoom(view.scale);
      canvas.querySelectorAll('.mind-node').forEach(x=>{x.addEventListener('mouseenter',()=>show(x.dataset.mind));x.addEventListener('mouseleave',clear);x.addEventListener('focus',()=>show(x.dataset.mind));x.addEventListener('blur',clear);});
      canvas.querySelectorAll('[data-mind-toggle]').forEach(b=>b.addEventListener('click',()=>flip(b.dataset.mindToggle)));
    }
    function keepPlace(id,change){const at=()=>canvas.querySelector(`[data-mind="${CSS.escape(id)}"]`)?.getBoundingClientRect(),before=at();change();render();const after=at();if(before&&after){viewport.scrollLeft+=after.left-before.left;viewport.scrollTop+=after.top-before.top;}} // 展开收起时，被点的节点在屏幕上留在原处（横竖都不动）
    function flip(id){keepPlace(id,()=>{open.has(id)?open.delete(id):open.add(id);});canvas.querySelector(`[data-mind-toggle="${CSS.escape(id)}"]`)?.focus();}
    function show(id){const n=byId.get(id);if(!n)return;const rel=new Set(),mine=links.filter(l=>{const a=visible(l.from),b=visible(l.to);return a!==b&&(a.id===id||b.id===id);});canvas.querySelectorAll('.mind-link').forEach(g=>{const on=g.dataset.a===id||g.dataset.b===id;g.classList.toggle('mind-link-on',on);if(on)rel.add(g.dataset.a===id?g.dataset.b:g.dataset.a);});canvas.classList.add('map-focusing');canvas.querySelectorAll('.mind-node').forEach(x=>{x.classList.toggle('map-focus',x.dataset.mind===id);x.classList.toggle('map-related',rel.has(x.dataset.mind)||x.dataset.mind===n.parent||n.children.some(c=>c.id===x.dataset.mind));});note.textContent=`${sentence(n)?byId.get(n.parent).label:n.label}：关联 ${mine.length} 条`;panel.innerHTML=mine.map(l=>`<li><b>${esc(byId.get(l.from).label)}</b> → <b>${esc(byId.get(l.to).label)}</b><span>${esc(l.label)}</span></li>`).join('');panel.hidden=!mine.length;} // 关系说明列在角落的面板里，不画在图上，免得压住节点；收起的节点把里面术语的关系也列出来
    function clear(){canvas.classList.remove('map-focusing');note.textContent='';panel.hidden=true;canvas.querySelectorAll('.mind-link-on,.map-focus,.map-related').forEach(x=>x.classList.remove('mind-link-on','map-focus','map-related'));}
    el.querySelectorAll('[data-mind-all]').forEach(b=>b.addEventListener('click',()=>keepPlace(root.id,()=>{open=b.dataset.mindAll==='open'?new Set(nodes.filter(n=>n.children.length).map(n=>n.id)):new Set([root.id]);})));
    canvas.addEventListener('mouseleave',clear);
    measure();render();
    requestAnimationFrame(()=>{view.fit(false);viewport.scrollTop=(root.y+H(root)/2)*view.scale-viewport.clientHeight/2;}); // 初始让根节点停在视口中间
    document.fonts?.ready.then(()=>keepPlace(root.id,measure));
  }

  const READABLE=.7; // 「适合窗口」最多缩到这里，再小字就看不清了；放不下的部分用缩略图找
  function mapView(el,size,shapes){ // 讲解纵览和知识导图共用：缩放时视口中心不动、适合窗口、拖动平移、右下角缩略图
    const viewport=el.querySelector('.page-map-viewport'),space=el.querySelector('.page-map-space'),canvas=el.querySelector('.page-map-canvas'),out=el.querySelector('.page-map-tools output:not(.map-focus-note)'),fitNote=el.querySelector('.map-fit-note');
    const mini=miniMap(el,viewport,space,()=>{const [w,h]=size();return {w,h,scale:view.scale,shapes:shapes()};});
    const view={scale:1,viewport,
      zoom(value){view.scale=Math.max(.25,Math.min(1.4,value));const [w,h]=size();canvas.style.transform=`scale(${view.scale})`;space.style.width=`${w*view.scale}px`;space.style.height=`${h*view.scale}px`;out.textContent=`${Math.round(view.scale*100)}%`;fitNote.textContent='';mini.draw();},
      fit(whole=true){ // 整张图放得下就放下；放不下时不缩到看不清，只按宽度铺满，并说明为什么没全放下
        const [w,h]=size(),[rw,rh]=room(viewport),byWidth=(rw-8)/w,best=Math.min(1,byWidth,whole?(rh-8)/h:1),tight=best<READABLE;
        view.zoom(tight?Math.min(1,Math.max(READABLE,byWidth)):best);
        if(tight&&whole)fitNote.textContent=`整张图放不下，缩到 ${Math.round(view.scale*100)}% 为止；点右下角缩略图跳到别处`;
      }};
    el.querySelector('[data-map-fit]').addEventListener('click',()=>keepCenter(viewport,space,()=>view.fit()));
    el.querySelectorAll('[data-map-zoom]').forEach(b=>b.addEventListener('click',()=>keepCenter(viewport,space,()=>view.zoom(view.scale+(b.dataset.mapZoom==='in'?.1:-.1)))));
    dragPan(viewport);
    return view;
  }
  function viewCenter(viewport){const v=viewport.getBoundingClientRect();return [v.left+viewport.clientLeft+viewport.clientWidth/2,v.top+viewport.clientTop+viewport.clientHeight/2];}
  function keepCenter(viewport,space,change){ // 缩放前后，视口中心对着的那一点留在原处
    const [cx,cy]=viewCenter(viewport),a=space.getBoundingClientRect(),fx=(cx-a.left)/a.width,fy=(cy-a.top)/a.height;
    change();const b=space.getBoundingClientRect();viewport.scrollLeft+=b.left+fx*b.width-cx;viewport.scrollTop+=b.top+fy*b.height-cy;
  }
  function miniMap(el,viewport,space,get){ // 缩略图：整张图的轮廓加一个当前视口框；点或拖缩略图跳到那里；整张图都在视口里时不显示
    const box=document.createElement('div');box.className='map-mini';box.setAttribute('aria-hidden','true');box.hidden=true;el.append(box);
    let m=null,k=1,drag=false;
    function draw(){
      m=get();if(!m.w||!m.h)return;
      k=Math.min(220/m.w,Math.max(120,Math.min(320,viewport.clientHeight*.5))/m.h);
      box.style.width=`${Math.round(m.w*k)}px`;box.style.height=`${Math.round(m.h*k)}px`;
      box.innerHTML=`<svg viewBox="0 0 ${m.w} ${m.h}" preserveAspectRatio="none">${m.shapes.map(([x,y,w,h,c])=>`<rect class="${c}" x="${x}" y="${y}" width="${w}" height="${h}"/>`).join('')}<rect class="map-mini-view"/></svg>`;
      place();
    }
    function place(){
      if(!m||!m.w)return;
      const v=viewport.getBoundingClientRect(),s=space.getBoundingClientRect(),x=(v.left+viewport.clientLeft-s.left)/m.scale,y=(v.top+viewport.clientTop-s.top)/m.scale,w=viewport.clientWidth/m.scale,h=viewport.clientHeight/m.scale;
      const all=x<=1&&y<=1&&x+w>=m.w-1&&y+h>=m.h-1;box.hidden=all;el.style.setProperty('--mini-h',`${box.offsetHeight}px`);
      const r=box.querySelector('.map-mini-view'),x0=Math.max(0,x),y0=Math.max(0,y);
      r.setAttribute('x',x0);r.setAttribute('y',y0);r.setAttribute('width',Math.max(0,Math.min(m.w,x+w)-x0));r.setAttribute('height',Math.max(0,Math.min(m.h,y+h)-y0));
    }
    function go(e){const r=box.querySelector('svg').getBoundingClientRect(),mx=(e.clientX-r.left)/k,my=(e.clientY-r.top)/k,s=space.getBoundingClientRect(),[cx,cy]=viewCenter(viewport);viewport.scrollLeft+=s.left+mx*m.scale-cx;viewport.scrollTop+=s.top+my*m.scale-cy;}
    box.addEventListener('pointerdown',e=>{if(e.button!==0)return;drag=true;box.setPointerCapture(e.pointerId);go(e);e.preventDefault();});
    box.addEventListener('pointermove',e=>{if(drag)go(e);});
    box.addEventListener('pointerup',()=>{drag=false;});box.addEventListener('pointercancel',()=>{drag=false;});
    viewport.addEventListener('scroll',place,{passive:true});
    new ResizeObserver(()=>{if(m)draw();}).observe(viewport);
    return {draw,place};
  }
  function room(viewport){const cs=getComputedStyle(viewport);return [viewport.clientWidth-parseFloat(cs.paddingLeft)-parseFloat(cs.paddingRight),viewport.clientHeight-parseFloat(cs.paddingTop)-parseFloat(cs.paddingBottom)];} // 视口里真正能放图的宽高（扣掉内边距）
  function dragPan(viewport){ // 两张图都铺满窗口、不显示滚动条：鼠标按住空白处拖动平移；节点、按钮照常点击，触屏用原生滚动
    let start=null;const end=()=>{start=null;viewport.classList.remove('map-panning');};
    viewport.addEventListener('pointerdown',e=>{if(e.pointerType!=='mouse'||e.button!==0||e.target.closest('a,button,.page-map-node'))return;start={x:e.clientX,y:e.clientY,l:viewport.scrollLeft,t:viewport.scrollTop};viewport.setPointerCapture(e.pointerId);viewport.classList.add('map-panning');});
    viewport.addEventListener('pointermove',e=>{if(!start)return;viewport.scrollLeft=start.l-(e.clientX-start.x);viewport.scrollTop=start.t-(e.clientY-start.y);});
    viewport.addEventListener('pointerup',end);viewport.addEventListener('pointercancel',end);
  }
  function mapFocus(el,byId,width,height){ // 讲解纵览：悬停或聚焦一页，画出它的主线前后页、链出与链入，其余页变淡
    const layer=el.querySelector('.page-map-links g'),canvas=el.querySelector('.page-map-canvas'),note=el.querySelector('.map-focus-note'),line=data.mainline.pages||[],incoming=new Map();
    byId.forEach(p=>Object.entries(p.links||{}).forEach(([t,n])=>{if(!incoming.has(t))incoming.set(t,{});incoming.get(t)[p.id]=n;}));
    function curve(a,b){
      const ay=a.y+height/2,by=b.y+height/2;let x1,x2,c1,c2;
      if(Math.abs(a.x-b.x)<1){x1=x2=a.x+width;const bend=50+Math.min(170,Math.abs(ay-by)/5);c1=x1+bend;c2=x2+bend;}
      else{const fwd=b.x>a.x;x1=fwd?a.x+width:a.x;x2=fwd?b.x:b.x+width;c1=c2=(x1+x2)/2;}
      return {d:`M${x1} ${ay} C${c1} ${ay},${c2} ${by},${x2} ${by}`,mx:(x1+3*c1+3*c2+x2)/8,my:(ay+by)/2};
    }
    function show(id){
      const p=byId.get(id);if(!p)return;
      const edges=[],rel=new Map(),k=line.indexOf(id),add=(from,to,kind,n)=>{if(byId.has(from)&&byId.has(to)){edges.push({from,to,kind,n});const other=from===id?to:from;if(!rel.has(other))rel.set(other,kind);}};
      if(k>0)add(line[k-1],id,'line');if(k>=0&&k<line.length-1)add(id,line[k+1],'line');
      Object.entries(p.links||{}).forEach(([t,n])=>add(id,t,'out',n));
      Object.entries(incoming.get(id)||{}).forEach(([f,n])=>add(f,id,'in',n));
      layer.innerHTML=edges.map(e=>{const c=curve(byId.get(e.from),byId.get(e.to)),label=e.kind==='line'?'主线':e.kind==='out'?'链出':'链入';return `<g class="map-link-${e.kind}"><title>${esc(byId.get(e.from).title)} → ${esc(byId.get(e.to).title)}：${label}${e.n?` ${e.n} 处`:''}</title><path d="${c.d}" marker-end="url(#map-arrow-${e.kind})"/>${e.n>1?`<text x="${c.mx}" y="${c.my-7}" text-anchor="middle">${e.n}</text>`:''}</g>`;}).join('');
      canvas.classList.add('map-focusing');
      el.querySelectorAll('.page-map-node').forEach(n=>{n.classList.toggle('map-focus',n.dataset.mapPage===id);n.classList.toggle('map-related',rel.has(n.dataset.mapPage));});
      const count=kind=>[...rel.values()].filter(v=>v===kind).length;
      note.textContent=`${p.title}：主线前后 ${count('line')} 页 · 链出 ${Object.keys(p.links||{}).filter(t=>byId.has(t)).length} 页 · 链入 ${Object.keys(incoming.get(id)||{}).filter(f=>byId.has(f)).length} 页`;
    }
    function clear(){layer.innerHTML='';note.textContent='';canvas.classList.remove('map-focusing');el.querySelectorAll('.map-focus,.map-related').forEach(n=>n.classList.remove('map-focus','map-related'));}
    el.querySelectorAll('.page-map-node').forEach(n=>{n.addEventListener('mouseenter',()=>show(n.dataset.mapPage));n.addEventListener('focus',()=>show(n.dataset.mapPage));n.addEventListener('blur',clear);});
    canvas.addEventListener('mouseleave',clear);
  }

  function treeMarkup(node, depth = 0, compact = false) {
    const children = node.children || [];
    if (!children.length) return `<div class="contained-leaf" data-tree-label="${esc(node.label)}"><span class="container-symbol" aria-hidden="true">▣</span><span class="contained-label">${esc(node.label)}</span></div>`;
    return `<details class="containment-box depth-${Math.min(depth,2)}" data-tree-label="${esc(node.label)}" open><summary>${esc(node.label)}</summary><div class="contained-children">${children.map(child => treeMarkup(child,depth+1,compact)).join('')}</div></details>`;
  }
  function diagramMarkup(c, state, compact = false) {
    if (c.type === 'containment') return treeMarkup(state.tree,0,compact);
    if (c.type === 'condition-matrix') {
      return `<table class="condition-table"><caption>${esc(state.subject)}</caption><thead><tr><th>条件</th><th>判断</th><th>说明</th></tr></thead><tbody>${state.checks.map(check=>`<tr><th scope="row">${esc(check.label)}</th><td class="${check.passed===null?'pending':check.passed?'passed':'failed'}">${verdictText(c,check)}</td><td>${esc(check.detail)}</td></tr>`).join('')}</tbody></table>`;
    }
    return '';
  }
  function verdictText(c, x) { // 判定词默认「通过 / 未通过 / 待检查」，规则类矩阵可用 verdicts 换成「适用 / 不适用」等
    const v = c.verdicts || {};
    return x.passed === null ? (v.unknown || '待检查') : x.passed ? `✓ ${v.yes || '通过'}` : `× ${v.no || '未通过'}`;
  }
  function conditionGrid(c) { // 行是检查项，列是状态，一张表看全；格子保留色调与说明
    const verdict = x => verdictText(c, x);
    const tone = x => x.passed === null ? 'pending' : x.passed ? 'passed' : 'failed';
    const subjects = [...new Set(c.states.map(s => s.subject))];
    const notes = s => subjects.length > 1 && s.subject !== s.label ? s.subject : ''; // grid 列头只放 label；各列检查对象不同时补上 subject
    return `<table class="condition-table condition-grid">${subjects.length === 1 ? `<caption>${esc(subjects[0])}</caption>` : ''}<thead><tr><th scope="col">条件</th>${c.states.map((s, j) => `<th scope="col" data-col="${j}"><strong>${esc(s.label)}</strong>${notes(s) ? `<small>${esc(notes(s))}</small>` : ''}</th>`).join('')}</tr></thead><tbody>${c.states[0].checks.map((check, i) => `<tr><th scope="row">${esc(check.label)}</th>${c.states.map((s, j) => `<td class="${tone(s.checks[i])}" data-col="${j}"><b>${verdict(s.checks[i])}</b><span>${esc(s.checks[i].detail)}</span></td>`).join('')}</tr>`).join('')}</tbody></table>`;
  }
  function relationScene(el,c) {
    if(c.layout==='grid'){
      el.innerHTML=`<div class="relation-scene condition-grid-scene">${conditionGrid(c)}</div>`;
      return;
    }
    let current = Math.min(c.states.length-1,Math.max(0,Number(stored(`${data.page.id}:${el.dataset.id}:step`))||0));
    el.innerHTML = `${c.states.length>1?`<div class="state-controls"><div class="segmented" role="group" aria-label="切换条件">${c.states.map((s,i)=>`<button data-state="${i}">${esc(s.label)}</button>`).join('')}</div></div>`:''}<div class="relation-scene"><h3 class="relation-caption" aria-live="polite"></h3><div class="relation-diagram"></div></div>`;
    function update() {
      const state=c.states[current];
      el.querySelectorAll('[data-state]').forEach(button=>button.setAttribute('aria-pressed',String(Number(button.dataset.state)===current)));
      el.querySelector('.relation-diagram').innerHTML=diagramMarkup(c,state);
      el.querySelector('.relation-caption').textContent=state.title;
      stored(`${data.page.id}:${el.dataset.id}:step`,current);
    }
    el.lectureState=s=>{current=s.index;update();};
    el.addEventListener('click',event=>{const button=event.target.closest('[data-state]');if(button){current=Number(button.dataset.state);update();}});
    update();
  }




  function processMap(el,c){
    const height=c.height, prefix=`${el.dataset.id}-process`;
    const position=n=>`left:${n.x/10}%;top:${n.y/height*100}%;width:${n.width/10}%;height:${n.height/height*100}%`;
    const byId=new Map(c.nodes.map(n=>[n.id,n]));
    const nodeMarkup=n=>{
      const tag=n.target?'a':'section',format=n.target?value=>esc(plain(value)):rich;
      return `<${tag} class="process-node ${n.target?'explorable-node':''}" data-process-node="${esc(n.id)}" data-kind="${n.kind||'work'}" style="${position(n)}" ${n.target?`data-page-link href="${href(n.target)}"`:''}><h3>${format(n.label)}</h3>${n.detail?`<span>${format(n.detail)}</span>`:''}${n.field?`<code>${esc(n.field)}</code>`:''}</${tag}>`;
    };
    el.innerHTML=`<div class="process-map" style="aspect-ratio:1000/${height}">${(c.areas||[]).map(a=>`<div class="process-area" style="${position(a)}"><span>${esc(a.label)}</span></div>`).join('')}<svg class="process-edges" viewBox="0 0 1000 ${height}" role="img" aria-label="${c.layout==='relations'?'能力之间的关系':'处理路径与条件分支'}"><defs>${['normal','failure','retry'].map(kind=>`<marker id="${prefix}-${kind}" class="process-${kind}" viewBox="0 0 12 12" markerWidth="12" markerHeight="12" refX="11" refY="6" markerUnits="userSpaceOnUse" orient="auto"><polygon points="1,1 11,6 1,11"/></marker>`).join('')}</defs>${c.edges.map(edge=>{const kind=edge.kind||'normal',width=[...(edge.label||'')].reduce((sum,char)=>sum+(/[\x00-\x7f]/.test(char)?7.5:14),16);return `<g class="process-${kind}" data-process-edge="${esc(edge.from)}:${esc(edge.to)}"><title>${esc(byId.get(edge.from).label)} → ${esc(byId.get(edge.to).label)}${edge.label?'：'+esc(edge.label):''}</title><path d="${esc(edge.path)}" marker-end="url(#${prefix}-${kind})"/>${edge.label?`<g class="process-edge-label" transform="translate(${edge.x} ${edge.y})"><rect x="${-width/2}" y="-17" width="${width}" height="25" rx="5"/><text text-anchor="middle">${esc(edge.label)}</text></g>`:''}</g>`;}).join('')}</svg>${c.nodes.map(nodeMarkup).join('')}</div>`;
  }




  function referenceMarkup(rows,compact=false){
    return `<dl class="knowledge-contract ${compact?'compact':''}">${rows.map(row=>`<div><dt>${esc(row.label).replace(/([/.])(?=\S)/g,'$1<wbr>')}</dt><dd>${rich(row.text)}</dd></div>`).join('')}</dl>`;
  }
  function referenceTable(el,c){el.innerHTML=referenceMarkup(c.rows);}

  // 分层对照：几列分层逐行对齐，类比（≈）或前后变化（→）；悬停一行，同一行在各列一起高亮。
  function layers(el,c){
    const height=c.stacks[0].layers.length, n=c.stacks.length, rel=c.relation||'analogy';
    const item=it=>typeof it==='string'?{label:it,tone:'plain'}:{tone:'plain',...it};
    const cell=(l,r,col)=>l?`<div class="layer" data-tone="${l.tone||'plain'}" data-layer-row="${r}" data-layer="${r}:${col}" style="grid-row:${r+2};grid-column:${col*2+2}"><div class="layer-head"><strong>${rich(l.label)}</strong>${l.badge?`<em>${esc(l.badge)}</em>`:''}</div>${l.text?`<p>${rich(l.text)}</p>`:''}${l.items?.length?`<ul class="layer-items">${l.items.map(item).map(it=>`<li data-tone="${it.tone}">${rich(it.label)}</li>`).join('')}</ul>`:''}</div>`
      :`<div class="layer is-empty" data-layer-row="${r}" data-layer="${r}:${col}" style="grid-row:${r+2};grid-column:${col*2+2}"><span>没有这一层</span></div>`;
    const caps=c.rows?.length?c.rows.map((t,r)=>`<div class="layers-caption" data-layer-row="${r}" style="grid-row:${r+2}">${rich(t)}</div>`).join(''):'';
    const links=[];
    for(let col=1;col<n;col++){
      if(rel==='change') links.push(`<div class="layers-link is-change" style="grid-row:2 / ${height+2};grid-column:${col*2+1}" aria-hidden="true"><i></i></div>`);
      else for(let r=0;r<height;r++) if(c.stacks[col-1].layers[r]&&c.stacks[col].layers[r]) links.push(`<div class="layers-link" data-layer-row="${r}" style="grid-row:${r+2};grid-column:${col*2+1}" aria-hidden="true">≈</div>`);
    }
    const tones=new Set(c.stacks.flatMap(st=>st.layers.filter(Boolean).flatMap(l=>(l.items||[]).map(it=>item(it).tone))));
    const legend=tones.has('out')||tones.has('in')?`<p class="layers-legend">${tones.has('out')?`<span data-tone="out">${esc(c.legend?.out||'移出的职责')}</span>`:''}${tones.has('in')?`<span data-tone="in">${esc(c.legend?.in||'新承担的职责')}</span>`:''}</p>`:'';
    const columns=`${caps?'minmax(96px,128px)':'0'} ${c.stacks.map(()=> 'minmax(0,1fr)').join(rel==='change'?' 64px ':' 40px ')}`;
    el.innerHTML=`<div class="layers" data-relation="${rel}"><div class="layers-grid" style="grid-template-columns:${columns};grid-template-rows:auto repeat(${height},auto)">${c.stacks.map((st,col)=>`<h3 class="layers-title" style="grid-column:${col*2+2}">${rich(st.title)}</h3>`).join('')}${caps}${c.stacks.map((st,col)=>st.layers.map((l,r)=>cell(l,r,col)).join('')).join('')}${links.join('')}</div>${legend}</div>`;
    const grid=el.querySelector('.layers-grid');
    const mark=r=>grid.querySelectorAll('[data-layer-row]').forEach(x=>x.classList.toggle('is-row',r!==null&&x.dataset.layerRow===r));
    grid.addEventListener('pointerover',e=>{const t=e.target.closest('[data-layer-row]');mark(t?t.dataset.layerRow:null);});
    grid.addEventListener('pointerleave',()=>mark(null));
  }



  function sceneDefs(){
  if(!document.getElementById('sc-defs'))document.body.insertAdjacentHTML('beforeend','<svg id="sc-defs" width="0" height="0" aria-hidden="true" style="position:absolute"><defs><marker id="sc-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" style="fill:var(--faint)"/></marker><marker id="sc-arrow-hot" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" style="fill:var(--warn)"/></marker></defs></svg>');
  }
  /* A screen-drawn scene driven by one of eight content-free machines (see DESIGN.md「交互的来历」). */
  function scene(el,c) {
    // Eight content-free machines share this runtime; the SVG is authored per screen, or drawn by a project model for operate and input (DESIGN.md「交互的来历」).
    const key=`${data.page.id}:${el.dataset.id}:scene`;
    sceneDefs();
    const m=c.machine;
    el.innerHTML=`<div class="sc sc-m-${m}" tabindex="-1"><div class="sc-side"></div><div class="sc-stage">${c.svg}${c.note?`<p class="sc-note">${rich(c.note)}</p>`:''}</div></div>`;
    const root=el.querySelector('.sc'),side=el.querySelector('.sc-side'),stage=el.querySelector('.sc-stage');
    const all=sel=>[...stage.querySelectorAll(sel)];
    const calm=matchMedia('(prefers-reduced-motion: reduce)').matches;
    // Lines that appear are drawn from their start, so the eye follows the direction of the relation.
    const draw=node=>{if(calm)return;[node,...node.querySelectorAll('*')].filter(n=>n.classList&&n.classList.contains('sc-hot-line')&&n.getTotalLength).forEach(n=>{
      const len=n.getTotalLength();n.style.transition='none';n.style.strokeDasharray=len;n.style.strokeDashoffset=len;n.getBoundingClientRect();
      n.style.transition='stroke-dashoffset .7s cubic-bezier(.4,0,.2,1) .12s';n.style.strokeDashoffset=0;
      n.addEventListener('transitionend',()=>{n.style.strokeDasharray='';n.style.strokeDashoffset='';n.style.transition='';},{once:true});});};
    const show=(node,on)=>{const was=!node.classList.contains('sc-off');node.classList.toggle('sc-off',!on);if(on&&!was)draw(node);};
    const fill=(t,v)=>rich(String(t).replace(/\{v(?:([*/])(\d+(?:\.\d+)?))?\}/g,(_,op,n)=>{const r=op==='*'?v*Number(n):op==='/'?v/Number(n):v;return String(Math.round(r*10)/10);}));
    const caption=(node,html)=>{if(node.innerHTML===html)return;node.innerHTML=html;if(!calm){node.classList.remove('sc-enter');node.getBoundingClientRect();node.classList.add('sc-enter');}};
    if(m==='step'){
      let step=0,asked=false,reached=0;
      side.innerHTML=`<div class="sc-progress" role="group" aria-label="步骤进度">${c.steps.map((s,i)=>`<button data-go="${i}" aria-label="第 ${i+1} 步：${esc(s.label)}"></button>`).join('')}</div><ol class="sc-steps">${c.steps.map((s,i)=>`<li data-i="${i}"><strong>${esc(s.label)}</strong><div class="sc-body"></div></li>`).join('')}</ol><div class="sc-controls"><button class="sc-prev" aria-label="上一步">←</button><button class="sc-next primary"></button><button class="sc-reset">重置</button></div>`;
      const next=side.querySelector('.sc-next');
      function update(){
        const s=c.steps[step],pending=Boolean(s.ask)&&!asked,shown=pending?step-1:step;
        reached=Math.max(reached,pending?step-1:step);
        all('[data-s]').forEach(n=>show(n,Number(n.dataset.s)<=shown));
        all('[data-only]').forEach(n=>show(n,n.dataset.only.split(' ').map(Number).includes(shown)));
        side.querySelectorAll('li').forEach((li,i)=>{li.classList.toggle('active',i===step);li.classList.toggle('done',i<step);li.hidden=i>step;
          const body=li.querySelector('.sc-body');
          if(i===step)caption(body,pending?`<div class="sc-ask"><b>想一想</b>${rich(s.ask)}</div>`:`<p>${rich(s.text)}</p>`);else body.innerHTML='';});
        side.querySelectorAll('[data-go]').forEach((b,i)=>{b.classList.toggle('on',i<step||(i===step&&!pending));b.classList.toggle('current',i===step);b.disabled=i>reached;});
        next.textContent=pending?'揭晓':step===c.steps.length-1?'已到最后':'下一步';next.disabled=!pending&&step===c.steps.length-1;
        next.classList.toggle('sc-reveal-btn',pending);
        side.querySelector('.sc-prev').disabled=step===0&&!(asked&&c.steps[0].ask);
        stored(key,{step,asked,reached});
      }
      const forward=()=>{const s=c.steps[step];if(s.ask&&!asked)asked=true;else if(step<c.steps.length-1){step+=1;asked=false;}update();};
      const back=()=>{if(c.steps[step].ask&&asked)asked=false;else if(step>0){step-=1;asked=true;}update();};
      next.addEventListener('click',forward);side.querySelector('.sc-prev').addEventListener('click',back);
      side.querySelector('.sc-reset').addEventListener('click',()=>{step=0;asked=false;update();});
      side.querySelectorAll('[data-go]').forEach(b=>b.addEventListener('click',()=>{const i=Number(b.dataset.go);if(i<=reached){step=i;asked=true;update();}}));
      root.addEventListener('keydown',e=>{if(e.target.closest('input'))return;if(e.key==='ArrowRight'&&!next.disabled){e.preventDefault();forward();}if(e.key==='ArrowLeft'){e.preventDefault();back();}});
      const saved=stored(key);if(saved&&typeof saved==='object'&&saved.step<c.steps.length){step=saved.step;asked=saved.asked;reached=Math.min(saved.reached||0,c.steps.length-1);}
      if(!saved&&!calm)next.classList.add('sc-invite');
      next.addEventListener('click',()=>next.classList.remove('sc-invite'),{once:true});
      update();
    } else if(m==='select'){
      side.innerHTML=`<div class="sc-tabs" role="radiogroup">${c.states.map(s=>`<button role="radio" data-key="${esc(s.key)}">${esc(s.label)}</button>`).join('')}</div><div class="sc-caption" aria-live="polite"></div>`;
      const tabs=[...side.querySelectorAll('[data-key]')];
      function update(k){
        all('[data-k]').forEach(n=>show(n,n.dataset.k.split(' ').includes(k)));
        tabs.forEach(b=>{const on=b.dataset.key===k;b.setAttribute('aria-checked',String(on));b.tabIndex=on?0:-1;});
        caption(side.querySelector('.sc-caption'),`<p>${rich(c.states.find(s=>s.key===k).text)}</p>`);stored(key,k);el.dispatchEvent(new CustomEvent('scenestate',{detail:k}));
      }
      tabs.forEach((b,i)=>{b.addEventListener('click',()=>update(b.dataset.key));
        b.addEventListener('keydown',e=>{const d=e.key==='ArrowDown'||e.key==='ArrowRight'?1:e.key==='ArrowUp'||e.key==='ArrowLeft'?-1:0;if(!d)return;e.preventDefault();const t=tabs[(i+d+tabs.length)%tabs.length];t.focus();update(t.dataset.key);});});
      const saved=stored(key);update(c.states.some(s=>s.key===saved)?saved:c.states[0].key);
    } else if(m==='inspect'||m==='ripple'){
      const hint=m==='inspect'?'点图中的元素，查看说明。':'点一个节点，看影响沿连线传到哪里。';
      side.innerHTML=`<div class="sc-caption" aria-live="polite"><p class="sc-hint">${hint}</p></div>`;
      const attr=m==='inspect'?'x':'id';
      all(`[data-${attr}]`).forEach(n=>{n.classList.add('sc-pick');n.setAttribute('tabindex','0');n.setAttribute('role','button');
        const pick=()=>{
          all('.sc-picked,.sc-lit').forEach(x=>{x.classList.remove('sc-picked','sc-lit');x.style.transitionDelay='';});n.classList.add('sc-picked');
          if(m==='inspect'){const d=c.details[n.dataset.x];caption(side.querySelector('.sc-caption'),`<strong>${esc(d.title)}</strong><p>${rich(d.text)}</p>`);return;}
          const seen=new Set([n.dataset.id]);let wave=[n.dataset.id],depth=0;
          while(wave.length){depth+=1;const nx=[];wave.forEach(id=>all(`[data-from="${id}"]`).forEach(e=>{e.style.transitionDelay=`${depth*0.28}s`;e.classList.add('sc-lit');const to=e.dataset.to;if(!seen.has(to)){seen.add(to);nx.push(to);const t=stage.querySelector(`[data-id="${to}"]`);if(t){t.style.transitionDelay=`${depth*0.28}s`;t.classList.add('sc-lit');}}}));wave=nx;}
          caption(side.querySelector('.sc-caption'),`<p>${rich((c.notes||{})[n.dataset.id]||'')}</p><p class="sc-hint">波及 ${seen.size-1} 个下游节点</p>`);
        };
        n.addEventListener('click',pick);n.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();pick();}});});
    } else if(m==='dial'){
      // Discrete values (dial.values) step evenly through a few numbers that may span orders of magnitude; the range input walks their indexes.
      const vals=c.dial.values,d=vals?{...c.dial,min:vals[0],max:vals[vals.length-1]}:c.dial,span=d.max-d.min;
      const band=v=>c.bands.find(b=>v<=b.upto)||c.bands[c.bands.length-1];
      const name=v=>vals&&d.labels?d.labels[vals.indexOf(v)]:`${v}${d.unit||''}`;
      let pos,segs,ticks;
      if(vals){
        const n=vals.length-1;pos=i=>i/n*100;
        segs=vals.map((v,i)=>({from:Math.max(0,i-.5),to:Math.min(n,i+.5),tone:band(v).tone||'neutral'}));
        ticks=vals.map((v,i)=>i===0||i===n||band(v).tick!==false?`<span style="left:${pos(i)}%">${esc(d.labels?d.labels[i]:v)}</span>`:'').join('');
      } else {
        pos=v=>(v-d.min)/span*100;
        let from=d.min;segs=c.bands.map(b=>{const s={from,to:Math.min(b.upto,d.max),tone:b.tone||'neutral'};from=b.upto;return s;}).filter(s=>s.to>=s.from);
        ticks=`<span style="left:0">${d.min}</span>`+c.bands.slice(0,-1).filter(b=>b.tick!==false&&b.upto>d.min&&b.upto<d.max).map(b=>{const m=b.mark??b.upto;return `<span style="left:${pos(m)}%">${m}</span>`;}).join('')+`<span style="left:100%">${d.max}</span>`;
      }
      side.innerHTML=`<div class="sc-dial${vals?' sc-dial-steps':''}"><span class="sc-dial-label">${esc(d.label)}</span><output></output><div class="sc-range"><div class="sc-track">${segs.map(s=>`<i class="tone-${s.tone}" style="left:${pos(s.from)}%;width:${pos(s.to)-pos(s.from)}%"></i>`).join('')}</div><input type="range" min="${vals?0:d.min}" max="${vals?vals.length-1:d.max}" step="${vals?1:d.step||1}" aria-label="${esc(d.label)}"><div class="sc-ticks">${ticks}</div></div><div class="sc-nudge"><button data-d="-1" aria-label="减小">−</button><button data-d="1" aria-label="增大">＋</button></div></div><div class="sc-caption" aria-live="polite"></div>`;
      const input=side.querySelector('input'),value=()=>vals?vals[Number(input.value)]:Number(input.value);
      function update(){
        const v=value();side.querySelector('output').textContent=name(v);input.setAttribute('aria-valuetext',name(v));
        input.style.setProperty('--p',`${pos(Number(input.value))}%`);
        all('[data-min],[data-max]').forEach(n=>show(n,(n.dataset.min===undefined||v>=Number(n.dataset.min))&&(n.dataset.max===undefined||v<=Number(n.dataset.max))));
        const b=band(v);
        all('[data-k]').forEach(n=>show(n,n.dataset.k.split(' ').includes(b.key)));
        root.dataset.tone=b.tone||'neutral';
        caption(side.querySelector('.sc-caption'),`<p>${fill(b.text,v)}</p>`);stored(key,v);
      }
      const lo=Number(input.min),hi=Number(input.max),stepBy=Number(input.step);
      side.querySelectorAll('[data-d]').forEach(b=>b.addEventListener('click',()=>{input.value=Math.min(hi,Math.max(lo,Number(input.value)+Number(b.dataset.d)*stepBy));update();}));
      const saved=stored(key),at=v=>vals?vals.indexOf(v):v;
      input.value=saved!==null&&saved!==undefined&&(vals?vals.includes(Number(saved)):Number(saved)>=d.min&&Number(saved)<=d.max)?at(Number(saved)):at(d.value);input.addEventListener('input',update);update();
    } else if(m==='operate'||m==='input'){
      modelScene(c,side,stage,caption,calm);
    } else if(m==='bet'){
      side.innerHTML=`<div class="sc-question"><b>先猜一猜</b><p>${rich(c.question)}</p></div><div class="sc-options">${c.options.map((o,i)=>`<button data-i="${i}">${esc(o)}</button>`).join('')}</div><div class="sc-reveal" hidden><div class="sc-verdict"></div><p>${rich(c.reveal)}</p><button class="sc-retry">重新作答</button></div>`;
      const reveal=side.querySelector('.sc-reveal');
      function lock(i){
        side.querySelectorAll('[data-i]').forEach(b=>{const j=Number(b.dataset.i);b.disabled=true;b.classList.toggle('chosen',j===i);b.classList.toggle('truth',j===c.truth);b.classList.toggle('faded',j!==i&&j!==c.truth);});
        side.querySelector('.sc-verdict').textContent=i===c.truth?'猜对了':'和直觉不一样';
        reveal.classList.toggle('right',i===c.truth);reveal.hidden=false;caption(reveal.querySelector('p'),rich(c.reveal));
        all('[data-k]').forEach(n=>show(n,n.dataset.k==='reveal'));stored(key,i);
      }
      function reset(){side.querySelectorAll('[data-i]').forEach(b=>{b.disabled=false;b.classList.remove('chosen','truth','faded');});reveal.hidden=true;all('[data-k]').forEach(n=>show(n,n.dataset.k!=='reveal'));stored(key,-1);}
      side.querySelectorAll('[data-i]').forEach(b=>b.addEventListener('click',()=>lock(Number(b.dataset.i))));
      side.querySelector('.sc-retry').addEventListener('click',reset);
      all('[data-k]').forEach(n=>n.classList.toggle('sc-off',n.dataset.k==='reveal'));
      const saved=stored(key);if(Number.isInteger(saved)&&saved>=0&&saved<c.options.length)lock(saved);
    }
  }

  /* Operate and input: a content-free shell around a project model (design.md「操作与输入」).
     The model only computes: init(options) → state; act(state, action, arg) → {lines, later?}; view(state) → {svg, counters};
     pick?(state, id) → {title, text, table?}. The shell owns every control, the trace, counters and the palette guard. */
  function modelScene(c,side,stage,caption,calm){
    const model=(window.BookGuideModels||{})[c.model];
    if(!model){side.innerHTML='<p class="sc-hint">模型脚本没有加载。</p>';console.error(`模型 ${c.model} 没有登记`);return;}
    const svg=stage.querySelector('svg'),layer=document.createElementNS('http://www.w3.org/2000/svg','g');svg.append(layer);
    const palette=new Set(data.sceneClasses||[]),tags=new Set(['g','rect','circle','ellipse','line','path','polyline','polygon','text','tspan','title']);
    const operate=c.machine==='operate',counters=c.counters||[];
    let state,busy=false,picked=null,action=operate?(c.actions.find(a=>a.takes)||{}).key:null,choice=c.choice?c.choice.value:null;
    const row=(items,attr,cls='')=>`<div class="sc-row${cls}">${items.map(([k,l])=>`<button type="button" data-${attr}="${esc(k)}">${esc(l)}</button>`).join('')}</div>`;
    const group=(label,body)=>`<div class="sc-group"><span class="sc-group-label">${esc(label)}</span>${body}</div>`;
    let html='';
    if(operate){
      const takes=c.actions.filter(a=>a.takes),plain=c.actions.filter(a=>!a.takes);
      if(takes.length)html+=group('动作',row(takes.map(a=>[a.key,a.label]),'act',' sc-seg'))+group(c.args.label,row(c.args.options.map(o=>[o,o]),'arg',' sc-mono-row'));
      html+=group(takes.length?'其他':'动作',row([...plain.map(a=>[a.key,a.label]),['__reset','重来']],'cmd'));
    } else {
      const box=c.input;
      html+=group(box.label,`<input class="sc-input" type="text" value="${esc(box.value)}" maxlength="${box.max||20}" autocomplete="off" spellcheck="false" aria-label="${esc(box.label)}">`);
      if(c.choice)html+=group(c.choice.label,row(c.choice.options.map(o=>[o.key,o.label]),'choice',' sc-seg'));
      html+=group('换几个试试',row(c.presets.map(p=>[p,p]),'preset',' sc-mono-row'));
    }
    if(counters.length)html+=`<div class="sc-counters">${counters.map(x=>`<div>${esc(x.label)}<b data-counter="${esc(x.key)}">0</b></div>`).join('')}</div>`;
    const traceBox='<ol class="sc-trace" aria-live="polite"></ol>';
    html+=`<div class="sc-play-note" hidden></div>${operate?'':traceBox}`;
    side.innerHTML=html;
    // Operate puts its plays above the drawing and its trace below it; node details always go below the drawing. Both columns then stay about one screen tall.
    if(operate)stage.insertAdjacentHTML('afterbegin',`<div class="sc-plays"><span class="sc-group-label">看一段剧本</span>${row(c.plays.map((p,i)=>[i,p.label]),'play')}</div>`);
    svg.insertAdjacentHTML('afterend',`${operate?traceBox:''}<div class="sc-detail" hidden></div>`);
    const box=svg.viewBox.baseVal,width=box.width;
    const $s=q=>side.querySelector(q)||stage.querySelector(q),$$=q=>[...side.querySelectorAll(q),...stage.querySelectorAll(`.sc-plays ${q}`)];
    const press=(attr,v)=>$$(`[data-${attr}]`).forEach(b=>b.setAttribute('aria-pressed',String(b.dataset[attr]===String(v))));
    const guard=()=>{for(const n of layer.querySelectorAll('*')){const bad=!tags.has(n.tagName)?n.tagName:[...n.classList].find(x=>!palette.has(x));if(bad){console.error(`模型 ${c.model} 画了场景不允许的 ${bad}`);return;}}};
    function trace(lines,append){const ol=$s('.sc-trace');if(!append)ol.innerHTML='';ol.insertAdjacentHTML('beforeend',(lines||[]).map(([t,x])=>`<li class="t-${esc(t)}">${rich(x)}</li>`).join(''));if(!calm){ol.classList.remove('sc-enter');ol.getBoundingClientRect();ol.classList.add('sc-enter');}}
    function detail(){
      const box=$s('.sc-detail'),info=picked&&model.pick?model.pick(state,picked):null;
      layer.querySelectorAll('[data-x]').forEach(n=>n.classList.toggle('sc-picked',n.dataset.x===picked));
      box.hidden=!info;if(!info)return;
      const t=info.table,mark=new Set((t&&t.mark||[]).map(([r,k])=>`${r}:${k}`));
      box.innerHTML=`<strong>${esc(info.title)}</strong><div class="sc-detail-body">${t?`<table><tr>${t.head.map(h=>`<th>${esc(h)}</th>`).join('')}</tr>${t.rows.map((r,i)=>`<tr>${r.map((x,j)=>`<${j?'td':'th'}${mark.has(`${i}:${j}`)?' class="on"':''}>${esc(x)}</${j?'td':'th'}>`).join('')}</tr>`).join('')}</table>`:''}<p>${rich(info.text)}</p></div>`;
    }
    function paint(){
      const v=model.view(state);layer.innerHTML=v.svg;guard();if(v.height)svg.setAttribute('viewBox',`0 0 ${width} ${v.height}`);
      layer.querySelectorAll('[data-x]').forEach(n=>{n.classList.add('sc-pick');n.setAttribute('tabindex','0');n.setAttribute('role','button');});
      counters.forEach(x=>{const b=$s(`[data-counter="${CSS.escape(x.key)}"]`);b.textContent=(v.counters||{})[x.key]??0;});
      if(picked&&!layer.querySelector(`[data-x="${CSS.escape(picked)}"]`))picked=null;
      detail();
      $$('button').forEach(b=>{b.disabled=busy&&!b.dataset.choice;});
    }
    function run(key,arg,quick){
      const r=model.act(state,key,arg)||{};
      if(quick){if(r.later)r.later(state);return r;}
      trace(r.lines);paint();
      if(r.later){busy=true;paint();setTimeout(()=>{const more=r.later(state);busy=false;trace(more,true);paint();},calm?0:1400);}
      return r;
    }
    const fresh=()=>{state=model.init(c.options||{});picked=null;};
    if(operate){
      $$('[data-act]').forEach(b=>b.addEventListener('click',()=>{action=b.dataset.act;press('act',action);}));
      $$('[data-arg]').forEach(b=>b.addEventListener('click',()=>{if(busy)return;$s('.sc-play-note').hidden=true;run(action,b.dataset.arg);}));
      $$('[data-cmd]').forEach(b=>b.addEventListener('click',()=>{if(busy)return;$s('.sc-play-note').hidden=true;if(b.dataset.cmd==='__reset'){fresh();trace([]);paint();}else run(b.dataset.cmd);}));
      $$('[data-play]').forEach(b=>b.addEventListener('click',()=>{if(busy)return;const p=c.plays[Number(b.dataset.play)];fresh();
        p.steps.slice(0,-1).forEach(([k,a])=>run(k,a,true));const [k,a]=p.steps[p.steps.length-1];
        const note=$s('.sc-play-note');note.hidden=false;caption(note,`<b>${esc(p.label)}</b>${rich(p.text)}`);press('play',b.dataset.play);run(k,a);}));
      press('act',action);fresh();trace([]);paint();
    } else {
      const input=$s('.sc-input'),allow=c.input.pattern?new RegExp(`^${c.input.pattern}$`):null;
      const compute=()=>{const text=[...input.value].filter(ch=>!allow||allow.test(ch)).join('');if(text!==input.value)input.value=text;fresh();run('input',{text,choice});};
      input.addEventListener('input',compute);
      $$('[data-choice]').forEach(b=>b.addEventListener('click',()=>{choice=b.dataset.choice;press('choice',choice);compute();}));
      $$('[data-preset]').forEach(b=>b.addEventListener('click',()=>{input.value=b.dataset.preset;compute();}));
      press('choice',choice);compute();
    }
    const choose=e=>{const n=e.target.closest('[data-x]');if(!n||!layer.contains(n))return;if(e.type==='keydown'){if(e.key!=='Enter'&&e.key!==' ')return;e.preventDefault();}picked=n.dataset.x;detail();};
    stage.addEventListener('click',choose);stage.addEventListener('keydown',choose);
  }

  /* Command terminal: a terminal linked to an authored scene, on the step or inspect machine (DESIGN.md「命令终端」). */
  function terminal(el,c) {
    sceneDefs();
    const key=`${data.page.id}:${el.dataset.id}:terminal`,m=c.machine,calm=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const stageHtml=`<div class="sc-stage">${c.svg}</div>`;
    if(m==='step'){
      const lines=[],ends=[];c.runs.forEach((r,ri)=>{r.lines.forEach(l=>lines.push({...l,run:ri}));ends.push(lines.length-1);});
      el.innerHTML=`<div class="tm tm-m-step" tabindex="-1"><div class="tm-side"><div class="tm-term" aria-live="polite"><div class="tm-bar"><i></i><i></i><i></i></div><div class="tm-lines"></div></div><div class="sc-controls"><button class="sc-prev" aria-label="上一行">←</button><button class="sc-next primary"></button><button class="sc-reset">重置</button></div></div><div class="tm-right">${stageHtml}<div class="tm-note"></div>${c.note?`<p class="sc-note">${rich(c.note)}</p>`:''}</div></div>`;
      const root=el.querySelector('.tm'),out=el.querySelector('.tm-lines'),note=el.querySelector('.tm-note'),next=el.querySelector('.sc-next'),stage=el.querySelector('.sc-stage');
      const all=sel=>[...stage.querySelectorAll(sel)];
      let i=-1;
      const light=l=>all('[data-p]').forEach(n=>{const on=!!l&&n.dataset.p.split(' ').some(p=>(l.parts||[]).includes(p));n.classList.toggle('tm-lit',on);n.classList.toggle('tm-dim',!!l&&!on);});
      const say=html=>{if(note.innerHTML===html)return;note.innerHTML=html;if(!calm){note.classList.remove('sc-enter');note.getBoundingClientRect();note.classList.add('sc-enter');}};
      const row=(l,k,cls)=>`<div class="tm-line${l.input?' tm-in':''} ${cls}" data-i="${k}"><span class="tm-text">${l.input?'<span class="tm-prompt">$</span> ':''}${esc(l.text)}${cls.includes('tm-cur')&&l.input?'<span class="tm-caret"></span>':''}</span>${cls.includes('tm-typed')?'':`<span class="tm-src">${esc(l.source)}</span>`}</div>`;
      function update(animate){
        out.innerHTML=i<0?row(lines[0],0,'tm-cur tm-typed'):lines.slice(0,i+1).map((l,k)=>row(l,k,k===i?`tm-cur${animate?' tm-enter':''}`:'tm-past')).join('');
        out.scrollTop=out.scrollHeight;
        all('[data-s],[data-until],[data-only]').forEach(n=>{const d=n.dataset,on=(d.s===undefined||i>=Number(d.s))&&(d.until===undefined||i<=Number(d.until))&&(d.only===undefined||d.only.split(' ').map(Number).includes(i));n.classList.toggle('sc-off',!on);});
        light(lines[i]);say(i<0?`<p class="sc-hint">按「执行」运行这条命令。</p>`:`<p>${rich(lines[i].note)}</p>`);
        const end=ends.indexOf(i),more=end>=0&&end<c.runs.length-1;
        next.textContent=i<0?'执行':more?c.runs[end+1].label:end>=0?'已结束':'下一行';next.disabled=end===c.runs.length-1;
        el.querySelector('.sc-prev').disabled=i<0;stored(key,i);
        out.querySelectorAll('.tm-past').forEach(r=>{const l=lines[Number(r.dataset.i)];
          r.addEventListener('mouseenter',()=>{light(l);say(`<p>${rich(l.note)}</p>`);});
          r.addEventListener('mouseleave',()=>{light(lines[i]);say(`<p>${rich(lines[i].note)}</p>`);});});
      }
      const forward=()=>{if(i<lines.length-1){i+=1;update(true);}},back=()=>{if(i>=0){i-=1;update(false);}};
      next.addEventListener('click',forward);el.querySelector('.sc-prev').addEventListener('click',back);
      el.querySelector('.sc-reset').addEventListener('click',()=>{i=-1;update(false);});
      root.addEventListener('keydown',e=>{if(e.key==='ArrowRight'&&!next.disabled){e.preventDefault();forward();}if(e.key==='ArrowLeft'){e.preventDefault();back();}});
      const saved=stored(key);if(Number.isInteger(saved)&&saved>=-1&&saved<lines.length)i=saved;
      if(saved===null&&!calm)next.classList.add('sc-invite');
      next.addEventListener('click',()=>next.classList.remove('sc-invite'),{once:true});
      update(false);
    } else {
      el.innerHTML=`<div class="tm tm-m-inspect"><div class="tm-cmd" role="group" aria-label="命令"><span class="tm-prompt">$</span>${c.tokens.map(t=>t.key?`<button class="tm-tok" data-key="${esc(t.key)}">${esc(t.text)}</button>`:`<span class="tm-word">${esc(t.text)}</span>`).join('')}</div>${stageHtml}<div class="tm-card" aria-live="polite"></div>${c.note?`<p class="sc-note">${rich(c.note)}</p>`:''}</div>`;
      const card=el.querySelector('.tm-card'),stage=el.querySelector('.sc-stage'),all=sel=>[...stage.querySelectorAll(sel)];
      function pick(k){
        el.querySelectorAll('.tm-tok').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.key===k)));
        all('[data-p]').forEach(n=>{const on=!!k&&n.dataset.p.split(' ').includes(k);n.classList.toggle('tm-lit',on);n.classList.toggle('tm-dim',!!k&&!on);});
        all('[data-k]').forEach(n=>n.classList.toggle('sc-off',!k||!n.dataset.k.split(' ').includes(k)));
        const d=k&&c.details[k],t=k&&c.tokens.find(t=>t.key===k);
        const html=d?`<strong>${esc(d.title)}</strong><code>${esc(t.text)}</code><p>${rich(d.text)}</p>${d.without?`<div class="tm-without"><b>不写时</b>${rich(d.without)}</div>`:''}`:'<p class="sc-hint">点命令里的一段，看它决定了结果的哪一处。</p>';
        if(card.innerHTML!==html){card.innerHTML=html;if(!calm&&d){card.classList.remove('sc-enter');card.getBoundingClientRect();card.classList.add('sc-enter');}}
        stored(key,k||'');
      }
      el.querySelectorAll('.tm-tok').forEach(b=>b.addEventListener('click',()=>pick(b.getAttribute('aria-pressed')==='true'?'':b.dataset.key)));
      const saved=stored(key);pick(c.details[saved]?saved:'');
    }
  }

  /* 能力目录（DESIGN.md「能力目录」）：特性地图、按问题找能力、事件触发。 */
  function featureMap(el,c) {
    const key=`${data.page.id}:${el.dataset.id}:feature-map`;
    const half=Math.ceil(c.features.length/2);
    const duties=f=>c.responsibilities.filter(r=>r.features.includes(f.id));
    const box=f=>`<section class="fm-feature" data-feature="${esc(f.id)}"><button class="fm-feature-name" aria-pressed="false">${esc(f.label)}</button><div class="fm-duties">${duties(f).map(r=>`<button class="fm-duty" data-duty="${esc(r.id)}" aria-pressed="false"><b>${esc(r.label)}</b><span>${esc(r.by)}</span></button>`).join('')}</div></section>`;
    el.innerHTML=`<div class="feature-map" style="--fm-cols:${half}"><div class="fm-row fm-top">${c.features.slice(0,half).map(box).join('')}</div><div class="fm-axis"><div class="fm-subject" data-fm-subject><strong>${esc(c.subject)}</strong>${c.subtitle?`<small>${esc(c.subtitle)}</small>`:''}</div></div><div class="fm-row fm-bottom">${c.features.slice(half).map(box).join('')}</div><div class="fm-detail" aria-live="polite"></div></div>`;
    const detail=el.querySelector('.fm-detail');
    const label=id=>c.features.find(f=>f.id===id).label;
    function pick(sel) {
      el.querySelectorAll('.fm-feature').forEach(b=>{const on=sel?.feature===b.dataset.feature,lit=sel?.duty&&c.responsibilities.find(r=>r.id===sel.duty).features.includes(b.dataset.feature);
        b.classList.toggle('on',on);b.classList.toggle('lit',Boolean(lit));b.querySelector('.fm-feature-name').setAttribute('aria-pressed',String(on));});
      el.querySelectorAll('.fm-duty').forEach(b=>{const on=sel?.duty===b.dataset.duty;b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));});
      if(sel?.feature){const f=c.features.find(x=>x.id===sel.feature);detail.innerHTML=`<a class="fm-go" data-page-link href="${href(f.target)}">看「${esc(f.label)}」那一屏</a><p><b>${esc(f.label)}</b>${rich(f.detail)}</p>`;}
      else if(sel?.duty){const r=c.responsibilities.find(x=>x.id===sel.duty);detail.innerHTML=`<p><b>${esc(r.label)}</b><span class="fm-by">${esc(r.by)}</span>${rich(r.detail)}</p>${r.features.length>1?`<p class="fm-shared">同一项职责支撑 ${r.features.length} 项特性：${r.features.map(id=>esc(label(id))).join('、')}。</p>`:''}`;}
      else detail.innerHTML=`<p class="fm-hint">${esc(c.hint||'点一项特性，看它带来什么结果；点一项职责，看它是怎样做的、还支撑哪些特性。')}</p>`;
      stored(key,sel||null);
    }
    el.querySelectorAll('.fm-feature-name').forEach(b=>b.addEventListener('click',()=>pick({feature:b.parentElement.dataset.feature})));
    el.querySelectorAll('.fm-duty').forEach(b=>b.addEventListener('click',()=>pick({duty:b.dataset.duty})));
    const saved=stored(key);
    pick(saved&&(c.features.some(f=>f.id===saved.feature)||c.responsibilities.some(r=>r.id===saved.duty))?saved:null);
  }



  function manifest(el,c){
    // 注释清单：左边清单原文，右边贴着行的旁注；点旁注或行，两边一起亮（DESIGN.md「注释清单」）
    const key=`${data.page.id}:${el.dataset.id}:note`,tones=['a','b','c','d'];
    const tone=Object.fromEntries((c.sections||[]).map((x,i)=>[x.id,tones[i]]));
    const fmt=t=>esc(t).replace(/^(\s*(?:-\s+)?)([A-Za-z][\w.\/-]*):/,(m,a,k)=>`${a}<span class="mf-key">${k}</span>:`);
    el.innerHTML=`<div class="manifest">${c.sections?.length?`<div class="mf-legend">${c.sections.map(x=>`<span><i class="mf-tone-${tone[x.id]}"></i>${esc(x.label)}</span>`).join('')}</div>`:''}${c.caption?`<div class="mf-caption"><code>${esc(c.caption)}</code></div>`:''}<div class="mf-body"><div class="mf-lines">${c.lines.map((l,i)=>`<div class="mf-line" data-line="${i}"><span class="mf-band ${l.section?`mf-tone-${tone[l.section]}`:''}"></span><span class="mf-no">${i+1}</span><code>${fmt(l.text)}</code></div>`).join('')}</div><div class="mf-notes">${c.notes.map(n=>`<button class="mf-note" data-note="${esc(n.id)}" aria-pressed="false"><b>${esc(n.label)}</b><span>${rich(n.text)}</span></button>`).join('')}</div></div></div>`;
    const lines=[...el.querySelectorAll('.mf-line')],notes=[...el.querySelectorAll('.mf-note')],box=el.querySelector('.mf-lines'),side=el.querySelector('.mf-notes');
    // 旁注比它覆盖的几行高时，不把下一条旁注往下推（那样会越推越偏、对不上行），而是在清单里下一段的前面空出同样的高度，旁注始终和它的第一行齐平
    const place=()=>{lines.forEach(l=>l.style.marginBottom='');let last=-1e9;const base=side.getBoundingClientRect().top;notes.forEach((b,k)=>{const from=c.notes[k].from;let top=lines[from].getBoundingClientRect().top-base-4;if(top<last+6&&from>0){lines[from-1].style.marginBottom=`${last+6-top}px`;top=last+6;}top=Math.max(top,last+6);b.style.top=`${top}px`;last=top+b.offsetHeight;});side.style.minHeight=`${Math.max(last,0)}px`;};
    function pick(id){
      const n=c.notes.find(x=>x.id===id);
      box.classList.toggle('focus',!!n);
      lines.forEach((l,i)=>l.classList.toggle('on',!!n&&i>=n.from&&i<=n.to));
      notes.forEach(b=>{const on=!!n&&b.dataset.note===id;b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));});
      stored(key,n?id:null);
    }
    notes.forEach(b=>b.addEventListener('click',()=>pick(b.classList.contains('on')?null:b.dataset.note)));
    lines.forEach((l,i)=>{const n=c.notes.find(x=>i>=x.from&&i<=x.to);if(!n)return;l.classList.add('has-note');l.addEventListener('click',()=>pick(l.classList.contains('on')?null:n.id));});
    new ResizeObserver(place).observe(box);place();
    const saved=stored(key);pick(saved!==null&&c.notes.some(n=>n.id===saved)?saved:(c.initial||null));
  }

  function codeCompare(el,c){
    // 代码对照：同一件事的几种写法排成左右两栏；选一个部分，两栏里对应的行一起亮，其余行变淡（design.md「代码对照」）
    const key=`${data.page.id}:${el.dataset.id}:cc`,ids=c.listings.map(l=>l.id),tabs=c.listings.length>2,st=stored(key)||{};
    let part=st.part!==undefined?st.part:(c.initial||null);
    let pick=[st.a,st.b].every(x=>ids.includes(x))&&st.a!==st.b?[st.a,st.b]:(c.pair||[ids[0],ids[1]]).slice();
    el.innerHTML=`<div class="cc">${c.caption?`<div class="mf-caption"><code>${esc(c.caption)}</code></div>`:''}<div class="cc-parts" role="group" aria-label="对照的部分">${c.parts.map(x=>`<button type="button" class="cc-part" data-part="${esc(x.id)}" aria-pressed="false">${esc(x.label)}</button>`).join('')}</div><p class="cc-text" aria-live="polite"></p><div class="cc-panes">${[0,1].map(i=>`<div class="cc-pane" data-pane="${i}">${tabs?`<div class="cc-tabs" role="radiogroup" aria-label="第 ${i+1} 栏">${c.listings.map(l=>`<button type="button" role="radio" class="cc-tab" data-listing="${esc(l.id)}" aria-checked="false">${esc(l.label)}<small>${l.lines.length} 行</small></button>`).join('')}</div>`:'<div class="cc-head"></div>'}<div class="cc-lines"></div></div>`).join('')}</div></div>`;
    const panes=[...el.querySelectorAll('.cc-pane')],note=el.querySelector('.cc-text');
    function draw(){
      const p=c.parts.find(x=>x.id===part)||null;
      el.querySelectorAll('.cc-part').forEach(b=>{const on=!!p&&b.dataset.part===p.id;b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));});
      note.innerHTML=p?`<b>${esc(p.label)}</b>${rich(p.text)}`:esc(c.hint||'');
      panes.forEach((pane,i)=>{
        const L=c.listings.find(l=>l.id===pick[i]),box=pane.querySelector('.cc-lines');
        if(tabs)pane.querySelectorAll('.cc-tab').forEach(t=>{const on=t.dataset.listing===L.id;t.classList.toggle('on',on);t.setAttribute('aria-checked',String(on));});
        else pane.querySelector('.cc-head').innerHTML=`${esc(L.label)}<small>${L.lines.length} 行</small>`;
        const has=!!p&&L.lines.some(l=>l.part===p.id);
        box.classList.toggle('focus',has);
        box.innerHTML=L.lines.map((l,j)=>`<div class="cc-line${l.part?' has-part':''}${has&&l.part===p.id?' on':''}"${l.part?` data-part="${esc(l.part)}"`:''}><span class="mf-no">${j+1}</span><code>${esc(l.text)}</code></div>`).join('')+(p&&!has?`<div class="cc-none">这种写法里没有单独对应「${esc(p.label)}」的行</div>`:'');
        const first=box.querySelector('.cc-line.on');box.scrollTop=first?Math.max(0,first.offsetTop-box.clientHeight/3):0;
      });
      stored(key,{part,a:pick[0],b:pick[1]});
    }
    el.addEventListener('click',e=>{
      const b=e.target.closest('.cc-part,.cc-tab,.cc-line.has-part');if(!b)return;
      if(b.classList.contains('cc-tab')){const i=+b.closest('.cc-pane').dataset.pane,id=b.dataset.listing;if(pick[1-i]===id)pick[1-i]=pick[i];pick[i]=id;}
      else part=part===b.dataset.part?null:b.dataset.part;
      draw();
    });
    draw();
  }

  function renderComponent(el,c){
    if(!c.example){components[c.type](el,c);return;}
    el.classList.add('has-optional-example');
    el.innerHTML=`${c.abstract?`<div class="abstract-view" data-id="${el.dataset.id}-abstract"></div>`:referenceMarkup(c.summary)}<details class="optional-example"><summary>查看实例：${esc(c.example.title)}</summary><div class="example-context">${rich(c.example.context)}</div><div class="example-stage" data-id="${el.dataset.id}-example"></div></details>`;
    if(c.abstract)components[c.abstract.type](el.querySelector('.abstract-view'),c.abstract);
    const details=el.querySelector('details'),stage=el.querySelector('.example-stage');let ready=false;
    const initialize=()=>{if(!ready){components[c.type](stage,c);ready=true;}};
    el.lectureView=view=>{if(view==='example')initialize();details.open=view==='example';stored(`${data.page.id}:${el.dataset.id}:example-open`,details.open);return view==='example'?stage:(el.querySelector('.abstract-view')||el);};
    details.addEventListener('toggle',()=>{if(details.open)initialize();stored(`${data.page.id}:${el.dataset.id}:example-open`,details.open);});
    if(stored(`${data.page.id}:${el.dataset.id}:example-open`)){initialize();details.open=true;}
  }

  const components = {'process-map':processMap,'reference-table':referenceTable,'layers':layers,'page-map':pageMap,'mind-map':mindMap,'lease-handoff':leaseHandoff,'architecture-map':architectureMap,'containment':relationScene,'condition-matrix':relationScene,'scene':scene,'terminal':terminal,'feature-map':featureMap,'manifest':manifest,'code-compare':codeCompare};
  contentScreens.forEach(screen => renderComponent(document.querySelector(`[data-id="${screen.id}"]`), screen.component));

  const readingRoot = document.querySelector('.reading-layout');
  const linkObserver = new MutationObserver(() => linkTerms());
  function linkTerms() {
    linkObserver.disconnect();
    // 组件里由 rich() 生成的链接也遵守「规范屏不链接它自己」
    readingRoot.querySelectorAll('.screen a.term').forEach(a => {
      const r = references[a.dataset.reference];
      if (r && r.page === data.page.id && r.screen === a.closest('.screen').id) a.replaceWith(document.createTextNode(a.textContent));
    });
    const walker = document.createTreeWalker(readingRoot, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        if (!node.textContent.trim() || node.parentElement.closest('a,button,summary,label,select,textarea,input,code,pre,svg,.tm-term,.tm-cmd,.tm-card>strong,.fm-detail b,.screen-breadcrumbs,.business-coverage,.mind-relations,.mind-node,output')) return NodeFilter.FILTER_REJECT;
        mentionPattern.lastIndex = 0;
        return mentionPattern.test(node.textContent) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      }
    });
    const matches = [];
    while (walker.nextNode()) matches.push(walker.currentNode);
    // 同一块文字里已经链接过的术语不再链接；术语所在的规范屏不链接它自己
    const seenIn = new Map();
    matches.forEach(node => {
      const block = node.parentElement.closest('p,h1,h2,h3,h4,li,dt,dd,td,th,blockquote,small') || node.parentElement;
      if (!seenIn.has(block)) {
        const screen = block.closest('.screen')?.id;
        seenIn.set(block, new Set([...block.querySelectorAll('a.term')].map(a => a.dataset.reference)
          .concat(Object.keys(references).filter(id => references[id].page === data.page.id && references[id].screen === screen))));
      }
      const template = document.createElement('template');
      template.innerHTML = autoTerms(node.textContent, seenIn.get(block));
      node.replaceWith(template.content);
    });
    linkObserver.observe(readingRoot, {childList:true,subtree:true,characterData:true});
  }
  linkTerms();

  let lecture=null;
  let activeScreen = screens[0].id;
  const main = document.getElementById('main');
  const currentContent = () => document.getElementById(activeScreen).querySelector('.screen-content');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let transitioning = false, animationTimer, reboundTimer, gestureTimer;
  let previewIndex = -1, wheelSum = 0, lastWheel = 0, wheelDirection = 0, wheelConsumed = false;
  const threshold = 140;
  const sectionAt = index => document.getElementById(screens[index].id);
  function resetPositions() {
    clearTimeout(reboundTimer);
    screens.forEach(screen => {
      const section = document.getElementById(screen.id);
      const active = screen.id === activeScreen;
      section.hidden = !active;
      section.inert = !active;
      section.setAttribute('aria-hidden', String(!active));
      section.dataset.active = String(active);
      section.style.transform = '';
      section.style.transition = '';
    });
    previewIndex = -1;
    main.classList.remove('is-dragging', 'is-transitioning');
    if(!transitioning)lecture?.enter(screens.find(s=>s.id===activeScreen));
  }
  function updateLocation(updateURL) {
    document.querySelectorAll('.screen-nav').forEach(a => {
      const active = a.dataset.screen === activeScreen;
      a.classList.toggle('active', active);
      if (active) {
        a.setAttribute('aria-current', 'location');
        a.scrollIntoView({block:'nearest',inline:'nearest'});
      }
      else a.removeAttribute('aria-current');
    });
    route[route.length-1].screen = activeScreen;
    if (updateURL) history.replaceState(history.state, '', `${location.pathname}${location.search}#${activeScreen}`);
    hidePreview();
  }
  function goToScreen(index, updateURL = true, animate = true) {
    if (index < 0 || index >= screens.length || transitioning) return;
    clearTimeout(gestureTimer);
    clearTimeout(reboundTimer);
    const previousIndex = screens.findIndex(s => s.id === activeScreen);
    if(index!==previousIndex)lecture?.close(false);
    const previous = sectionAt(previousIndex);
    const next = sectionAt(index);
    const moveFocus = previous.contains(document.activeElement);
    if (index === previousIndex || !animate || reducedMotion.matches) {
      activeScreen = screens[index].id;
      resetPositions();
      updateLocation(updateURL);
      if (moveFocus && index !== previousIndex) currentContent().focus({preventScroll:true});
      return;
    }
    const direction = Math.sign(index-previousIndex);
    const height = main.clientHeight;
    const wasPreviewed = previewIndex === index;
    if (!wasPreviewed) {
      resetPositions();
      next.style.transform = `translateY(${direction*height}px)`;
    }
    next.hidden = false;
    next.inert = false;
    next.setAttribute('aria-hidden','false');
    previous.inert = true;
    previous.setAttribute('aria-hidden','true');
    activeScreen = screens[index].id;
    next.dataset.active = 'true';
    previous.dataset.active = 'false';
    updateLocation(updateURL);
    if (moveFocus) currentContent().focus({preventScroll:true});
    transitioning = true;
    main.classList.remove('is-dragging');
    main.classList.add('is-transitioning');
    // Commit the starting positions before sliding both real screens.
    void next.offsetHeight;
    const easing = 'transform 340ms cubic-bezier(.22,.7,.25,1)';
    previous.style.transition = easing;
    next.style.transition = easing;
    previous.style.transform = `translateY(${-direction*height}px)`;
    next.style.transform = 'translateY(0px)';
    clearTimeout(animationTimer);
    animationTimer = setTimeout(() => { transitioning = false; resetPositions(); }, 360);
  }
  function rebound() {
    if (transitioning) return;
    wheelSum = 0;
    main.classList.remove('is-dragging');
    const current = sectionAt(screens.findIndex(s => s.id === activeScreen));
    current.style.transition = reducedMotion.matches ? 'none' : 'transform 240ms cubic-bezier(.2,.8,.2,1)';
    current.style.transform = 'translateY(0px)';
    if (previewIndex >= 0) {
      const next = sectionAt(previewIndex);
      next.style.transition = current.style.transition;
      next.style.transform = `translateY(${wheelDirection*main.clientHeight}px)`;
    }
    reboundTimer = setTimeout(resetPositions, reducedMotion.matches ? 0 : 250);
  }
  function previewWheel(direction) {
    if (reducedMotion.matches) return;
    clearTimeout(reboundTimer);
    const index = screens.findIndex(s => s.id === activeScreen);
    const targetIndex = index + direction;
    const exists = targetIndex >= 0 && targetIndex < screens.length;
    const height = main.clientHeight;
    const distance = exists ? Math.min(wheelSum/threshold,1)*height*.32 : Math.min(26,wheelSum*.18);
    const current = sectionAt(index);
    main.classList.add('is-dragging');
    current.style.transition = 'transform 70ms linear';
    current.style.transform = `translateY(${-direction*distance}px)`;
    if (exists) {
      const next = sectionAt(targetIndex);
      const firstPreview = previewIndex !== targetIndex;
      next.hidden = false;
      next.inert = true;
      next.setAttribute('aria-hidden','true');
      if (firstPreview) {
        next.style.transition = 'none';
        next.style.transform = `translateY(${direction*height}px)`;
        void next.offsetHeight;
      }
      next.style.transition = 'transform 70ms linear';
      next.style.transform = `translateY(${direction*(height-distance)}px)`;
      previewIndex = targetIndex;
    }
  }
  const canScroll = (element, direction) => direction > 0 ? element.scrollTop + element.clientHeight < element.scrollHeight - 2 : element.scrollTop > 2;
  const adjacent = direction => goToScreen(screens.findIndex(s => s.id === activeScreen) + direction);
  main.addEventListener('wheel', event => {
    if(lecture?.active){if(!canScroll(currentContent(),Math.sign(event.deltaY)))event.preventDefault();return;}
    if (screens.length < 2 || event.ctrlKey || Math.abs(event.deltaX) > Math.abs(event.deltaY) || event.target.closest('select,input')) return;
    const direction = Math.sign(event.deltaY);
    if (!direction) return;
    const now = performance.now();
    const freshGesture = now-lastWheel > 260 || direction !== wheelDirection;
    if (freshGesture && !transitioning) { wheelSum = 0; wheelConsumed = false; resetPositions(); }
    lastWheel = now; wheelDirection = direction;
    if (transitioning || wheelConsumed) { event.preventDefault(); return; }
    const content = currentContent();
    if (canScroll(content,direction) && content.contains(event.target)) { wheelSum = 0; return; }
    // 屏内自己能滚的区域（如长清单）先滚到头，再按翻屏处理
    for (let e = event.target; e && e !== content && content.contains(e); e = e.parentElement) {
      if (/auto|scroll/.test(getComputedStyle(e).overflowY) && canScroll(e, direction)) { wheelSum = 0; return; }
    }
    event.preventDefault();
    wheelSum += Math.abs(event.deltaY) * (event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? content.clientHeight : 1);
    previewWheel(direction);
    clearTimeout(gestureTimer);
    const index = screens.findIndex(s => s.id === activeScreen)+direction;
    if (wheelSum >= threshold && index >= 0 && index < screens.length) {
      wheelConsumed = true;
      goToScreen(index);
    } else gestureTimer = setTimeout(rebound,180);
  }, {passive:false});
  reducedMotion.addEventListener('change', () => {clearTimeout(gestureTimer);clearTimeout(animationTimer);transitioning=false;resetPositions();});
  window.addEventListener('resize', () => {clearTimeout(gestureTimer);clearTimeout(animationTimer);transitioning=false;resetPositions();});
  document.addEventListener('keydown', event => {
    if (event.target.closest('input,select,button,dialog') || event.ctrlKey || event.metaKey || event.altKey) return;
    const direction = ['ArrowDown', 'PageDown'].includes(event.key) ? 1 : ['ArrowUp', 'PageUp'].includes(event.key) ? -1 : 0;
    if (!direction) return;
    event.preventDefault();
    const content = currentContent();
    if (canScroll(content, direction)) content.scrollBy({top:direction * content.clientHeight * .7, behavior:'smooth'});
    else adjacent(direction);
  });
  document.addEventListener('click', event => {
    const a = event.target.closest('a[href^="#"]');
    if (!a || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const index = screens.findIndex(s => s.id === a.hash.slice(1));
    if (index >= 0) { event.preventDefault(); goToScreen(index); }
  });
  window.addEventListener('hashchange', () => {
    const index = screens.findIndex(s => `#${s.id}` === location.hash);
    if (index >= 0) goToScreen(index, false);
  });
  document.querySelectorAll('.screen-content').forEach(content => content.addEventListener('scroll', () => {
    const focused = document.activeElement?.closest('a[data-concept]');
    if (focused) showPreview(focused); else hidePreview();
  }, {passive:true}));
  window.addEventListener('resize', () => hidePreview());
  const pageById = new Map(data.pages.map(p => [p.id, p]));
  const currentPage = pageById.get(data.page.id);
  const validPoint = point => pageById.has(point.page) && pageById.get(point.page).screens.includes(point.screen);
  function defaultAncestors(pageId=data.page.id) {
    const path = [];
    let parent = pageById.get(pageId).parent;
    while (parent) {
      const page = pageById.get(parent);
      path.unshift({page:parent,screen:page.first});
      parent = page.parent;
    }
    return path;
  }
  const supplied = new URLSearchParams(location.search).get('trail');
  const parsed = supplied ? supplied.split(',').slice(0,32).map(value => {const [page,screen] = value.split(':'); return {page,screen};}) : [];
  const validTrail = parsed.length && parsed.every(validPoint) && parsed[0].page === 'index' && new Set(parsed.map(p => p.page)).size === parsed.length && !parsed.some(p => p.page === data.page.id);
  const ancestors = data.page.id === 'index' ? [] : validTrail ? parsed : defaultAncestors();
  if (ancestors.length) ancestors[0] = {page:'index',screen:'home'};
  const route = [...ancestors,{page:data.page.id,screen:currentPage.first}];
  function routeHref(page, screen, path = route) {
    if (page === 'index') return 'index.html#home';
    const target = pageById.get(page);
    if (!target.screens.includes(screen)) screen = target.first;
    const existing = path.findIndex(point => point.page === page);
    const before = existing < 0 ? path : path.slice(0,existing);
    const query = new URLSearchParams();
    if (before.length) query.set('trail',before.map(point => `${point.page}:${point.screen}`).join(','));
    return `${page}.html${query.size ? `?${query}` : ''}#${screen}`;
  }
  // 主线、深入、旁支：深入和旁支在地址里记下来源（from、via），旁支另记主线停留处（hold）。
  const line = data.mainline?.pages || [];
  const lineGroups = data.mainline?.groups || [];
  const groupStarts = new Set(lineGroups.map(g => g.start).filter(id => id !== line[0]));
  const query = new URLSearchParams(location.search);
  const parsePoint = value => { if (!value) return null; const [page,screen] = value.split(':'); const point = {page,screen}; return validPoint(point) ? point : null; };
  const jump = {via:['side','deep'].includes(query.get('via')) ? query.get('via') : null, from:parsePoint(query.get('from')), hold:parsePoint(query.get('hold'))};
  if (!jump.via || !jump.from || jump.from.page === data.page.id) { jump.via = null; jump.from = null; jump.hold = null; }
  if (jump.via !== 'side' || jump.hold?.page === data.page.id) jump.hold = null;
  const pointLabel = point => pageById.get(point.page).screenLabels[point.screen] || pageById.get(point.page).title;
  const readKey = 'book-guide:mainline-read';
  const readPages = new Set(stored(readKey) || []);
  if (line.includes(data.page.id)) { readPages.add(data.page.id); stored(readKey,[...readPages]); }
  function jumpKind(a, page) {
    if (!line.length || data.page.id === data.mapPage || data.mindMap || a.closest('.page-next,.mainline-rail,.page-breadcrumbs,.overview-map-entry,.home-start,.brand,.jump-return')) return null;
    const target = pageById.get(page), screen = new URL(a.getAttribute('href'), location.href).hash.slice(1) || target.first;
    return groupStarts.has(page) && screen === target.first && !a.classList.contains('term') ? 'deep' : 'side';
  }
  function jumpHref(page, screen, via) {
    const url = new URL(routeHref(page, screen), location.href);
    if (!via) return url.href;
    const here = {page:data.page.id, screen:activeScreen};
    url.searchParams.set('via', via);
    url.searchParams.set('from', `${here.page}:${here.screen}`);
    const hold = via === 'side' ? (jump.hold || (line.includes(here.page) ? here : null)) : null;
    if (hold) url.searchParams.set('hold', `${hold.page}:${hold.screen}`);
    return url.href;
  }
  function returnHref() {
    const url = new URL(routeHref(jump.from.page, jump.from.screen), location.href);
    if (jump.hold && jump.hold.page !== jump.from.page) {
      url.searchParams.set('via','side'); url.searchParams.set('from',`${jump.hold.page}:${jump.hold.screen}`); url.searchParams.set('hold',`${jump.hold.page}:${jump.hold.screen}`);
    }
    return url.href;
  }
  function renderMainline() {
    const rail = document.querySelector('.mainline-rail');
    if (!rail || !line.length) return;
    const position = line.indexOf(data.page.id);
    const groups = lineGroups.map((g,i) => ({label:g.label, pages:line.slice(line.indexOf(g.start), i+1 < lineGroups.length ? line.indexOf(lineGroups[i+1].start) : line.length)}));
    const dot = id => {
      const p = pageById.get(id);
      const state = id === jump.hold?.page ? 'held' : id === data.page.id ? 'here' : readPages.has(id) ? 'read' : 'unread';
      return `<a class="mainline-dot ${state}" href="${esc(routeHref(id, p.first))}" title="${esc(p.title)}" aria-label="${esc(p.title)}"${id === data.page.id ? ' aria-current="page"' : ''}></a>`;
    };
    const status = jump.hold ? `主线停在 <a class="mainline-held" href="${esc(routeHref(jump.hold.page, jump.hold.screen))}">${esc(pageById.get(jump.hold.page).title)}</a>` : position >= 0 ? `主线第 ${position+1} / ${line.length} 页` : '';
    rail.innerHTML = `<div class="mainline-groups">${groups.map(g => `<span class="mainline-group${g.pages.includes(data.page.id) ? ' current' : ''}" title="${esc(g.label)}"><span class="mainline-group-label">${esc(g.label)}</span><span class="mainline-dots">${g.pages.map(dot).join('')}</span></span>`).join('')}</div><span class="mainline-status">${status}</span>`;
    fitMainline();
  }
  // 组名始终写在每组圆点上方。一行放不下时：先缩小非当前组的圆点，再把非当前组的组名截到圆点宽（悬停看全名）
  function fitMainline() {
    const rail = document.querySelector('.mainline-rail'), box = rail?.querySelector('.mainline-groups');
    if (!box) return;
    rail.classList.remove('compact','dense');
    for (const level of ['compact','dense']) {
      if (box.scrollWidth <= box.clientWidth + 1) break;
      rail.classList.add(level);
    }
    rail.classList.add('fitted');
  }
  window.addEventListener('resize', fitMainline);
  function renderPageEnd() {
    if (!jump.via) return;
    const next = document.querySelector('.page-next-link[data-line="next"]');
    const back = `<a class="jump-return ${jump.via === 'side' ? 'page-next-link' : 'page-next-secondary'}" href="${esc(returnHref())}">回到「${esc(pointLabel(jump.from))}」</a>`;
    if (!next) return;
    if (jump.via === 'side') {
      next.classList.replace('page-next-link','page-next-secondary');
      next.querySelector('.page-next-kicker').textContent = '按顺序继续：';
      next.insertAdjacentHTML('beforebegin', back);
    } else next.insertAdjacentHTML('afterend', back);
  }
  function markJumps(scope = document) {
    scope.querySelectorAll('main a[href]').forEach(a => {
      if (a.dataset.jumpMarked) return;
      a.dataset.jumpMarked = '1';
      const url = new URL(a.getAttribute('href'), location.href);
      const page = url.pathname.split('/').pop().replace(/\.html$/, '');
      if (!pageById.has(page) || page === data.page.id) return;
      const kind = jumpKind(a, page);
      if (!kind) return;
      a.classList.add(kind === 'deep' ? 'jump-deep' : 'jump-side');
      const target = pageById.get(page), screen = url.hash.slice(1) || target.first;
      if (!a.dataset.concept && !a.title) a.title = kind === 'deep' ? `深入：${target.title}` : `跳到：${target.title} › ${target.screenLabels[screen] || target.title}`;
    });
  }
  function renderPageBreadcrumbs() {
    const navigation = document.querySelector('.page-breadcrumbs');
    if (jump.via) {
      const origin = pageById.get(jump.from.page);
      navigation.innerHTML = `<a class="concept-return jump-return ${jump.via === 'deep' ? 'jump-return-deep' : ''}" href="${esc(returnHref())}"><span aria-hidden="true">←</span>返回「${esc(pointLabel(jump.from))}」</a><span class="jump-origin">从「${esc(origin.title)}」${jump.via === 'deep' ? '深入' : '跳来'}</span>`;
      return;
    }
    if (data.page.kind === 'concepts' && validTrail) {
      const source = ancestors[ancestors.length-1];
      const page = pageById.get(source.page);
      const label = page.screenLabels[source.screen] || page.title;
      navigation.innerHTML = `<button class="concept-return"><span aria-hidden="true">←</span>返回${esc(label)}</button>`;
      navigation.querySelector('button').addEventListener('click',()=>window.BookNavigation.go(routeHref(source.page,source.screen),'back'));
      return;
    }
    const contentPath=[...defaultAncestors(),{page:data.page.id,screen:activeScreen}];
    const items = contentPath.map((point, i) => {
      const p=pageById.get(point.page), label=esc(p.title);
      const cls='page-path-item';
      return i === contentPath.length - 1 ? `<span class="${cls} current-path" aria-current="page">${label}</span>` : `<a class="${cls}" href="${esc(routeHref(point.page,point.screen))}">${label}</a>`;
    });
    const connector='<span class="path-connector" aria-hidden="true"></span>';
    navigation.innerHTML = items.join(connector);
    // 路径太长、放不下时，保留根和最近的几级，中间收成「…」；点它展开完整路径
    for (let keep = items.length - 2; keep >= 1 && navigation.scrollWidth > navigation.clientWidth; keep--) {
      const hidden = contentPath.slice(1, items.length - keep).map(point => pageById.get(point.page).title).join(' › ');
      navigation.innerHTML = [items[0], `<button type="button" class="page-path-item path-more" title="${esc(hidden)}" aria-label="展开完整页路径：${esc(hidden)}">…</button>`, ...items.slice(items.length - keep)].join(connector);
      navigation.querySelector('.path-more').addEventListener('click', () => { navigation.innerHTML = items.join(connector); });
    }
  }
  // Each native document visit is one history entry. Screen navigation only replaces its URL.
  const historyKey = 'page-history-v1';
  const stateKey = 'bookGuidePageVisit';
  const backButton = document.querySelector('.page-back');
  const forwardButton = document.querySelector('.page-forward');
  let visits = stored(historyKey) || {entries:[],cursor:-1};
  let visitId = history.state?.[stateKey];
  let visitIndex = visits.entries.findIndex(entry=>entry.id===visitId);
  if (visitIndex < 0) {
    if (history.length === 1) visits = {entries:[],cursor:-1};
    visitId = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
    visits.entries = visits.entries.slice(0,visits.cursor+1);
    visits.entries.push({id:visitId,title:data.page.title,url:location.href});
    visitIndex = visits.entries.length-1;
    history.replaceState({...history.state,[stateKey]:visitId},'');
  }
  visits.cursor = visitIndex;
  stored(historyKey,visits);
  function updatePageHistory() {
    visits = stored(historyKey) || visits;
    const index = visits.entries.findIndex(entry=>entry.id===history.state?.[stateKey]);
    if (index < 0) return;
    visits.cursor = index;
    visits.entries[index].url = location.href;
    visits.entries[index].title = data.page.title;
    stored(historyKey,visits);
    backButton.disabled = index <= 0;
    forwardButton.disabled = index >= visits.entries.length-1;
    backButton.title = backButton.disabled ? '没有上一页' : `后退到${visits.entries[index-1].title}`;
    forwardButton.title = forwardButton.disabled ? '没有下一页' : `前进到${visits.entries[index+1].title}`;
  }
  backButton.addEventListener('click',()=>{if(!backButton.disabled)window.BookNavigation.traverse(-1,visits.entries[visits.cursor-1].url);});
  forwardButton.addEventListener('click',()=>{if(!forwardButton.disabled)window.BookNavigation.traverse(1,visits.entries[visits.cursor+1].url);});
  window.addEventListener('pageshow',updatePageHistory);
  window.addEventListener('pagehide',updatePageHistory);
  updatePageHistory();
  renderPageBreadcrumbs();
  renderMainline();
  renderPageEnd();
  markJumps();
  new MutationObserver(() => markJumps()).observe(document.querySelector('main'), {childList:true, subtree:true});
  document.addEventListener('click', event => {
    if (event.defaultPrevented) return;
    const a = event.target.closest('a[href]');
    if (!a) return;
    if (a.dataset.reference && a.closest('.evidence-dialog')) dialog.close();
    const url = new URL(a.getAttribute('href'), location.href);
    if (url.origin !== location.origin || url.pathname.slice(0,url.pathname.lastIndexOf('/')) !== location.pathname.slice(0,location.pathname.lastIndexOf('/'))) return;
    const page = url.pathname.split('/').pop().replace(/\.html$/, '');
    if (!pageById.has(page)) return;
    const screen = url.hash.slice(1) || pageById.get(page).first;
    if (page === data.page.id && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
      const index = screens.findIndex(s => s.id === screen);
      if (index >= 0) { event.preventDefault(); goToScreen(index); if(url.searchParams.has('focus'))componentFocus.get(screen)?.(url.searchParams.get('focus')); }
    } else {
      const destination = new URL(a.classList.contains('jump-return') || a.closest('.mainline-rail') ? a.getAttribute('href') : jumpHref(page, screen, jumpKind(a, page)),location.href);
      if(url.searchParams.has('focus'))destination.searchParams.set('focus',url.searchParams.get('focus'));
      a.href = destination.href;
      if(!event.ctrlKey&&!event.metaKey&&!event.shiftKey&&!event.altKey&&event.button===0&&!a.target&&!a.hasAttribute('download')){
        event.preventDefault();
        const back=defaultAncestors().some(point=>point.page===page);
        window.BookNavigation.go(destination.href,back?'back':'forward');
      }
    }
  });

  const preview = document.querySelector('.concept-preview');
  let previewTimer;
  function hidePreview() { clearTimeout(previewTimer); preview.hidden = true; }
  function showPreview(a) {
    const c = data.concepts[a.dataset.concept];
    const state = (c.component.states || c.component.steps || [])[0];
    const relation=c.component.summary||c.component.type==='reference-table'?referenceMarkup((c.component.summary||c.component.rows).slice(0,2),true):'';
    preview.innerHTML = `<h3>${esc(plain(c.title))}</h3>${c.component.summary?relation:state ? `<div class="preview-diagram">${diagramMarkup(c.component,state,true)}</div>` : relation}<p>${esc(plain(c.description).split('。')[0])}。</p>`;
    preview.hidden = false;
    const rect = a.getBoundingClientRect();
    const top = rect.bottom + 12 + preview.offsetHeight > window.innerHeight ? rect.top - preview.offsetHeight - 12 : rect.bottom + 12;
    preview.style.left = `${Math.max(10, Math.min(rect.left, window.innerWidth - preview.offsetWidth - 10))}px`;
    preview.style.top = `${Math.max(10, top)}px`;
  }
  document.addEventListener('pointerover', event => {
    const a = event.target.closest('a[data-concept]');
    if (a && event.pointerType !== 'touch') { clearTimeout(previewTimer); previewTimer = setTimeout(() => showPreview(a), 140); }
  });
  document.addEventListener('pointerout', event => { if (event.target.closest('a[data-concept]') && !event.target.closest('a[data-concept]').contains(event.relatedTarget)) hidePreview(); });
  document.addEventListener('focusin', event => { const a = event.target.closest('a[data-concept]'); if (a) showPreview(a); });
  document.addEventListener('focusout', hidePreview);
  document.addEventListener('keydown', event => { if (event.key === 'Escape') hidePreview(); });
  const dialog = document.querySelector('.evidence-dialog');
  const evidenceSelect = dialog.querySelector('.evidence-screen');
  const evidenceContent = dialog.querySelector('.evidence-content');
  evidenceSelect.innerHTML = contentScreens.map(s => `<option value="${esc(s.id)}">${esc(s.nav)}</option>`).join('');
  const tracedEdge = edge => edge.trace === 'reverse' ? {...edge,from:edge.to,to:edge.from} : edge;
  function fieldMarkup(value, link = false) {
    const format = link ? rich : esc;
    if (typeof value === 'string') return format(value);
    if (Array.isArray(value) && value.every(v => typeof v === 'string')) return value.map(format).join('、') || '无';
    return `<pre>${esc(JSON.stringify(value,null,2))}</pre>`;
  }
  function evidenceTree(cardId, claim, lineage = []) {
    const card = data.knowledge.cards[cardId];
    if (!card || lineage.includes(cardId)) return '';
    const type = data.cardTypes[card.type];
    const meta = data.knowledge.provenance[cardId];
    const links = claim.edges.map(id => ({id,...tracedEdge(data.knowledge.edges[id])})).filter(edge => edge.from === cardId);
    const sourceLinks = (card.locations || []).filter(l => l.url).map(l => `<a href="${esc(l.url)}" target="_blank" rel="noopener noreferrer">${esc(l.path)} · ${l.span?.join('–') || ''}</a>`).join('') + meta.sources.map(id => {
      const source = data.sources[id];
      return source.url ? `<a href="${esc(source.url)}" target="_blank" rel="noopener noreferrer">${esc(source.title)}</a>` : `<span>${esc(source.title)}</span>`;
    }).join('');
    const labels = {name:'名称',description:'说明',purpose:'目的',mechanism:'实现机制',perspective:'视角',observable_effect:'可观察结果',scope:'范围',status:'状态',aliases:'别名',layer:'层次',qualified_name:'完整名称',path:'源码路径',span:'源码位置',params:'参数',function_body:'函数源码',evidence:'源码证据',verification_status:'核验状态',verification_basis:'核验依据',verification_sources:'核验来源'};
    const fields = Object.entries(card.fields).map(([key,value]) => {
      if (key === 'evidence') return `<div class="card-field"><dt>源码证据</dt><dd>${value.map(e => `<div class="code-evidence"><code>${esc(e.function_ref)}</code><span>${esc(e.path)}:${e.span.start_line}–${e.span.end_line}</span><pre>${esc(e.quote)}</pre></div>`).join('')}</dd></div>`;
      return `<div class="card-field"><dt>${esc(labels[key] || key)} <code>${esc(key)}</code></dt><dd>${key === 'function_body' ? `<pre class="source-code">${esc(value)}</pre>` : fieldMarkup(value,card.type!=='code_function' && ['name','description','purpose','mechanism','observable_effect','scope'].includes(key))}</dd></div>`;
    }).join('');
    return `<div class="evidence-branch"><details class="knowledge-card ${links.length ? '' : 'leaf-card'}" data-card="${esc(cardId)}"><summary><span class="card-kind">${esc(type.zh_name)} <code>${esc(card.type)}</code></span><strong>${esc(card.name || card.fields.name || card.fields.term || card.id)}</strong><span class="card-toggle"><span class="when-closed">展开卡片</span><span class="when-open">收起卡片</span></span></summary><div class="card-content"><dl class="card-envelope"><div><dt>id</dt><dd>${esc(card.id)}</dd></div><div><dt>lineage</dt><dd>${esc(card.lineage)}</dd></div><div><dt>source</dt><dd>${esc(card.source.domain)}${card.source.commit ? ` · ${esc(card.source.commit)}` : ''}</dd></div><div><dt>prev / next</dt><dd>${card.prev.length} / ${card.next.length}</dd></div></dl><dl class="card-fields">${fields}</dl>${sourceLinks ? `<div class="card-sources">${sourceLinks}</div>` : ''}${meta.notes ? `<p>${rich(meta.notes)}</p>` : ''}<div class="card-provenance">${esc(meta.origin)} · ${esc(meta.snapshot)}</div></div></details>${links.length ? `<div class="evidence-children">${links.map(edge => `<div class="evidence-link" data-edge="${esc(edge.id)}"><div class="edge-caption"><span aria-hidden="true">↓</span><strong>${esc(edge.relation)}${edge.trace==='reverse'?' · 回溯':''}</strong><span>${esc(edge.reason)}</span></div>${evidenceTree(edge.to,claim,[...lineage,cardId])}</div>`).join('')}</div>` : `<div class="chain-end">${card.type === 'code_function' ? '底层源码' : '平台知识'}</div>`}</div>`;
  }
  function selectEvidence(screenId, claimId) {
    const screen = contentScreens.find(s => s.id === screenId);
    const claim = screen.evidence.find(c => c.id === claimId) || screen.evidence[0];
    evidenceContent.classList.remove('implementation-mode');
    evidenceContent.innerHTML = `<div class="evidence-sentences"><h3>选择正文中的一句话</h3><div role="group" aria-label="正文句子">${screen.evidence.map(c => `<button class="evidence-sentence" data-claim="${esc(c.id)}" aria-pressed="${c.id === claim.id}">${esc(plain(c.quote))}</button>`).join('')}</div></div><div class="evidence-chain"><div class="chain-heading"><h3>这句话的知识卡片链路</h3><span>${new Set([...claim.roots,...claim.edges.flatMap(id => [data.knowledge.edges[id].from,data.knowledge.edges[id].to])]).size} 张卡片 · ${claim.edges.length} 条引用边</span></div><blockquote>${rich(claim.quote)}</blockquote><div class="chain-roots">${claim.roots.map(id => evidenceTree(id, claim)).join('')}</div></div>`;
    document.querySelectorAll('.evidence-highlight').forEach(el => el.classList.remove('evidence-highlight'));
    document.getElementById(screenId).querySelector(`[data-claim-id="${claim.id}"]`)?.classList.add('evidence-highlight');
    evidenceContent.querySelector('.evidence-sentences').insertAdjacentHTML('afterbegin','<button class="implementation-return" data-implementation-overview>← 返回实现概览</button>');
  }
  function bookLocations(claim){
    // 代码追不到的判断：列出支撑它的知识卡；原文出处卡写出文档、小节与定位。
    return claim.roots.map(id=>{const card=data.knowledge.cards[id],type=data.cardTypes[card.type],f=card.fields;const label=f.document?[f.document,f.section,f.locator].filter(Boolean).join(' · '):(card.name||f.name||f.statement||f.problem||id);return `<div class="implementation-location"><strong>${esc(type.zh_name)}</strong><span>${esc(label)}</span></div>`;}).join('');
  }
  function showImplementations(screenId,focusClaims=[]){
    const screen=contentScreens.find(s=>s.id===screenId);
    evidenceContent.classList.add('implementation-mode');
    document.querySelectorAll('.evidence-highlight').forEach(el=>el.classList.remove('evidence-highlight'));
    evidenceContent.innerHTML=`<div class="implementation-heading"><h3>关键实现在哪里</h3><span>按正文判断定位实现，再查看完整知识链与源码</span></div>${screen.evidence.map(claim=>`<section class="implementation-claim ${focusClaims.includes(claim.id)?'lecture-supported':''}"><h4>${rich(claim.quote)}</h4><div class="implementation-locations">${screen.implementations.filter(item=>item.supports.includes(claim.id)).map(item=>{const card=data.knowledge.cards[item.function_ref],f=card.fields;return `<div class="implementation-location"><strong>${esc(f.name)}</strong><code>${esc(f.path)}:${f.span.start_line}</code><span>${rich(item.summary)}</span></div>`;}).join('') || bookLocations(claim)}</div><button class="open-claim" data-open-claim="${esc(claim.id)}">查看这条判断的完整依据</button></section>`).join('')}`;
  }
  evidenceContent.addEventListener('click', event => {
    if(event.target.closest('[data-implementation-overview]')){showImplementations(evidenceSelect.value);return;}
    const open=event.target.closest('[data-open-claim]');
    if(open){selectEvidence(evidenceSelect.value,open.dataset.openClaim);return;}
    const button = event.target.closest('[data-claim]');
    if (button) { selectEvidence(evidenceSelect.value, button.dataset.claim); evidenceContent.querySelector(`[data-claim="${button.dataset.claim}"]`).focus(); }
  });
  evidenceSelect.addEventListener('change', () => showImplementations(evidenceSelect.value));
  document.querySelector('.evidence-button')?.addEventListener('click', () => {
    hidePreview();
    lecture?.close(false);
    evidenceSelect.value = activeScreen;
    showImplementations(activeScreen);
    dialog.showModal();
  });
  dialog.addEventListener('close', () => document.querySelectorAll('.evidence-highlight').forEach(el => el.classList.remove('evidence-highlight')));
  document.querySelector('.close-evidence').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => { if (event.target === dialog) { const r = dialog.getBoundingClientRect(); if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close(); } });
  lecture=BookLecture.create({key:`book-guide:${data.guide}:${data.page.id}:lecture`,component:s=>document.querySelector(`[data-id="${s.id}"]`),project:BookLectureAdapters.project,text:rich,evidence:(screen,refs)=>{hidePreview();evidenceSelect.value=screen.id;showImplementations(screen.id,refs);dialog.showModal();evidenceContent.querySelector('.lecture-supported')?.scrollIntoView({block:'start'});}});
  // Reveal exactly the referenced screen; never scroll a continuous document.
  requestAnimationFrame(() => {
    const index = screens.findIndex(s => `#${s.id}` === location.hash);
    goToScreen(index >= 0 ? index : 0, false, false);
  });
})();
