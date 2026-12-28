// Run with node tests/regression.cjs. No packages or external calls.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const read=name=>fs.readFileSync(path.join(__dirname,'..',name),'utf8');
const context=vm.createContext({window:{},Intl,Date});
for(const f of ['assets/plan-v7.js','assets/core-v7.js','assets/app-v9.js','sw.js'])new vm.Script(read(f),{filename:f});
for(const f of ['assets/plan-v7.js','assets/core-v7.js'])vm.runInContext(read(f),context);
const {NordCore:c,NORD_PLAN:p}=context.window;
assert.ok(p.length>=2);
for(let i=0;i<p.length;i++){
  const d=p[i];
  assert.ok(d.place&&Number.isFinite(d.lat)&&Number.isFinite(d.lon));
  if(i)assert.equal(d.date,c.addDays(p[i-1].date,1));
  if(d.unplanned){assert.ok(i>0);assert.equal(d.place,p[i-1].place);assert.equal(d.steps.length,0);assert.ok(!d.ferry);}
}
assert.equal(c.n(null),null);assert.equal(c.n(''),null);assert.equal(c.n(0),0);assert.equal(c.n('0'),0);assert.equal(c.n('bad'),null);
assert.equal(c.addDays('2027-01-31',1),'2027-02-01');
const items=[{id:1,key:'a'},{id:2,key:'b'},{id:3,key:'a'}];
assert.equal(c.prioritise(items,2)[0].id,2);assert.equal(items[0].id,1);
assert.equal(c.uniqueBy(items,x=>x.key).length,2);assert.equal(c.groupBy(items,x=>x.key)[0].length,2);
const html=read('index.html'),sw=read('sw.js');
for(const m of html.matchAll(/(?:href|src)="\.\/(assets\/[^"]+)"/g)){
  assert.ok(fs.existsSync(path.join(__dirname,'..',m[1])),m[1]);
  assert.ok(sw.includes('./'+m[1]),'offline asset '+m[1]);
}
assert.ok(!html.includes('data:image/png;base64,'));
console.log('Nord regression checks passed');

// Offline startup and both selectors. Lightweight DOM harness deliberately does not emulate rendering.
const makeElement=()=>({innerHTML:'',textContent:'',open:false,dataset:{},attrs:{},listeners:{},setAttribute(k,v){this.attrs[k]=String(v)},addEventListener(k,f){this.listeners[k]=f},querySelector(){return null},querySelectorAll(){return []},scrollIntoView(){}});
const elements=new Map(),element=id=>{if(!elements.has(id))elements.set(id,makeElement());return elements.get(id)};
const mem=new Map();
const doc={getElementById:element,querySelector:()=>null,documentElement:{dataset:{}},addEventListener(){},hidden:false};
const win={matchMedia:q=>({matches:q.includes('820px'),addEventListener(){}}),addEventListener(){}};
const ui=vm.createContext({window:win,document:doc,navigator:{onLine:false},location:{protocol:'http:'},
  localStorage:{getItem:k=>mem.get(k)??null,setItem:(k,v)=>mem.set(k,v),removeItem:k=>mem.delete(k)},
  matchMedia:win.matchMedia,Intl,Date,URL,URLSearchParams,console,requestAnimationFrame:()=>1});
for(const f of ['assets/plan-v7.js','assets/core-v7.js','assets/app-v9.js'])vm.runInContext(read(f),ui,{filename:f});
assert.equal((element('timeline').innerHTML.match(/class="day-card/g)||[]).length,p.length);
assert.ok(element('sideDetail').innerHTML.includes('<h2 tabindex="-1">'));
assert.ok(element('sideDetail').innerHTML.includes('https://aura.studiozes.nl/'));
assert.match(element('sideDetail').innerHTML,/Open route|Open kaart/);
assert.ok(element('sideDetail').innerHTML.includes('Wegstatus'));
assert.ok(element('sideDetail').innerHTML.includes('Geen opgeslagen weersverwachting'));
assert.ok(!read('assets/app-v9.js').includes('services.swpc.noaa.gov'));
const selectedIndex=p.findIndex(d=>!d.unplanned&&d.place!=='Schijndel'&&d.ferry!=='stena');
assert.ok(selectedIndex>=0);
const selectedId='trip-'+selectedIndex;
element('stage-select').listeners.change({target:{value:selectedId}});
assert.ok(element('sideDetail').innerHTML.includes('<h2 tabindex="-1">'+p[selectedIndex].place+'</h2>'));
assert.ok(element('stage-select').innerHTML.includes('value="'+selectedId+'" selected'));
assert.ok(element('sideDetail').innerHTML.includes('Booking'));
assert.ok(element('sideDetail').innerHTML.includes('data-stay-date'));
element('mode-preview').listeners.click();
assert.ok(element('mode-preview').attrs['aria-pressed']==='true');
assert.ok(element('stage-select').innerHTML.includes('preview-0'));
element('mode-trip').listeners.click();
assert.ok(element('timeline').innerHTML.includes('trip-'+(p.length-1)));
assert.ok(element('sideDetail').innerHTML.includes('aura-link'));
console.log('KFE: offline startup, selection, itinerary, source links and AURA separation passed');

const gapIndex=p.findIndex(d=>d.unplanned);
if(gapIndex>=0){
  element('stage-select').listeners.change({target:{value:'trip-'+gapIndex}});
  assert.ok(element('sideDetail').innerHTML.includes('Nog niet gepland'));
  assert.ok(element('sideDetail').innerHTML.includes('alleen een referentie'));
  assert.ok(element('sideDetail').innerHTML.includes('Open kaart'));
  assert.ok(element('sideDetail').innerHTML.includes('data-stay-date'));
}

const northIndex=p.findIndex(d=>!d.fromUncertain&&d.from==='Tromsø'&&d.place==='Honningsvåg'&&d.steps.includes('Alta'));
if(northIndex>=0){
  element('stage-select').listeners.change({target:{value:'trip-'+northIndex}});
  assert.ok(element('sideDetail').innerHTML.includes('Kvænangsfjellet'));
  assert.ok(element('sideDetail').innerHTML.includes('Sennalandet'));
}
