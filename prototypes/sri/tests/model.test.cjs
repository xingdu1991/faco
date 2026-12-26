const test=require("node:test");
const assert=require("node:assert/strict");
const S=require("../model.js");

test("fixture has unique IDs, valid provenance categories, no real dataset references",()=>{
  const ids=new Set(S.entities.map(e=>e.id)); assert.equal(ids.size,15);
  const domains=new Set(S.domains.map(d=>d.id)); assert.equal(domains.size,5);
  const recordIds=new Set();
  for(const e of S.entities){
    assert(domains.has(e.domain)); assert(["reported","estimate","hypothesis"].includes(e.status));
    assert(Number.isFinite(e.x)&&Number.isFinite(e.y));
    assert(e.evidence.every(r=>r.id.startsWith("SIM-")));
    e.evidence.forEach(r=>{assert(!recordIds.has(r.id));recordIds.add(r.id);});
  }
  assert.equal(recordIds.size,30);
  for(const d of domains)assert.equal(S.entities.filter(e=>e.domain===d).length,3);
  for(const [a,b,status] of S.links){assert(ids.has(a)&&ids.has(b)&&a!==b);assert(["reported","estimate","hypothesis"].includes(status));}
  for(const [a,b] of S.domainLinks)assert(domains.has(a)&&domains.has(b));
});
test("zoom altitude switches at thresholds and transitions are continuous",()=>{
  assert.deepEqual([1,1.28,2.32,3].map(S.levelAt),[0,1,2,2]);
  assert.deepEqual(S.layers(1),{macro:1,entity:0,evidence:0});
  assert.deepEqual(S.layers(3),{macro:0,entity:1,evidence:1});
  let old=S.layers(.65);
  for(let z=.66;z<=4;z+=.01){const a=S.layers(z);
    assert(a.macro<=old.macro+1e-9&&a.entity>=old.entity-1e-9&&a.evidence>=old.evidence-1e-9);
    for(const v of Object.keys(a))assert(Math.abs(a[v]-old[v])<.06);
    old=a;
  }
});
test("projection and inverse preserve any world location",()=>{
  for(const view of [{cx:500,cy:310,zoom:1},{cx:200,cy:200,zoom:2.83}]){
    for(const base of [.35,.91]){
      const point={x:178.2,y:211.7};const p=S.unproject(S.project(point,view,base,1000,690),view,base,1000,690);
      assert(Math.abs(p.x-point.x)<1e-8&&Math.abs(p.y-point.y)<1e-8);
    }
  }
});
test("cursor-anchored zoom leaves the world point fixed and clamps zoom",()=>{
  const v={cx:500,cy:310,zoom:1},anchor={x:768,y:229},base=.9,w=1000,h=650;
  const original=S.unproject(anchor,v,base,w,h);
  for(const z of [.1,1.6,2.8,10]){
    const after=S.zoomAt(v,z,anchor,base,w,h),pixel=S.project(original,after,base,w,h);
    assert(Math.abs(pixel.x-anchor.x)<1e-8&&Math.abs(pixel.y-anchor.y)<1e-8);
    assert(after.zoom>=S.minZoom&&after.zoom<=S.maxZoom);
  }
});
test("search and focal selection resolve expected entities and domains",()=>{
  assert.equal(S.search("Northstar")[0].id,"north");
  assert.equal(S.search("Energy")[0].id,"energy");
  assert.equal(S.search("unknown nonsense").length,0);
  assert.equal(S.search(" ").length,0);
  const e=S.entities.find(e=>e.id==="west");
  assert.equal(S.nearestEntity(e.x,e.y).id,"west");
  assert.equal(S.nearestEntity(1,1,"models").domain,"models");
});
