'use strict';
const test=require('node:test'), assert=require('node:assert/strict');
const {fit,predict,features,radius,loadCSV,pairedInterval,train,nextDay}=require('./engine');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const days=Array.from({length:380},(_,d)=>({weekday:d%7,average:d,rows:Array.from({length:24},(_,h)=>[d+h,2*d+h,500-d])}));
test('Ridge solution matches closed-form one-feature optimum',()=>{
  const [beta]=fit([[1,-1],[1,1]],[1,5],[2]);
  assert.ok(Math.abs(predict(beta,[1,3])-6)<1e-10);
});
test('constant feature and negative intercept',()=>{
  const [beta]=fit([[1,4],[1,4]],[-4,-2],[0.1]);
  assert.ok(Math.abs(predict(beta,[1,4])+3)<1e-12);
});
test('delivery prices and future covariates cannot change price-only prediction',()=>{
  const copy=structuredClone(days),d=374;
  for(const day of copy.slice(d)) for(const row of day.rows) row.fill(9000);
  const first=train(days,d,[[1],[1]]),second=train(copy,d,[[1],[1]]);
  assert.deepEqual(first,second);
  assert.deepEqual(features(days,d,0,false),features(copy,d,0,false));
  assert.notDeepEqual(features(days,d,0,true),features(copy,d,0,true));
  const later=structuredClone(days);later[d].rows[0][0]=-99999;
  assert.deepEqual(features(later,d,0,true),features(days,d,0,true));
});
test('lags and weekday features use correct delivery slots',()=>{
  const x=features(days,70,23,false);
  assert.deepEqual(x.slice(0,5),[1,92,91,86,69]);assert.equal(x.length,11);
});
test('prior-error interval rank and warmup',()=>{
  assert.equal(radius(Array(59).fill(1)),null);
  assert.equal(radius(Array.from({length:90},(_,i)=>i+1)),82);
});
test('paired bootstrap is reproducible on hand-computable losses',()=>{
  assert.deepEqual(pairedInterval(Array(40).fill(-1.5),7),[-1.5,-1.5]);
});
test('parser rejects missing values and duplicate timestamps',()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'epf-')),file=path.join(dir,'bad.csv');
  try {
    const header=',Price,Ampirion Load Forecast,PV+Wind Forecast\n';
    for(const data of ['2012-01-09 00:00:00,1,,3','2012-01-09 00:00:00,1,2,3\n2012-01-09 00:00:00,1,2,3']){
      fs.writeFileSync(file,header+data);assert.throws(()=>loadCSV(file));
    }
  }finally{fs.unlinkSync(file);fs.rmdirSync(dir);}
});
test('packaged forecast returns 24 finite intervals after training history', { skip: !fs.existsSync(path.join(__dirname,'results','model.json')) },()=>{
  const output=nextDay(path.join(__dirname,'results','model.json'));
  assert.equal(output.delivery_date,'2018-01-01');assert.equal(output.rows.length,24);
  assert.ok(output.rows.every(r=>Number.isFinite(r.price_only)&&r.lower90<=r.price_only&&r.price_only<=r.upper90));
});
test('independently recompute holdout MAE from every unique prediction', { skip: !fs.existsSync(path.join(__dirname,'results','predictions.csv')) || !fs.existsSync(path.join(__dirname,'results','metrics.json')) },()=>{
  const root=path.join(__dirname,'results');
  const lines=fs.readFileSync(path.join(root,'predictions.csv'),'utf8').trim().split(/\r?\n/).slice(1);
  const metrics=JSON.parse(fs.readFileSync(path.join(root,'metrics.json')));
  const losses=[0,0,0,0],keys=new Set();
  for(const line of lines){
    const fields=line.split(',');
    keys.add(fields[0]+' '+fields[1]);
    losses.forEach((_,i)=>losses[i]+=Math.abs(Number(fields[3+i])-Number(fields[2])));
  }
  assert.equal(keys.size,8760);assert.equal(lines.length,8760);
  ['yesterday','last_week','ridge_prices','ridge_fundamentals'].forEach((name,i)=>{
    assert.ok(Math.abs(losses[i]/8760-metrics.models[name].overall.mae)<1e-9);
  });
});

