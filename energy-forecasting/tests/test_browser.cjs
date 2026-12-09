const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const fs=require("node:fs");
(async()=>{
 const root=path.resolve(__dirname,"..");
 const shots=path.join(root,"screenshots");
 fs.mkdirSync(shots,{recursive:true});
 const browser=await chromium.launch({channel:"chrome",headless:true});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:1100},deviceScaleFactor:1});
  await page.context().setOffline(true);
  const errors=[];page.on("pageerror",e=>errors.push(e.message));
  await page.goto(pathToFileURL(path.join(root,"Dashboard.html")).href);
  assert.equal(await page.locator("[data-panel]").count(),4);
  assert.equal(await page.locator("#pointsTable tbody tr").count(),4);
  assert.equal(await page.locator("#intervalTable tbody tr").count(),6);
  assert.equal(await page.locator("#model option").count(),10);
  await page.screenshot({path:path.join(shots,"overview.jpg"),type:"jpeg",quality:84,fullPage:true});
  await page.locator("[data-panel='year2017']").click();
  await page.selectOption("#dimension","hour");
  await page.selectOption("#model","lightgbm-both");
  assert.equal(await page.locator("#diagnosticRows tr").count(),24);
  await page.selectOption("#dimension","month");
  assert.equal(await page.locator("#diagnosticRows tr").count(),12);
  await page.screenshot({path:path.join(shots,"2017-diagnostics.jpg"),type:"jpeg",quality:84,fullPage:true});
  await page.locator("[data-panel='uncertainty']").click();
  assert.equal(await page.locator("#intervalTable tbody tr").count(),6);
  await page.screenshot({path:path.join(shots,"uncertainty.jpg"),type:"jpeg",quality:84,fullPage:true});
  await page.locator("[data-panel='year2022']").click();
  assert.equal(await page.locator("#pointsTable2022 tbody tr").count(),4);
  assert.deepEqual(errors,[]);
  console.log("PASS: offline navigation, 2017 model/month/hour filters, 2022 comparisons, interval summaries and screenshots.");
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
