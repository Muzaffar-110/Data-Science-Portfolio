const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
(async()=>{
  const browser=await chromium.launch({channel:"chrome",headless:true});
  try {
    const page=await browser.newPage();
    const errors=[];
    page.on("pageerror",error=>errors.push(error.message));
    await page.goto(pathToFileURL(path.join(__dirname,"Dashboard.html")).href);
    assert.equal(await page.locator("#model option").count(),10);
    for (const [dimension,n] of [["regime",3],["hour",24],["month",12]]) {
      await page.selectOption("#dim",dimension);
      await page.selectOption("#model","lightgbm-both");
      assert.equal(await page.locator("#rows tr").count(),n);
    }
    assert.deepEqual(errors,[]);
    console.log("Passed: ten model options and three diagnostic breakdowns in headless Chrome.");
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});

