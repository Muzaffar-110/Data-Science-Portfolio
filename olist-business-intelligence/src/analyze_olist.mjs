import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';

const root = path.resolve(process.argv[2] || 'data/raw');
const outDir = path.resolve(process.argv[3] || 'data/aggregate');
const names = {
  orders:'olist_orders_dataset.csv.gz', items:'olist_order_items_dataset.csv.gz',
  payments:'olist_order_payments_dataset.csv.gz', reviews:'olist_order_reviews_dataset.csv.gz',
  customers:'olist_customers_dataset.csv.gz', sellers:'olist_sellers_dataset.csv.gz',
  products:'olist_products_dataset.csv.gz', categories:'product_category_name_translation.csv.gz'
};
function parseCsv(s) {
  const rows=[]; let row=[], field='', quoted=false;
  for(let i=0;i<s.length;i++) { const c=s[i];
    if(quoted) { if(c==='"' && s[i+1]==='"'){field+='"';i++;} else if(c==='"') quoted=false; else field+=c; }
    else if(c==='"') quoted=true;
    else if(c===','){row.push(field);field='';}
    else if(c==='\n'){row.push(field.replace(/\r$/,''));rows.push(row);row=[];field='';}
    else field+=c;
  }
  if(field.length || row.length) {row.push(field.replace(/\r$/,''));rows.push(row);}
  const headers=rows.shift().map((h,i)=>i===0?h.replace(/^\uFEFF/,''):h); return rows.map(a=>Object.fromEntries(headers.map((h,i)=>[h,a[i]??''])));
}
function load(key) {
  const compressed = path.join(root, names[key]);
  const extracted = compressed.slice(0, -3);
  const content = fs.existsSync(extracted)
    ? fs.readFileSync(extracted)
    : zlib.gunzipSync(fs.readFileSync(compressed));
  return parseCsv(content.toString('utf8'));
}
const orders=load('orders'), items=load('items'), payments=load('payments'), reviews=load('reviews'), customers=load('customers'), sellers=load('sellers'), products=load('products'), categories=load('categories');
const by=(a,k)=>new Map(a.map(x=>[x[k],x]));
const custById=by(customers,'customer_id'), sellerById=by(sellers,'seller_id'), productById=by(products,'product_id'), catByName=by(categories,'product_category_name');
const orderById=by(orders,'order_id');
const sumMap=(arr,key,val)=>{const m=new Map();for(const r of arr)m.set(key(r),(m.get(key(r))||0)+val(r));return m;};
const itemValue=r=>Number(r.price||0), freightValue=r=>Number(r.freight_value||0);
const gmByOrder=sumMap(items,r=>r.order_id,itemValue), frByOrder=sumMap(items,r=>r.order_id,freightValue), payByOrder=sumMap(payments,r=>r.order_id,r=>Number(r.payment_value||0));
const itemCountByOrder=sumMap(items,r=>r.order_id,()=>1);
const revRows=new Map(); for(const r of reviews){const a=revRows.get(r.order_id)||[]; a.push(Number(r.review_score));revRows.set(r.order_id,a);}
const revAvg=new Map([...revRows].map(([k,a])=>[k,a.reduce((s,v)=>s+v,0)/a.length]));
const delivered=orders.filter(o=>o.order_status==='delivered');
const date=o=>new Date(o.order_purchase_timestamp+'Z');
const validDelivered=delivered.filter(o=>o.order_delivered_customer_date);
const dayDiff=(a,b)=>(new Date(a+'Z')-new Date(b+'Z'))/86400000;
const lateRows=validDelivered.map(o=>({o,late:dayDiff(o.order_delivered_customer_date,o.order_estimated_delivery_date)>0,delay:dayDiff(o.order_delivered_customer_date,o.order_estimated_delivery_date)}));
const reviewJoined=validDelivered.filter(o=>revAvg.has(o.order_id)).map(o=>({late:dayDiff(o.order_delivered_customer_date,o.order_estimated_delivery_date)>0,score:revAvg.get(o.order_id)}));
const mean=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
const scoreGroup=reviewJoined.reduce((m,x)=>{const k=x.late?'late':'on_time_or_early';const z=m[k]||{n:0,sum:0};z.n++;z.sum+=x.score;m[k]=z;return m;},{});
const customerAgg=new Map(); for(const o of orders){const c=custById.get(o.customer_id);if(!c)continue;const key=c.customer_unique_id;const x=customerAgg.get(key)||{customer_unique_id:key,frequency:0,monetary:0,last_purchase:null};x.frequency++;x.monetary+=gmByOrder.get(o.order_id)||0;if(!x.last_purchase||o.order_purchase_timestamp>x.last_purchase)x.last_purchase=o.order_purchase_timestamp;customerAgg.set(key,x);}
const maxPurchase=orders.reduce((m,o)=>o.order_purchase_timestamp>m?o.order_purchase_timestamp:m,'');
const customersRfm=[...customerAgg.values()].map(x=>({...x,recency_days:Math.floor(dayDiff(maxPurchase,x.last_purchase))}));
const quantile=(a,q)=>{const s=[...a].sort((x,y)=>x-y);return s[Math.max(0,Math.ceil(q*s.length)-1)]};
const rfmCuts=Object.fromEntries(['recency_days','frequency','monetary'].map(attr=>[attr,[.2,.4,.6,.8].map(q=>quantile(customersRfm.map(y=>y[attr]),q))]));
for(const attr of ['recency_days','frequency','monetary']) for(const x of customersRfm){const v=x[attr], cuts=rfmCuts[attr];x[attr[0].toUpperCase()+'Score']=attr==='recency_days'?5-cuts.filter(c=>v>c).length:1+cuts.filter(c=>v>c).length;}
const itemByCategory=new Map(), itemBySeller=new Map();
for(const it of items){const p=productById.get(it.product_id);const pt=p?.product_category_name||'(unknown)';const cat=catByName.get(pt)?.product_category_name_english||pt;const s=itemByCategory.get(cat)||{category:cat,lines:0,orders:new Set(),sellers:new Set(),gmv:0,freight:0};s.lines++;s.orders.add(it.order_id);s.sellers.add(it.seller_id);s.gmv+=itemValue(it);s.freight+=freightValue(it);itemByCategory.set(cat,s);const sl=sellerById.get(it.seller_id);const sn=itemBySeller.get(it.seller_id)||{seller_id:it.seller_id,state:sl?.seller_state||'',city:sl?.seller_city||'',lines:0,orders:new Set(),gmv:0,freight:0};sn.lines++;sn.orders.add(it.order_id);sn.gmv+=itemValue(it);sn.freight+=freightValue(it);itemBySeller.set(it.seller_id,sn);}
const month=new Map(); for(const o of orders){const k=o.order_purchase_timestamp.slice(0,7);const a=month.get(k)||{month:k,orders:0,gmv:0,payments:0};a.orders++;a.gmv+=gmByOrder.get(o.order_id)||0;a.payments+=payByOrder.get(o.order_id)||0;month.set(k,a);}
const total=a=>a.reduce((s,x)=>s+x,0);
const csvLine=values=>values.map(v=>`"${String(v??'').replaceAll('"','""')}"`).join(',');
const stats={
 source:{dataset:'Olist Brazilian E-Commerce Public Dataset',periodStart:'2016-09-04',periodEnd:'2018-10-17',license:'CC BY-NC-SA 4.0',rows:{orders:orders.length,order_items:items.length,order_payments:payments.length,order_reviews:reviews.length,customers:customers.length,products:products.length,sellers:sellers.length,category_translations:categories.length}},
 quality:{unique_order_ids:new Set(orders.map(o=>o.order_id)).size,unique_customer_ids:new Set(customers.map(c=>c.customer_id)).size,unique_customer_people:new Set(customers.map(c=>c.customer_unique_id)).size,unique_order_item_keys:new Set(items.map(i=>i.order_id+'|'+i.order_item_id)).size,orphan_items:items.filter(i=>!orderById.has(i.order_id)).length,orphan_item_products:items.filter(i=>!productById.has(i.product_id)).length,orphan_item_sellers:items.filter(i=>!sellerById.has(i.seller_id)).length,duplicate_reviews:reviews.length-new Set(reviews.map(r=>r.review_id)).size,payment_orders_without_order:[...new Set(payments.map(p=>p.order_id))].filter(k=>!orderById.has(k)).length,order_status_counts:Object.fromEntries([...new Set(orders.map(o=>o.order_status))].map(s=>[s,orders.filter(o=>o.order_status===s).length]))},
 kpis:{orders:orders.length,delivered_orders:delivered.length,delivered_with_delivery_date:validDelivered.length,customers:new Set(customers.map(c=>c.customer_unique_id)).size,order_item_lines:items.length,merchandise_gmv_brl:total([...gmByOrder.values()]),freight_brl:total([...frByOrder.values()]),payment_value_brl:total([...payByOrder.values()]),delivered_merchandise_gmv_brl:total(delivered.map(o=>gmByOrder.get(o.order_id)||0)),delivered_payment_value_brl:total(delivered.map(o=>payByOrder.get(o.order_id)||0)),delivered_aov_brl:mean(delivered.map(o=>gmByOrder.get(o.order_id)||0)),avg_items_per_delivered_order:mean(delivered.map(o=>itemCountByOrder.get(o.order_id)||0)),review_score_mean:mean(reviews.map(r=>Number(r.review_score))),review_coverage_orders:revRows.size,late_delivered_orders:lateRows.filter(x=>x.late).length,late_delivery_rate:lateRows.filter(x=>x.late).length/lateRows.length,mean_delivery_variance_days:mean(lateRows.map(x=>x.delay))},
 delivery_review:Object.fromEntries(Object.entries(scoreGroup).map(([k,v])=>[k,{orders:v.n,mean_review_score:v.sum/v.n}])),
 rfm:{customer_count:customersRfm.length,frequency_cutpoints:rfmCuts.frequency,recency_cutpoints_days:rfmCuts.recency_days,monetary_cutpoints_brl:rfmCuts.monetary,segments:{repeat_customers:customersRfm.filter(x=>x.frequency>1).length,one_order_customers:customersRfm.filter(x=>x.frequency===1).length,top_monetary_quintile:total(customersRfm.filter(x=>x.MScore>=5).map(x=>x.monetary))}},
 top_categories:[...itemByCategory.values()].map(x=>({...x,orders:x.orders.size,sellers:x.sellers.size})).sort((a,b)=>b.gmv-a.gmv).slice(0,15),
 top_sellers:[...itemBySeller.values()].map(x=>({...x,orders:x.orders.size})).sort((a,b)=>b.gmv-a.gmv).slice(0,20),
 monthly:[...month.values()].sort((a,b)=>a.month.localeCompare(b.month)),
 review_by_score:Object.fromEntries([1,2,3,4,5].map(s=>[s,reviews.filter(r=>Number(r.review_score)===s).length]))
};
fs.mkdirSync(outDir,{recursive:true});
fs.writeFileSync(path.join(outDir,'analysis.json'),JSON.stringify(stats,null,2));
const rfmSegments=new Map();for(const x of customersRfm){const key=`R${x.RScore}-F${x.FScore}-M${x.MScore}`,v=rfmSegments.get(key)||{segment:key,customers:0,monetary_brl:0};v.customers++;v.monetary_brl+=x.monetary;rfmSegments.set(key,v);}
fs.writeFileSync(path.join(outDir,'rfm_segments.csv'),[csvLine(['segment','customers','monetary_brl']),...[...rfmSegments.values()].sort((a,b)=>b.monetary_brl-a.monetary_brl).map(x=>csvLine([x.segment,x.customers,x.monetary_brl.toFixed(2)]))].join('\n'));
fs.writeFileSync(path.join(outDir,'monthly.csv'),[csvLine(['month','orders','merchandise_gmv_brl','payment_value_brl']),...stats.monthly.map(x=>csvLine([x.month,x.orders,x.gmv.toFixed(2),x.payments.toFixed(2)]))].join('\n'));
fs.writeFileSync(path.join(outDir,'category_performance.csv'),[csvLine(['category','order_item_lines','orders','sellers','merchandise_gmv_brl','freight_brl']),...[...itemByCategory.values()].map(x=>csvLine([x.category,x.lines,x.orders.size,x.sellers.size,x.gmv.toFixed(2),x.freight.toFixed(2)]))].join('\n'));
fs.writeFileSync(path.join(outDir,'seller_performance.csv'),[csvLine(['seller_id','state','city','order_item_lines','orders','merchandise_gmv_brl','freight_brl']),...[...itemBySeller.values()].sort((a,b)=>b.gmv-a.gmv).slice(0,100).map(x=>csvLine([x.seller_id,x.state,x.city,x.lines,x.orders.size,x.gmv.toFixed(2),x.freight.toFixed(2)]))].join('\n'));
fs.writeFileSync(path.join(outDir,'review_score_counts.csv'),[csvLine(['review_score','review_rows']),...Object.entries(stats.review_by_score).map(([s,n])=>csvLine([s,n]))].join('\n'));
console.log(JSON.stringify({rows:stats.source.rows,quality:stats.quality,kpis:stats.kpis,delivery_review:stats.delivery_review,rfm:stats.rfm,top_categories:stats.top_categories.slice(0,5),top_sellers:stats.top_sellers.slice(0,5),monthly:stats.monthly.slice(-3)},null,2));
