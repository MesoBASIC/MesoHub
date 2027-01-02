// Optional local checks. Start scripts/preview.py and install playwright-core and axe-core first.
const {chromium} = require("playwright-core");
const axe = require("axe-core");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const root = process.env.SITE_URL || "http://127.0.0.1:8000/MesoHub/";
const folder = process.argv[2] || "_captures";
fs.mkdirSync(folder, {recursive:true});
const errors = [];
const failures = new Set();
const metrics = {};
const views = {
  home:"", catalog:"packages/", sprite:"packages/sprite-manager/",
  dependency:"packages/game-utilities/#dependencies", api:"packages/sprite-manager/1.0.0/#SPRITEMANAGER.MOVESPRITE",
  publish:"publish/", docs:"docs/", security:"security/", about:"about/", publisher:"publishers/376469449/"
};

async function run(browser) {
  const ctx = await browser.newContext({permissions:["clipboard-read","clipboard-write"], reducedMotion:"reduce"});
  const page = await ctx.newPage();
  page.setDefaultTimeout(6000);
  page.on("pageerror", err => errors.push(err.message));
  page.on("requestfailed", req => errors.push(req.url()));
  await page.addInitScript(axe.source);
  const goto = async route => {
    const res = await page.goto(root + route);
    assert.equal(res.status(), 200, route);
    if (route === "packages/") await page.waitForSelector("#filters");
  };
  const capture = name => page.screenshot({path:path.join(folder, name+".png")});
  for (const width of [1280,375,768,1920]) {
    await page.setViewportSize({width, height:width === 375 ? 812 : width === 1920 ? 1080 : 960});
    for (const [name, route] of Object.entries(views)) {
      await goto(route);
      const size = await page.evaluate(() => ({
        width:document.documentElement.scrollWidth,
        bytes:[...performance.getEntriesByType("navigation"), ...performance.getEntriesByType("resource")]
          .reduce((n,e) => n+e.decodedBodySize, 0)
      }));
      if (size.width > width) errors.push({name,width,overflow:size.width});
      if (width === 1280) {
        metrics[name] = size.bytes;
        await capture(name);
      }
      if (width !== 1280 && ["home","sprite","catalog","api"].includes(name)) await capture(width+"-"+name);
      if (width === 375 || width === 1280) {
        const violations = await page.evaluate(async () => (await axe.run(document,{
          runOnly:{type:"tag", values:["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]}
        })).violations.map(v=>[v.id,v.nodes[0].target,v.nodes[0].failureSummary]));
        for (const violation of violations) failures.add(JSON.stringify(violation));
      }
    }
    console.log("Viewport",width, "issues", [...failures]);
    await goto("");
    await page.keyboard.press("Tab");
    assert.equal(await page.evaluate(()=>document.activeElement.className),"skip");
    if (width <= 820) {
      await page.focus("#toggle");
      await page.keyboard.press("Enter");
      await page.keyboard.press("Tab");
      assert.equal(await page.evaluate(()=>document.activeElement.textContent),"Packages");
      await page.keyboard.press("Escape");
      assert.equal(await page.locator("#nav").isVisible(),false);
    }
  }
  await page.setViewportSize({width:1280,height:840});
  await goto("");
  await capture("step0");
  await page.fill("#q","MoveSprite");
  await capture("step1");
  await page.press("#q","Enter");
  await page.waitForSelector("#filters");
  const count = () => page.locator(".card:visible").count();
  assert.equal(await count(),1);
  await capture("step2");
  await page.click(".card:visible h3 a");
  await page.waitForSelector(".title");
  await capture("step3");
  await page.click(".copy");
  assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),"mesopack install sprite-manager");
  await capture("step4");
  await page.click('a[href="#api"]');
  await page.click('a[href="#SPRITEMANAGER.MOVESPRITE"]');
  await capture("step5");
  await page.locator("#api .symbol").nth(1).getByRole("button",{name:"Copy Example"}).click();
  assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),"SpriteManager.MoveSprite(0, 160, 100)");
  await page.click("#nav a:text('Publish')");
  await capture("step6");
  await goto(views.sprite);
  assert.match(await page.locator("#overview").innerText(), /projectile/);
  assert.doesNotMatch(await page.locator("aside").innerText(), /REU/);
  await page.click(".versions a");
  assert.match(page.url(),/sprite-manager\/1\.0\.0\/$/);
  assert.match(await page.locator("#overview").innerText(), /projectile/);
  await goto(views.dependency);
  await page.click(".tree a");
  assert.match(page.url(),/shared-math\/1\.0\.0\/$/);
  await goto(views.catalog);
  await page.click(".card:visible small a");
  assert.match(page.url(),/publishers\/376469449\/$/);
  await goto(views.catalog);
  assert.equal(await count(),6);
  await page.selectOption("#type","hardware");
  assert.equal(await count(),1);
  await page.selectOption("#category","games");
  assert.equal(await count(),0);
  await page.click("#reset");
  await page.fill("#compiler","0.11.0");
  assert.equal(await count(),0);
  await page.fill("#compiler","0.12.0");
  assert.equal(await count(),6);
  await page.click("#reset");
  for (const [q,n] of Object.entries({"player":1, "VIC-II":2, "MesoBASIC":6, "FlightPaths":1,
      "Position":1,"Reward":1,"Twice":1,"games":3,"projectile":1,"REU":0,"Xyz":0})) {
    await page.fill("#q",q);
    assert.equal(await count(),n,q);
  }
  await page.click("#reset");
  for (const option of ["published","updated","name","score"]) await page.selectOption("#order",option);
  assert.equal(await page.locator(".card:visible h3").first().innerText(),"game-utilities");
  const missing = await page.goto(root+"missing/path/");
  assert.equal(missing.status(),404);
  await page.waitForSelector(".guide a");
  const plain = await browser.newPage({javaScriptEnabled:false,viewport:{width:375,height:812}});
  await plain.goto(root+"packages/");
  assert.equal(await plain.locator(".card:visible").count(),6);
  assert.equal(await plain.locator("#nav").isVisible(),true);
  await plain.close();
  console.log(JSON.stringify({errors,violations:[...failures],metrics}));
  assert.deepEqual(errors,[]);
  assert.equal(failures.size,0);
}
(async () => {
  const browser = await chromium.launch({channel:process.env.BROWSER || "chrome",headless:true});
  console.log(browser.version());
  try { await run(browser); } finally { await browser.close(); }
})().catch(e => {console.error(e);process.exitCode=1;});
