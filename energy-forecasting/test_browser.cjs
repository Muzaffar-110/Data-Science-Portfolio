const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
(async()=>{
 const browser=await chromium.launch({channel:"chrome",headless:true});
 try {
  const page=await browser.newPage(); await page.context().setOffline(true);
  const errors=[];page.on("pageerror",e=>errors.push(e.message));
  await page.goto(pathToFileURL(path.join(__dirname,"Dashboard.html")).href);
  assert.equal(await page.locator("#points tbody tr").count(),4);
  assert.equal(await page.locator("#intervals tbody tr").count(),6);
  assert.match(await page.locator("#points").innerText(),/58\.23/);
  await page.locator("nav a").last().click();
  assert.equal(await page.locator("#model option").count(),10);
  for (const [group,n] of [["regime",3],["month",12],["hour",24]]) {
   await page.selectOption("#dim",group);await page.selectOption("#model","lear-both");
   assert.equal(await page.locator("#rows tr").count(),n);
  }
  assert.deepEqual(errors,[]);
  console.log("PASS: offline navigation, four point forecasts, six interval summaries, ten model choices and three diagnostic breakdowns.");
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
