import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const html=fs.readFileSync(new URL('../Dashboard.html',import.meta.url),'utf8');
const script=html.match(/<script>([\s\S]*?)<\/script>/)?.[1];
assert.ok(script,'inline dashboard script exists');
const ids=['executive','operations','customer','commercial'];
const sections=Object.fromEntries(ids.map(id=>[id,{id,innerHTML:'',classList:{values:new Set(id==='executive'?['active']:[]),add(x){this.values.add(x)},remove(x){this.values.delete(x)},contains(x){return this.values.has(x)}}}]));
const handlers={};
const buttons=ids.map(id=>({dataset:{tab:id},classList:{values:new Set(id==='executive'?['active']:[]),add(x){this.values.add(x)},remove(x){this.values.delete(x)},contains(x){return this.values.has(x)}},addEventListener:(event,fn)=>handlers[id]=fn}));
const document={querySelector:selector=>sections[selector.slice(1)],querySelectorAll:selector=>selector==='.tabs button'?buttons:[...buttons,...Object.values(sections)],getElementById:id=>sections[id]};
vm.runInNewContext(script,{document});
assert.ok(sections.executive.innerHTML.includes('Monthly merchandise sales'));
assert.ok(sections.operations.innerHTML.includes('Review score by delivery outcome'));
assert.ok(sections.customer.innerHTML.includes('RFM scoring guide'));
assert.ok(sections.commercial.innerHTML.includes('Top product categories'));
for(const id of ids){handlers[id]();assert.ok(buttons.find(b=>b.dataset.tab===id).classList.contains('active'),`${id} tab activates`);assert.ok(sections[id].classList.contains('active'),`${id} page activates`);}
console.log('PASS: all four dashboard pages render and tab navigation switches page state.');
