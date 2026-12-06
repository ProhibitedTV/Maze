// Exercise the actual inline overlay script with a dependency-free DOM harness.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
class Node {
  constructor(){this.hidden=false;this.children=[];this.textContent='';this.className='';}
  append(...n){this.children.push(...n);}
  replaceChildren(...n){this.children=n;}
  setAttribute(k,v){this[k]=v;}
  getContext(){return new Proxy({}, {get:()=>()=>{},set:()=>true});}
}
const nodes=new Map();
const el=id=>{if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id);};
for(const id of ['mapbox','poll','world-reveal','archive','events','community','highlight'])el(id).hidden=true;
const timers=new Map();let timer=0;
const context=vm.createContext({document:{getElementById:el,createElement:()=>new Node()},
  setTimeout:(fn,delay)=>{timers.set(++timer,{fn,delay});return timer;},
  clearTimeout:id=>timers.delete(id),console,AbortController});
const source=fs.readFileSync('overlay.html','utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
vm.runInContext(source.replace(/\bpoll\(\);\s*$/,''),context);
const state={world:'tower',chapter:7,cleared:6,relics:9,distance:620,phase:'walk',floor:1,
 discovered:30,dead_ends:2,map:{radius:12,cells:[[0,0]],position:[0,0],yaw:0},
 events:[{text:'Reached floor 2',kind:'world'}],
 community:{round:2,completed:1,goals:[{name:'Relics discovered',progress:2,target:5}]},
 archive:{cleared:6,unique_relics:9,collection:{rare:1},milestones:[]},
 highlights:{status:'ready',accepted:0,skipped:0},
 poll:{chapter:7,options:['classic','twilight','mall'],selected:null,source:'chat',connected:true,votes:[2,5,1]}};
function draw(overrides={}){context.state={...state,...overrides};vm.runInContext('draw(state)',context);}
draw();
assert.equal(el('standby').hidden,true);
assert.match(el('status').textContent,/FLOOR 2 \/ 2/);
assert.equal(el('community').hidden,false);
assert.equal(el('community').children.length,2);
assert.match(el('pollstatus').textContent,/!maze 7 1, 2 or 3/);
assert.match(el('choices').children[1].className,/leading/);
assert.equal(el('world-reveal').hidden, true);
draw({poll:{...state.poll,votes:[5,5,1]}});
assert.ok(el('choices').children.every(n=>!n.className.includes('leading')));
assert.match(el('pollstatus').textContent,/tied/);
draw({poll:{...state.poll,connected:false}});
assert.ok(el('choices').children.every(n=>!n.className.includes('leading')));
assert.match(el('pollstatus').textContent,/offline/);
draw({poll:{...state.poll,source:'operator',connected:false,votes:null}});
assert.match(el('pollstatus').textContent,/host/);
draw({poll:{...state.poll,selected:'mall'}});
assert.match(el('pollstatus').textContent,/Audience pick: MALL/);
draw({chapter:8,world:'observatory',floor:null,poll:null});
assert.equal(el('poll').hidden,true);
assert.equal(el('world-reveal').hidden,false);
assert.match(el('reveal-label').textContent,/SECRET WORLD/);
const reveal=[...timers.values()].find(t=>t.delay===3800);
assert.ok(reveal);reveal.fn();
assert.equal(el('world-reveal').hidden,true);
vm.runInContext('showWaiting()',context);
assert.equal(el('standby').hidden,false);
for(const id of ['poll','highlight','archive','mapbox','events','community','world-reveal'])assert.equal(el(id).hidden,true,id);
draw({chapter:9,world:'mall',floor:null});
assert.equal(el('standby').hidden,true);
assert.equal(el('world-reveal').hidden,true);
assert.equal(el('community').hidden,false);
assert.equal(el('poll').hidden,false);
console.log('Overlay smoke: floor, goals, voting, chapter reveal, offline and recovery passed');
