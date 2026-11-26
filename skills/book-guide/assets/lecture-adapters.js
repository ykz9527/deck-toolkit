/* Semantic targets are local to one component, never arbitrary document selectors. */
(function(root){
  'use strict';
  function selectors(c,view='abstract') {
    if(c.example && view==='abstract') {
      if(c.abstract)return selectors(c.abstract);
      return Object.fromEntries([['component',':scope'],...c.summary.map((_,i)=>[`row:${i}`,`.knowledge-contract > div:nth-child(${i+1})`])]);
    }
    const m={component:':scope'},add=(key,value)=>m[key]=value,attr=value=>JSON.stringify(String(value));
    if(c.type==='architecture-map') {
      c.nodes.forEach(n=>add(`part:${n.id}`,`[data-part=${attr(n.id)}]`));
      c.relations.forEach((e,i)=>add(`edge:${e.from}:${e.to}`,`[data-relation="${i}"]`));
      add('boundary','.architecture-boundary');
    } else if(c.type==='process-map') {
      c.nodes.forEach(n=>add(`node:${n.id}`,`[data-process-node=${attr(n.id)}]`));
      c.edges.forEach(e=>add(`edge:${e.from}:${e.to}`,`[data-process-edge=${attr(e.from+':'+e.to)}]`));
    }
    else if(c.type==='feature-map') {add('subject','[data-fm-subject]');c.features.forEach(f=>add(`feature:${f.id}`,`[data-feature=${attr(f.id)}]`));c.responsibilities.forEach(r=>add(`responsibility:${r.id}`,`[data-duty=${attr(r.id)}]`));}
    else if(c.type==='reference-table') c.rows.forEach((_,i)=>add(`row:${i}`,`.knowledge-contract > div:nth-child(${i+1})`));
    else if(c.type==='layers') c.stacks[0].layers.forEach((_,i)=>add(`row:${i}`,`[data-layer-row="${i}"]`));
    else if(c.type==='containment') {
      const walk=n=>{add(`tree:${n.label}`,`[data-tree-label=${attr(n.label)}]`);(n.children||[]).forEach(walk);};c.states.forEach(s=>walk(s.tree));
    }
    else if(c.type==='condition-matrix') {
      if(c.layout==='grid'){
        c.states.forEach((s,j)=>add(`case:${j}`,`.condition-grid thead th:nth-child(${j+2})`));
        c.states[0].checks.forEach((_,i)=>{add(`check:${i}`,`.condition-grid tbody tr:nth-child(${i+1})`);c.states.forEach((__,j)=>add(`check:${i}:${j}`,`.condition-grid tbody tr:nth-child(${i+1}) td:nth-child(${j+2})`));});
      }
      else c.states[0].checks.forEach((_,i)=>add(`check:${i}`,`.condition-table tbody tr:nth-child(${i+1})`));
    }
    else if(c.type==='lease-handoff') {add('holder','.lease-resource');c.instances.forEach((_,i)=>add(`instance:${i}`,`[data-instance="${i}"]`));add('connections','.lease-wires');}
    return m;
  }
  function project(el,c,step) {
    const view=step.view||'abstract';
    const stage=el.lectureView?el.lectureView(view):el;
    if(c.type==='architecture-map')stage.lectureState?.({});
    else if(step.state)stage.lectureState?.(step.state);
    if(c.type==='containment')stage.querySelectorAll('details').forEach(d=>d.open=true);
    const map=selectors(c,view),elements=step.focus.map(key=>{
      const selector=map[key];if(!selector)throw new Error(`讲解目标未定义：${key}`);
      const target=selector===':scope'?stage:stage.querySelector(selector);
      if(!target)throw new Error(`讲解目标不存在：${key}`);
      return target;
    });
    return elements;
  }
  const api={selectors,project};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.BookLectureAdapters=api;
})(typeof window!=='undefined'?window:globalThis);
