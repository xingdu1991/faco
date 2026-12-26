/* FACO SRI-01 — local, dependency-free prototype. */
(function(){
  "use strict";
  const S=window.SRI;
  const $=id=>document.getElementById(id);
  const svg=$("atlas"),wrap=$("canvas-wrap"),world=$("world");
  const ns="http://www.w3.org/2000/svg";
  const colors={reported:"#84d0c2",estimate:"#e2ba7a",hypothesis:"#c0a5e6"};
  const groupById=new Map(S.domains.map(d=>[d.id,d]));
  const entityById=new Map(S.entities.map(e=>[e.id,e]));
  let width=1,height=1,base=1,view={cx:500,cy:310,zoom:1},selectedDomain=null,selectedEntity=null;
  let lastInspector="",lastEvidence="",frame=0,drag=null,activeLevel=0,pinch=null,suppressClickUntil=0;
  const touches=new Map();
  const reduced=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const domGroup=$("macro-nodes"),entityGroup=$("entity-nodes"),evGroup=$("evidence-nodes");

  function elt(tag,attrs={},text=null,parent=null){
    const e=document.createElementNS(ns,tag);
    Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,String(v)));
    if(text!==null)e.textContent=text;
    if(parent)parent.append(e);
    return e;
  }
  function html(tag,cls,text,parent){
    const e=document.createElement(tag);
    if(cls)e.className=cls;
    if(text!==null&&text!==undefined)e.textContent=text;
    if(parent)parent.append(e);
    return e;
  }
  function label(parent,x,y,text,size=11,fill="#b9cbd3",opts={}){
    return elt("text",{x,y,fill,"font-size":size,...opts},text,parent);
  }
  function edge(parent,a,b,color,dash="",opacity=.7,width=1.2){
    const mx=(a.x+b.x)/2,my=(a.y+b.y)/2;
    const bend=Math.min(25,Math.hypot(b.x-a.x,b.y-a.y)/13);
    elt("path",{d:`M ${a.x} ${a.y} Q ${mx+(b.y-a.y)*bend/150} ${my-(b.x-a.x)*bend/150} ${b.x} ${b.y}`,fill:"none",stroke:color,"stroke-width":width,"stroke-dasharray":dash,opacity,"vector-effect":"non-scaling-stroke"},null,parent);
  }
  function activate(group,handler){
    group.addEventListener("click",ev=>{ev.stopPropagation();if(performance.now()>=suppressClickUntil)handler();});
    group.addEventListener("keydown",ev=>{if(ev.key==="Enter"||ev.key===" "){ev.preventDefault();ev.stopPropagation();handler();}});
  }
  function hit(parent,item,handler){
    const g=elt("g",{transform:`translate(${item.x} ${item.y})`,class:"hit-node","data-id":item.id,role:"button",tabindex:"-1","aria-label":item.name},null,parent);
    activate(g,handler);return g;
  }
  function build(){
    const guides=$("guides");
    S.domains.forEach(d=>{
      elt("circle",{cx:d.x,cy:d.y,r:112,fill:d.color,"fill-opacity":".018",stroke:d.color,"stroke-opacity":".23","stroke-width":1,"stroke-dasharray":"3 7","vector-effect":"non-scaling-stroke"},null,guides);
      elt("circle",{cx:d.x,cy:d.y,r:125,fill:"none",stroke:"#3d5865","stroke-opacity":".22","stroke-width":.7,"vector-effect":"non-scaling-stroke"},null,guides);
      elt("circle",{cx:d.x,cy:d.y,r:4,fill:d.color},null,$("mini-dots"));
    });
    S.domainLinks.forEach(([a,b])=>{
      const d=groupById.get(a),e=groupById.get(b);edge($("macro-edges"),d,e,"#456471","",.68,1.4);
    });
    S.links.forEach(([a,b,type])=>edge($("entity-edges"),entityById.get(a),entityById.get(b),colors[type],type==="reported"?"":type==="estimate"?"5 4":"1 5",.66,1));
    S.domains.forEach(d=>{
      const g=hit(domGroup,d,()=>focusDomain(d));
      elt("circle",{r:76,fill:d.color,"fill-opacity":.032,stroke:d.color,"stroke-opacity":.34,"stroke-width":.9,"stroke-dasharray":"4 4"},null,g);
      elt("circle",{r:61,fill:"#14242e",stroke:d.color,"stroke-opacity":.85,"stroke-width":1.25,class:"focus-target"},null,g);
      elt("circle",{r:52,fill:"none",stroke:d.color,"stroke-opacity":.15},null,g);
      elt("path",{d:"M -7 -29 H 7 M 0 -36 V -22",stroke:d.color,"stroke-width":1.5},null,g);
      label(g,0,0,d.name,15,"#e3eef0",{"font-weight":620,"text-anchor":"middle"});
      label(g,0,20,"3 ENTITIES",9,d.color,{"text-anchor":"middle","font-family":"monospace","letter-spacing":".8"});
    });
    S.entities.forEach(e=>{
      const g=hit(entityGroup,e,()=>focusEntity(e));
      g.setAttribute("aria-label",e.name+", "+e.status);
      const c=colors[e.status];
      elt("rect",{x:-65,y:-23,width:130,height:46,rx:4,fill:"#14242e",stroke:"#45606e","stroke-width":1,class:"focus-target"},null,g);
      elt("rect",{x:-65,y:-23,width:3,height:46,rx:1.5,fill:c},null,g);
      elt("circle",{cx:-53,cy:-9,r:3,fill:c},null,g);
      label(g,-45,-6,e.name,10.2,"#e2edf0",{"font-weight":600,...(e.name.length>=16?{textLength:101,lengthAdjust:"spacingAndGlyphs"}:{})});
      label(g,-54,10,e.value,10,c,{"font-family":"monospace","font-weight":600});
      label(g,54,10,e.status.toUpperCase(),7.4,"#a2b3bc",{"text-anchor":"end","font-family":"monospace"});
      elt("circle",{cx:e.x,cy:e.y,r:7,fill:groupById.get(e.domain).color,"fill-opacity":.8},null,$("mini-dots"));
    });
  }
  function updateEvidence(){
    const e=selectedEntity?entityById.get(selectedEntity):null;
    if(lastEvidence===(e?.id??""))return;
    lastEvidence=e?.id??"";
    evGroup.replaceChildren();
    if(!e)return;
    const pos=[{x:e.x+166,y:e.y-47},{x:e.x+166,y:e.y+45}];
    e.evidence.forEach((record,i)=>{
      const p=pos[i], c=colors[record.type];
      edge(evGroup,{x:e.x+65,y:e.y},{x:p.x-68,y:p.y},c,record.type==="reported"?"":record.type==="estimate"?"5 4":"1 5",.94,1.2);
      const g=elt("g",{transform:`translate(${p.x} ${p.y})`},null,evGroup);
      elt("rect",{x:-68,y:-24,width:136,height:48,rx:4,fill:"#1b2b35",stroke:c,"stroke-opacity":.8,"stroke-width":.75},null,g);
      label(g,-58,-9,record.type.toUpperCase(),7.8,c,{"font-family":"monospace","letter-spacing":".5"});
      label(g,-58,4,record.title,9.2,"#dce9ed",{"font-weight":600});
      label(g,-58,16,record.id,7.2,"#9eb5c1",{"font-family":"monospace"});
    });
  }
  function configureLayer(group,opacity,enabled){
    group.setAttribute("opacity",String(opacity));
    group.style.pointerEvents=enabled?"auto":"none";
    group.setAttribute("aria-hidden",String(!enabled));
    group.querySelectorAll("[tabindex]").forEach(n=>n.setAttribute("tabindex",enabled?"0":"-1"));
  }
  function statusTag(type,parent){
    const t=html("div","status-tag "+type,null,parent);html("i","",null,t);html("span","",type,t);return t;
  }
  function domainButton(item,parent,handler,detail){
    const b=html("button","domain-button",null,parent);b.type="button";
    const dot=html("span","domain-dot",null,b);dot.style.background=item.color||colors[item.status];
    html("span","",item.name,b);html("span","count",detail,b);html("span","chevron","›",b);
    b.addEventListener("click",handler);
  }
  function inspect(){
    const key=[activeLevel,selectedDomain,selectedEntity].join("|");
    if(key===lastInspector)return;
    lastInspector=key;
    const panel=$("inspector-body");panel.replaceChildren();
    const e=selectedEntity?entityById.get(selectedEntity):null;
    const d=selectedDomain?groupById.get(selectedDomain):null;
    if(activeLevel===2&&e){
      html("p","eyebrow",groupById.get(e.domain).name.toUpperCase()+" / ENTITY",panel);
      html("h2","",e.name,panel);statusTag(e.status,panel);html("p","",e.description,panel);
      const m=html("div","metric",null,panel);html("strong","",e.value,m);html("span","",e.metric,m);
      html("h3","","Evidence records",panel);
      e.evidence.forEach(record=>{
        const card=html("div","evidence-card",null,panel);statusTag(record.type,card);html("strong","",record.title,card);
        html("p","",record.description,card);html("span","record-id",record.id+" · "+record.date,card);
      });
      const rel=S.links.filter(l=>l[0]===e.id||l[1]===e.id);
      if(rel.length){html("h3","","Connected entities",panel);const list=html("div","domain-list",null,panel);
        rel.forEach(l=>{const target=entityById.get(l[0]===e.id?l[1]:l[0]);domainButton({...target,color:colors[l[2]]},list,()=>focusEntity(target),l[2]);});}
      return;
    }
    if(activeLevel===1&&d){
      html("p","eyebrow","DOMAIN / "+d.id.toUpperCase(),panel);html("h2","",d.name,panel);html("p","",d.description,panel);
      html("h3","","Entities",panel);
      const list=html("div","domain-list",null,panel);
      S.entities.filter(e=>e.domain===d.id).forEach(e=>domainButton(e,list,()=>focusEntity(e),e.status));
      html("h3","","Evidence semantics",panel);
      html("p","","A relationship can be source-reported, estimated, or hypothetical. These are categories, not probabilities.",panel);
      return;
    }
    html("p","eyebrow","ECOSYSTEM / OVERVIEW",panel);
    html("h2","","Explore the system",panel);
    html("p","","Move from the computing ecosystem to individual entities and their supporting evidence.",panel);
    const m=html("div","metric",null,panel);html("strong","",String(S.domains.length),m);html("span","","Research domains",m);
    const n=html("div","metric",null,panel);html("strong","",String(S.entities.length),n);html("span","","Fictional entities",n);
    html("h3","","Domains",panel);
    const list=html("div","domain-list",null,panel);
    S.domains.forEach(d=>domainButton(d,list,()=>focusDomain(d),"3 nodes"));
  }
  function render(){
    const k=base*view.zoom, alpha=S.layers(view.zoom);
    activeLevel=S.levelAt(view.zoom);
    world.setAttribute("transform",`translate(${width/2} ${height/2}) scale(${k}) translate(${-view.cx} ${-view.cy})`);
    const macroScale=width<550?Math.min(2.05,Math.max(1,.70/(base*Math.min(view.zoom,1.25)))):1;
    domGroup.querySelectorAll(".hit-node").forEach(g=>{const d=groupById.get(g.dataset.id);g.setAttribute("transform",`translate(${d.x} ${d.y}) scale(${macroScale})`);});
    configureLayer(domGroup,alpha.macro,activeLevel===0);
    $("macro-edges").setAttribute("opacity",String(alpha.macro));
    configureLayer(entityGroup,alpha.entity,activeLevel>=1);
    $("entity-edges").setAttribute("opacity",String(alpha.entity*(1-alpha.evidence*.45)));
    $("guides").setAttribute("opacity",String(1-alpha.evidence*.75));
    updateEvidence();evGroup.setAttribute("opacity",alpha.evidence);
    evGroup.setAttribute("aria-hidden","true");
    entityGroup.querySelectorAll(".hit-node").forEach(g=>{
      const focused=g.dataset.id===selectedEntity;
      g.querySelector(".focus-target").setAttribute("stroke",focused?"#b5e6de":"#45606e");
      g.querySelector(".focus-target").setAttribute("stroke-width",focused?"1.8":"1");
      g.setAttribute("opacity",activeLevel===2&&!focused?".38":"1");
    });
    $("zoom-label").textContent=S.levels[activeLevel];
    $("coordinate-value").textContent=view.zoom.toFixed(2)+"×";
    document.querySelectorAll(".level").forEach(b=>b.setAttribute("aria-pressed",String(Number(b.dataset.level)===activeLevel)));
    $("zoom-out").disabled=view.zoom<=S.minZoom+.001;$("zoom-in").disabled=view.zoom>=S.maxZoom-.001;
    const detail=selectedEntity?entityById.get(selectedEntity)?.name:selectedDomain?groupById.get(selectedDomain)?.name:"";
    $("visible-count").textContent=activeLevel===0?"5 domains":activeLevel===1?"15 entities · 14 links":"Entity + evidence";
    $("selection-text").textContent=activeLevel===0?"Select a research domain":detail||"Explore entity relationships";
    const v=$("mini-view");v.setAttribute("x",view.cx-width/(2*k));v.setAttribute("y",view.cy-height/(2*k));
    v.setAttribute("width",width/k);v.setAttribute("height",height/k);
    inspect();
  }
  function syncSelection(){
    const level=S.levelAt(view.zoom);
    if(level===0){selectedDomain=null;selectedEntity=null;}
    else if(level===1){
      selectedEntity=null;
      selectedDomain=S.domains.reduce((a,b)=>Math.hypot(a.x-view.cx,a.y-view.cy)<=Math.hypot(b.x-view.cx,b.y-view.cy)?a:b).id;
    }else{
      const e=S.nearestEntity(view.cx,view.cy);
      selectedEntity=e.id;selectedDomain=e.domain;
    }
  }
  function cancel(){if(frame)cancelAnimationFrame(frame);frame=0;}
  function animateTo(target){
    cancel();
    if(reduced){view=target;render();return;}
    const start={...view},t0=performance.now(),duration=430;
    const tick=now=>{
      const t=Math.min(1,(now-t0)/duration),q=1-Math.pow(1-t,3);
      view={cx:start.cx+(target.cx-start.cx)*q,cy:start.cy+(target.cy-start.cy)*q,zoom:start.zoom+(target.zoom-start.zoom)*q};
      render();
      if(t<1)frame=requestAnimationFrame(tick);else frame=0;
    };frame=requestAnimationFrame(tick);
  }
  function focusDomain(d){selectedDomain=d.id;selectedEntity=null;animateTo({cx:d.x,cy:d.y,zoom:1.66});}
  function focusEntity(e){selectedDomain=e.domain;selectedEntity=e.id;animateTo({cx:e.x+68,cy:e.y,zoom:2.83});}
  function reset(){selectedDomain=null;selectedEntity=null;animateTo({cx:500,cy:310,zoom:1});}
  function changeLevel(level){
    if(level===0)reset();
    else if(level===1){
      let d=groupById.get(selectedDomain);
      if(!d)d=S.domains.reduce((a,b)=>Math.hypot(a.x-view.cx,a.y-view.cy)<Math.hypot(b.x-view.cx,b.y-view.cy)?a:b);
      focusDomain(d);
    }else{
      const e=entityById.get(selectedEntity)||S.nearestEntity(view.cx,view.cy,selectedDomain);
      focusEntity(e);
    }
  }
  function resize(){
    width=wrap.clientWidth;height=wrap.clientHeight;
    svg.setAttribute("viewBox",`0 0 ${width} ${height}`);
    base=Math.min(width/1040,height/735);
    render();
  }
  function localPoint(event){const r=svg.getBoundingClientRect();return {x:event.clientX-r.left,y:event.clientY-r.top};}
  function zoomBy(mult,point={x:width/2,y:height/2}){
    cancel();
    const before=S.levelAt(view.zoom);
    view=S.zoomAt(view,view.zoom*mult,point,base,width,height);
    const after=S.levelAt(view.zoom);
    if(after!==before){
      if(after===2){const f=S.unproject(point,view,base,width,height),e=S.nearestEntity(f.x,f.y);selectedEntity=e.id;selectedDomain=e.domain;}
      else if(after===1){const f=S.unproject(point,view,base,width,height);selectedDomain=S.nearestEntity(f.x,f.y).domain;selectedEntity=null;}
      else syncSelection();
    }
    render();
  }
  svg.addEventListener("wheel",e=>{e.preventDefault();zoomBy(Math.exp(-Math.max(-110,Math.min(110,e.deltaY*(e.deltaMode===1?16:1)))*.0031),localPoint(e));},{passive:false});
  function touchGeometry(){
    const [a,b]=[...touches.values()];
    return {mid:{x:(a.x+b.x)/2,y:(a.y+b.y)/2},distance:Math.max(1,Math.hypot(a.x-b.x,a.y-b.y))};
  }
  svg.addEventListener("pointerdown",e=>{
    if(e.button!==0)return;
    if(e.pointerType==="touch"){
      touches.set(e.pointerId,localPoint(e));
      if(touches.size===2){
        cancel();drag=null;const geom=touchGeometry();
        pinch={...geom,old:{...view},anchor:S.unproject(geom.mid,view,base,width,height)};
        for(const id of touches.keys())try{svg.setPointerCapture(id);}catch{}
        suppressClickUntil=performance.now()+500;
        return;
      }
      if(touches.size>2)return;
    }
    if(e.target.closest(".hit-node"))return;
    cancel();drag={id:e.pointerId,start:localPoint(e),old:{...view}};
    svg.setPointerCapture(e.pointerId);svg.classList.add("panning");
  });
  svg.addEventListener("pointermove",e=>{
    if(touches.has(e.pointerId))touches.set(e.pointerId,localPoint(e));
    if(pinch&&touches.size>=2){
      const g=touchGeometry(),oldLevel=S.levelAt(view.zoom),z=S.clamp(pinch.old.zoom*g.distance/pinch.distance,S.minZoom,S.maxZoom),k=base*z;
      view={zoom:z,cx:pinch.anchor.x-(g.mid.x-width/2)/k,cy:pinch.anchor.y-(g.mid.y-height/2)/k};
      if(S.levelAt(z)!==oldLevel)syncSelection();
      suppressClickUntil=performance.now()+500;render();return;
    }
    if(!drag||drag.id!==e.pointerId)return;
    const p=localPoint(e),k=base*view.zoom;
    view={...drag.old,cx:drag.old.cx-(p.x-drag.start.x)/k,cy:drag.old.cy-(p.y-drag.start.y)/k};
    render();
  });
  function endDrag(e){
    touches.delete(e.pointerId);
    if(pinch){if(touches.size<2){pinch=null;syncSelection();render();}suppressClickUntil=performance.now()+500;}
    if(!drag||drag.id!==e.pointerId)return;
    drag=null;svg.classList.remove("panning");syncSelection();render();
  }
  svg.addEventListener("pointerup",endDrag);svg.addEventListener("pointercancel",endDrag);
  $("zoom-in").addEventListener("click",()=>zoomBy(1.26));$("zoom-out").addEventListener("click",()=>zoomBy(1/1.26));
  $("fit").addEventListener("click",reset);$("home").addEventListener("click",e=>{e.preventDefault();reset();});
  document.querySelectorAll(".level").forEach(b=>b.addEventListener("click",()=>changeLevel(Number(b.dataset.level))));
  const query=$("query"),results=$("results");
  query.setAttribute("aria-controls","results");query.setAttribute("aria-expanded","false");
  function closeResults(){results.hidden=true;query.setAttribute("aria-expanded","false");}
  function selectResult(item){query.value="";closeResults();if(item.kind==="domain")focusDomain(groupById.get(item.id));else focusEntity(entityById.get(item.id));}
  function showResults(){
    const matches=S.search(query.value);results.replaceChildren();
    results.hidden=!query.value.trim();query.setAttribute("aria-expanded",String(!results.hidden));if(results.hidden)return;
    if(!matches.length){html("p","","No matching fictional entities.",results);return;}
    matches.forEach(item=>{
      const b=html("button","",item.name,results);b.setAttribute("role","option");b.type="button";
      html("small","",item.kind==="domain"?"Research domain":groupById.get(item.domain).name, b);
      b.addEventListener("click",()=>selectResult(item));
    });
  }
  query.addEventListener("input",showResults);query.addEventListener("focus",showResults);
  query.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();const first=S.search(query.value)[0];if(first)selectResult(first);}if(e.key==="Escape"){closeResults();query.blur();}if(e.key==="ArrowDown"){e.preventDefault();results.querySelector("button")?.focus();}});
  results.addEventListener("keydown",e=>{
    if(e.key==="Escape"){e.stopPropagation();closeResults();query.focus();}
    else if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();e.stopPropagation();const options=[...results.querySelectorAll("button")],i=options.indexOf(document.activeElement);options[(i+(e.key==="ArrowDown"?1:-1)+options.length)%options.length]?.focus();}
  });
  document.addEventListener("click",e=>{if(!e.target.closest(".search-wrap"))closeResults();});
  document.addEventListener("keydown",e=>{
    if(["INPUT","TEXTAREA"].includes(e.target.tagName)||e.target.isContentEditable||e.ctrlKey||e.metaKey||e.altKey)return;
    if(e.key==="/"){e.preventDefault();query.focus();return;}
    if(e.key==="+"||e.key==="="){e.preventDefault();zoomBy(1.25);}
    else if(e.key==="-"){e.preventDefault();zoomBy(.8);}
    else if(e.key==="Home"||e.key==="Escape"){e.preventDefault();reset();}
    else if(e.key.startsWith("Arrow")&&!e.target.closest("button,[role=button]")){
      cancel();const delta=60/(base*view.zoom);if(e.key==="ArrowLeft")view.cx-=delta;if(e.key==="ArrowRight")view.cx+=delta;
      if(e.key==="ArrowUp")view.cy-=delta;if(e.key==="ArrowDown")view.cy+=delta;e.preventDefault();syncSelection();render();
    }
  });
  build();new ResizeObserver(resize).observe(wrap);resize();
})();
