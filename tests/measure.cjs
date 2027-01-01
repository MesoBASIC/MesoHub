const {chromium} = require("playwright-core");
const [port,size] = process.argv.slice(2);
const url = "http://127.0.0.1:"+port+"/MesoHub/";
(async()=>{
  const browser = await chromium.launch({channel:"chrome",headless:true});
  try {
    const routes = size === "0" ? ["","packages/sprite-manager/","packages/"] : ["packages/"];
    for (const route of routes) {
      const page = await browser.newPage();
      await page.goto(url+route);
      if (route === "packages/") await page.waitForSelector("#filters");
      const bytes = await page.evaluate(()=>[...performance.getEntriesByType("navigation"),...performance.getEntriesByType("resource")]
        .reduce((n,e)=>n+e.encodedBodySize,0));
      console.log(route || "home", bytes, "cold response body bytes");
      if (route !== "packages/") continue;
      if (size !== "0") {
        await page.click("#more");
        if (await page.locator(".card").count() !== 72) throw Error("More results failed");
      }
      const measurements = await page.evaluate(()=>{
        const init = performance.getEntriesByName("mesohub-results")[0].startTime -
                     performance.getEntriesByName("mesohub-start")[0].startTime;
        const q = document.querySelector("#q");
        const times = [];
        for (const query of Array(6).fill(["Twice","MesoBASIC","xyz",""]).flat()) {
          q.value = query;
          const start = performance.now();
          q.dispatchEvent(new Event("input"));
          document.body.getBoundingClientRect();
          times.push(performance.now()-start);
        }
        times.sort((a,b)=>a-b);
        return {initMs:init,medianMs:(times[11]+times[12])/2,p95Ms:times[22]};
      });
      console.log(measurements);
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
