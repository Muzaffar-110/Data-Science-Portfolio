'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const DAY = 86400000;
const mean = xs => xs.reduce((a,b) => a+b,0)/xs.length;
const sum = xs => xs.reduce((a,b) => a+b,0);
const iso = time => new Date(time).toISOString().slice(0,10);
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const names = ['yesterday','last_week','ridge_prices','ridge_fundamentals'];
const alphas = [0.1,1,10];

function loadCSV(file) {
  const lines = fs.readFileSync(file,'utf8').trim().split(/\r?\n/);
  const header = lines.shift().replace(/^\uFEFF/,'');
  if (header !== ',Price,Ampirion Load Forecast,PV+Wind Forecast') throw Error('Expected original EPEX DE benchmark columns');
  const days = [];
  let previous;
  for (const line of lines) {
    const [timestamp,...values] = line.split(',');
    const t = Date.parse(timestamp.replace(' ','T')+'Z');
    if (!Number.isFinite(t) || (previous !== undefined && t-previous!==3600000)) throw Error('Invalid or discontinuous hourly grid: '+timestamp);
    if (values.length!==3 || values.some(v=>!v.trim() || !Number.isFinite(Number(v)))) throw Error('Invalid value: '+timestamp);
    const hour = new Date(t).getUTCHours();
    if (hour===0) days.push({date:iso(t),weekday:new Date(t).getUTCDay(),rows:[]});
    if (!days.length || days.at(-1).rows.length!==hour) throw Error('Incomplete day');
    days.at(-1).rows.push(values.map(Number));
    previous=t;
  }
  if (!days.length || days.at(-1).rows.length!==24) throw Error('Incomplete final day');
  for(const day of days) day.average=mean(day.rows.map(row=>row[0]));
  return days;
}
function features(days,d,h,fundamentals) {
  const x=[1,...[1,2,7].map(k=>days[d-k].rows[h][0]),days[d-1].average];
  for(let w=1;w<=6;w++) x.push(Number(days[d].weekday===w));
  if(fundamentals) x.push(...days[d].rows[h].slice(1));
  return x;
}
// Standardize nonconstant columns using training means and population deviations.
// Cholesky solves a positive definite penalized normal system (unpenalized intercept).
function fit(rows,targets,penalties) {
  const n=rows.length,p=rows[0].length;
  const center=Array(p).fill(0), scale=Array(p).fill(1);
  for(let j=1;j<p;j++){
    center[j]=mean(rows.map(x=>x[j]));
    scale[j]=Math.sqrt(mean(rows.map(x=>(x[j]-center[j])**2))) || 1;
  }
  const gram=Array.from({length:p},()=>new Float64Array(p)), rhs=new Float64Array(p);
  rows.forEach((x,i)=>{
    const z=x.map((v,j)=>(v-center[j])/scale[j]);
    for(let j=0;j<p;j++){
      rhs[j]+=z[j]*targets[i];
      for(let k=0;k<=j;k++) gram[j][k]+=z[j]*z[k];
    }
  });
  return penalties.map(alpha=>{
    const L=gram.map(row=>row.slice());
    const b=rhs.slice();
    for(let j=0;j<p;j++){
      if(j) L[j][j]+=alpha;
      for(let k=0;k<=j;k++){
        let v=L[j][k];
        for(let m=0;m<k;m++) v-=L[j][m]*L[k][m];
        L[j][k]=j===k?Math.sqrt(v):v/L[k][k];
      }
      for(let k=0;k<j;k++) b[j]-=L[j][k]*b[k];
      b[j]/=L[j][j];
    }
    for(let j=p-1;j>=0;j--){
      for(let k=j+1;k<p;k++) b[j]-=L[k][j]*b[k];
      b[j]/=L[j][j];
    }
    const beta=Array.from(b,(v,j)=>v/scale[j]);
    beta[0]-=sum(beta.map((v,j)=>v*center[j]));
    if(!beta.every(Number.isFinite)) throw Error('Invalid fit');
    return beta;
  });
}
const predict=(beta,x)=>sum(beta.map((v,j)=>v*x[j]));
function train(days,d,penalties) {
  const start=Math.max(7,d-730);
  if(d-start<365) throw Error('Insufficient training history');
  return penalties.map((grid,track)=>Array.from({length:24},(_,h)=>{
    const xs=[],ys=[];
    for(let i=start;i<d;i++){
      xs.push(features(days,i,h,track===1));
      ys.push(days[i].rows[h][0]);
    }
    return fit(xs,ys,grid);
  }));
}
function replay(days,year,grid,visit) {
  let model;
  for(let d=0;d<days.length;d++){
    const day=days[d];
    if(+day.date.slice(0,4)!==year) continue;
    if(!model || day.weekday===1) model=train(days,d,grid);
    for(let h=0;h<24;h++){
      const forecasts=model.map((hours,k)=>hours[h].map(beta=>predict(beta,features(days,d,h,k===1))));
      visit(day,h,[days[d-1].rows[h][0],days[d-7].rows[h][0]],forecasts,day.rows[h][0]);
    }
  }
}
function radius(history) {
  if(history.length<60) return null;
  return history.slice().sort((a,b)=>a-b)[Math.ceil((history.length+1)*0.9)-1];
}
function pairedInterval(values,length) {
  let seed=1789;
  const next=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  const samples=[];
  for(let i=0;i<2000;i++){
    let total=0,count=0;
    while(count<values.length){
      const start=Math.floor(next()*(values.length-length+1));
      for(let j=0;j<length && count<values.length;j++,count++) total+=values[start+j];
    }
    samples.push(total/count);
  }
  samples.sort((a,b)=>a-b);
  return [samples[49],samples[1949]];
}
function save(dir,name,content){
  const target=path.join(dir,name);
  fs.writeFileSync(target+'.tmp',content);
  fs.renameSync(target+'.tmp',target);
}
function run(file,dir){
  const start=Date.now(),days=loadCSV(file);
  if(days[0].date!=='2012-01-09'||days.at(-1).date!=='2017-12-31') throw Error('Expected full DE benchmark dates');
  fs.mkdirSync(dir,{recursive:true});
  const id=hash(fs.readFileSync(file));
  if(id!=='e421cf4eb160cecfec6c7c8222e7168b3c751d0dd6771ba21401784f3f2a4565') throw Error('Unexpected benchmark checksum; obtain the original unmodified DE.csv');
  const dev={};
  for(const year of [2014,2015]){
    const loss=[alphas.map(()=>0),alphas.map(()=>0)];
    let slots=0;
    replay(days,year,[alphas,alphas],(day,h,b,forecasts,y)=>{
      slots++;
      forecasts.forEach((v,k)=>v.forEach((p,j)=>loss[k][j]+=Math.abs(p-y)));
    });
    dev[year]=loss.map(v=>v.map(x=>x/slots));
  }
  const chosen=[0,1].map(k=>alphas.map((a,i)=>({a,loss:dev[2014][k][i]+dev[2015][k][i]})).sort((a,b)=>a.loss-b.loss||b.a-a.a)[0].a);
  const lock={input_sha256:id,engine_sha256:hash(fs.readFileSync(__filename)),alphas,development_mae:dev,selected_alpha:chosen,final_year:2017};
  save(dir,'frozen.json',JSON.stringify(lock,null,2));
  const history=names.map(()=>Array.from({length:24},()=>[]));
  const scores=[],ledger=['delivery_date,hour_fixed_CET,actual,yesterday,last_week,ridge_prices,ridge_fundamentals,prices_lower90,prices_upper90,fundamentals_lower90,fundamentals_upper90'];
  const daily=[];
  const historical=days.filter(d=>d.date<'2017').flatMap(d=>d.rows.map(r=>r[0])).sort((a,b)=>a-b);
  const spike=historical[Math.ceil(0.99*historical.length)-1];
  for(const year of [2016,2017]){
    replay(days,year,chosen.map(a=>[a]),(day,h,b,f,y)=>{
      const pts=[...b,f[0][0],f[1][0]],bands=[];
      if(year===2017 && h===0) daily.push({date:day.date,errors:[0,0,0,0]});
      pts.forEach((p,k)=>{
        const historyHour=history[k][h],r=radius(historyHour),e=p-y;
        bands.push(r===null?[null,null]:[p-r,p+r]);
        if(year===2017){
          scores.push({k,h,y,e,r});
          daily.at(-1).errors[k]+=Math.abs(e)/24;
        }
        historyHour.push(Math.abs(e));
        if(historyHour.length>90) historyHour.shift();
      });
      if(year===2017) ledger.push([day.date,h,y,...pts,...bands[2],...bands[3]].join(','));
    });
  }
  function metrics(xs){
    if(!xs.length) return {n:0};
    return {n:xs.length,mae:mean(xs.map(v=>Math.abs(v.e))),rmse:Math.sqrt(mean(xs.map(v=>v.e*v.e))),bias:mean(xs.map(v=>v.e)),coverage90:mean(xs.map(v=>Number(Math.abs(v.e)<=v.r))),width90:mean(xs.map(v=>2*v.r)),interval_score:mean(xs.map(v=>2*v.r+20*Math.max(0,Math.abs(v.e)-v.r)))};
  }
  const models={};
  names.forEach((name,k)=>{
    const xs=scores.filter(v=>v.k===k);
    models[name]={overall:metrics(xs),negative:metrics(xs.filter(v=>v.y<0)),spike:metrics(xs.filter(v=>v.y>spike)),hourly:Array.from({length:24},(_,h)=>metrics(xs.filter(v=>v.h===h)))};
  });
  const differences={};
  for(const [a,b] of [[2,1],[2,0],[3,2]]){
    const delta=daily.map(d=>d.errors[a]-d.errors[b]);
    differences[names[a]+' minus '+names[b]]={mean:mean(delta),blocks:Object.fromEntries([7,14,28].map(n=>[n,pairedInterval(delta,n)]))};
  }
  const ranked=daily.slice().sort((a,b)=>a.errors[2]-b.errors[2]);
  const report={models,differences,spike_threshold:spike,typical_day:ranked[Math.floor(ranked.length/2)],worst_day:ranked.at(-1),seconds:(Date.now()-start)/1000,peak_working_set_MiB:process.resourceUsage().maxRSS/1024};
  save(dir,'metrics.json',JSON.stringify(report,null,2));
  save(dir,'predictions.csv',ledger.join('\n')+'\n');
  // Separate post-evaluation refit for use with a new delivery day's inputs.
  const fitted=train(days,days.length,chosen.map(a=>[a]));
  const bundle={as_of:days.at(-1).date,training_sha256:id,models:fitted.map(hours=>hours.map(grid=>grid[0])),history:days.slice(-7),radii:history.map(hours=>hours.map(radius))};
  save(dir,'model.json',JSON.stringify(bundle));
  console.log(JSON.stringify({selected_alpha:chosen,metrics:Object.fromEntries(names.map(n=>[n,models[n].overall])),differences,seconds:report.seconds}));
}
function nextDay(modelPath,inputsPath){
  const bundle=JSON.parse(fs.readFileSync(modelPath));
  const next=Date.parse(bundle.as_of+'T00:00:00Z')+DAY;
  const input=inputsPath?JSON.parse(fs.readFileSync(inputsPath)):null;
  if(input && (input.delivery_date!==iso(next)||input.rows?.length!==24||!input.rows.every(x=>Array.isArray(x)&&x.length===2&&x.every(Number.isFinite)))) throw Error('Expected next-date JSON and 24 pairs of finite load and renewable forecasts');
  const days=[...bundle.history,{date:iso(next),weekday:new Date(next).getUTCDay(),rows:input?.rows.map(x=>[null,...x])}];
  const rows=Array.from({length:24},(_,h)=>{
    const point=predict(bundle.models[0][h],features(days,7,h,false)),r=bundle.radii[2][h];
    const row={hour:h,price_only:point,lower90:point-r,upper90:point+r};
    if(input) row.conditional_fundamentals=predict(bundle.models[1][h],features(days,7,h,true));
    return row;
  });
  return {delivery_date:iso(next),clock:'fixed CET benchmark',unit:'EUR/MWh',rows};
}
module.exports={features,fit,predict,loadCSV,radius,pairedInterval,nextDay,train};
if(require.main===module){
  const [cmd,arg,out]=process.argv.slice(2);
  if(cmd==='replay' && arg && out) run(arg,out);
  else if(cmd==='forecast' && arg) console.log(JSON.stringify(nextDay(arg,out),null,2));
  else throw Error('Usage: node engine.js replay DE.csv results | forecast results/model.json [fundamentals.json]');
}

