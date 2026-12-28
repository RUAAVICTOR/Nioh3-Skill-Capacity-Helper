/* Run with node test_slots.cjs. Exercise the shipped selection code without accessing saves. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const js = fs.readFileSync(__dirname + '/index.html', 'utf8').split('<script>').pop().split('</script>')[0];
const extract = (from, to) => js.slice(js.indexOf(from), js.indexOf(to, js.indexOf(from)));
const controls = {};
const $ = key => controls[key] ??= {
  classList: {toggle() {}},
  replaceChildren(first) { this.options = [first]; },
  add(option) { this.options.push(option); }
};
class Option { constructor(text, value) { Object.assign(this, {text, value}); } }
const make = (values, held, count) => ({
  summary: ['common','samurai','ninja'].map((category, i) => ({
    category, total:values[i], base:10, added:values[i]-10, notes_held:held[i]
  })),
  map_points: Array.from({length:count}, (_, i) => ({object_id:i+1, opened:true}))
});
const early = make([17,18,18],[0,3,0],16);
const late = make([49,47,46],[0,0,1],66);
let saves = {first:early,second:late};
let live = {connected:true,pid:1,capacity:late.summary,bag_notes:{common:0,samurai:0,ninja:1},
  live_picked_ids:late.map_points.map(p => p.object_id).reverse()};
async function fetch(url, opts) {
  const body = url === '/api/saves' ? {saves:Object.keys(saves).map(path => ({path,modified:'2026-01-01 12:00'}))} :
    url === '/api/live/status' ? live : saves[JSON.parse(opts.body).path];
  return {ok:!!body,json:async()=>body};
}
const api = new Function('$','fetch','Option', [
  'let selectedPointId, zoomedPointId; function renderAll(){} function populateEraSelect(){} function showError(){} function showToast(){} function renderSummaryCards(){} function renderMapTab(){}',
  extract('let DATA = null','let MAP_CFG'),
  extract('function chooseSlot','async function loadSaveFile'),
  'return {scanSlots, refreshLive, state:()=>[localPath,LIVE.connected,matchBlock], external:()=>{automatic=false; localPath="";baseline=null;}}'
].join('\n'))($,fetch,Option);
(async () => {
  await api.scanSlots();
  assert.deepEqual(api.state(),['second',true,'']);
  assert.match($('saveSelect').options[0].text,/共49 武47 忍46.*2026-01-01 12:00/);
  await api.scanSlots('first',true);
  await api.refreshLive();
  assert.deepEqual(api.state(),['first',false,'']);
  saves.first=late;
  await api.scanSlots();
  assert.match(api.state()[2],/多份匹配/);
  assert.equal(api.state()[1],false);
  await api.scanSlots('second',true);
  assert.equal(api.state()[1],true);
  saves.first=null;
  await api.scanSlots();
  assert.equal(api.state()[1],false);
  assert.match(api.state()[2],/读取失败/);
  saves.first=early;
  live.live_picked_ids[0]=12345;
  await api.scanSlots();
  assert.match(api.state()[2],/无匹配/);
  live.live_picked_ids[0]=66;
  live.bag_notes.ninja=2;
  await api.scanSlots();
  assert.equal(api.state()[1],false);
  live.bag_notes.ninja=1;
  live.connected=false;
  await api.scanSlots();
  assert.equal(api.state()[1],false);
  live.connected=true;
  await api.refreshLive();
  assert.deepEqual(api.state(),['second',true,'']);
  api.external();
  await api.refreshLive();
  assert.equal(api.state()[1],false);
  saves={};
  await api.scanSlots();
  assert.equal(api.state()[1],false);
  console.log('Slot matching and read-only fallback passed');
})().catch(e=>{console.error(e);process.exitCode=1;});
