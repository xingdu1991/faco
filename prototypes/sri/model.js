/* SRI-01 fixture: intentionally fictional, no FACO production inputs. */
(function(root, factory){
  const model = factory();
  if (typeof module === "object" && module.exports) module.exports = model;
  else root.SRI = model;
})(typeof globalThis !== "undefined" ? globalThis : this, function(){
  "use strict";
  const domains = [
    {id:"energy", name:"Energy", x:185,y:170, color:"#e3bd82", description:"Power sources and electricity delivery."},
    {id:"compute", name:"Compute", x:790,y:160, color:"#90bdde", description:"Accelerators, capacity and interconnect."},
    {id:"infra", name:"Infrastructure", x:500,y:310, color:"#85d6c9", description:"Sites and physical facilities."},
    {id:"org", name:"Organizations", x:200,y:470, color:"#c5a9df", description:"Research organizations and operators."},
    {id:"models", name:"Models", x:795,y:465, color:"#d6b2a4", description:"Training runs and computational demand."}
  ];
  const rows = [
    ["grid","energy","Cedar Grid","reported","220 MW","Contracted power","Fictional utility allocation in the demo scenario.",-93,-38],
    ["solar","energy","Solstice Solar","estimate","85 MW","Peak output","Illustrative variable renewable generation.",79,-42],
    ["buffer","energy","Aurora Storage","hypothesis","2.5 h","Buffer duration","Illustrative hypothesis about backup duration.",-5,63],
    ["accelerators","compute","Atlas Array","estimate","18k","Accelerators","Illustrative installed accelerator estimate, not a physical inventory.",-92,-40],
    ["fabric","compute","Lattice Fabric","reported","400 Gb/s","Link speed","Fictional reported network specification.",82,-35],
    ["util","compute","Orion Pool","hypothesis","68%","Utilization","Hypothetical estimate for workload scheduling.",-7,64],
    ["north","infra","Northstar Campus","estimate","180 MW","Site capacity","Illustrative nameplate site capacity; not allocated compute.",-110,-55],
    ["west","infra","Aster Facility","reported","90 MW","Site capacity","Fictional capacity reported in a synthetic record.",110,-50],
    ["south","infra","Polaris Annex","hypothesis","Q4","Expansion window","Hypothetical facility expansion timing.",0,64],
    ["lab","org","Meridian Research","reported","Lab","Organization type","Fictional research organization in the demo.",-94,-42],
    ["operator","org","Kepler Systems","reported","Operator","Organization type","Fictional infrastructure operator.",86,-40],
    ["partner","org","Kestrel Partners","hypothesis","Draft","Relationship stage","Illustrative collaboration hypothesis.",0,66],
    ["training","models","Vela Run","estimate","2.1e25","Training FLOP","Synthetic model training compute estimate.",-93,-40],
    ["model","models","Aquila Model","reported","Research","Model stage","Fictional research-model record.",83,-36],
    ["demand","models","Horizon Demand","hypothesis","1.7×","Demand scenario","Illustrative compute demand scenario, not a forecast.",0,64]
  ];
  const entities = rows.map(([id,domain,name,status,value,metric,description,dx,dy])=>{
    const parent = domains.find(d=>d.id===domain);
    return {id,domain,name,status,value,metric,description,x:parent.x+dx,y:parent.y+dy,
      evidence:[{id:"SIM-"+id.toUpperCase()+"-01",type:status,title:status==="reported"?"Synthetic source record":status==="estimate"?"Illustrative calculation":"Research hypothesis",description, date:"Fictional snapshot / T0"},
                {id:"SIM-"+id.toUpperCase()+"-02",type:"hypothesis",title:"Verification question",description:"What independent source and scope would be required to test this claim?",date:"Not acquired"}]};
  });
  const links = [
    ["grid","north","reported"],["solar","west","estimate"],["buffer","south","hypothesis"],
    ["north","accelerators","estimate"],["west","fabric","reported"],["south","util","hypothesis"],
    ["lab","north","reported"],["operator","west","reported"],["partner","south","hypothesis"],
    ["accelerators","training","estimate"],["fabric","model","reported"],["util","demand","hypothesis"],
    ["lab","training","reported"],["partner","demand","hypothesis"]
  ];
  const domainLinks = [["energy","infra"],["infra","compute"],["org","infra"],["models","compute"],["org","models"]];
  const levels = ["ECOSYSTEM","ENTITIES","EVIDENCE"];
  const minZoom=.65,maxZoom=4.0, thresholds=[1.28,2.32];
  const clamp=(v,min,max)=>Math.min(max,Math.max(min,v));
  const levelAt=zoom=>zoom<thresholds[0]?0:zoom<thresholds[1]?1:2;
  function smooth(a,b,x){const t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t);}
  function layers(zoom){return {macro:1-smooth(1.11,1.44,zoom),entity:smooth(1.10,1.43,zoom),evidence:smooth(2.11,2.53,zoom)};}
  function scaleAt(view, base){return view.zoom*base;}
  function project(point, view, base, width, height){const k=scaleAt(view,base);return{x:(point.x-view.cx)*k+width/2,y:(point.y-view.cy)*k+height/2};}
  function unproject(point,view,base,width,height){const k=scaleAt(view,base);return{x:view.cx+(point.x-width/2)/k,y:view.cy+(point.y-height/2)/k};}
  function zoomAt(view,zoom,anchor,base,width,height){
    const point=unproject(anchor,view,base,width,height);
    const z=clamp(zoom,minZoom,maxZoom), k=z*base;
    return {zoom:z,cx:point.x-(anchor.x-width/2)/k,cy:point.y-(anchor.y-height/2)/k};
  }
  function nearestEntity(x,y,domainId){const candidates=domainId?entities.filter(e=>e.domain===domainId):entities;
    return candidates.reduce((a,b)=>Math.hypot(a.x-x,a.y-y)<=Math.hypot(b.x-x,b.y-y)?a:b);}
  function search(query){const q=query.trim().toLowerCase();if(!q)return[];return [...domains.map(d=>({...d,kind:"domain"})),...entities.map(e=>({...e,kind:"entity"}))].filter(e=>(e.name+" "+e.description+" "+(e.metric||"")).toLowerCase().includes(q)).slice(0,8);}
  return {domains,entities,links,domainLinks,levels,minZoom,maxZoom,thresholds,clamp,levelAt,layers,project,unproject,zoomAt,nearestEntity,search};
});
