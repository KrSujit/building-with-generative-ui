import puppeteer from 'puppeteer';
const B = 'https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json';
function surface(n) {
  const rows = Array.from({length: n}, (_, i) => ({id: `r${i}`, component: 'Text', text: {'@path': `/items/${i}`}}));
  return [{version: '1.0', createSurface: {surfaceId: `list_${n}`, catalogId: B,
    components: [{id: 'root', component: 'Column', children: rows.map(r => r.id)}, ...rows],
    dataModel: {items: Array.from({length: n}, (_, i) => `Order A${1000 + i}: shipped`)}}}];
}
const browser = await puppeteer.launch({executablePath: process.env.CHROME_PATH, args: ['--no-sandbox']});
const out = [];
for (const n of [10, 50, 100, 250, 500, 1000, 2000]) {
  const times = [];
  for (let rep = 0; rep < 5; rep++) {
    const page = await browser.newPage();
    await page.setViewport({width: 800, height: 600});
    await page.setRequestInterception(true);
    const body = JSON.stringify({text: 'ok', messages: surface(n)});
    page.on('request', req => {
      if (req.url().endsWith('/chat') && req.method() === 'POST') req.respond({status: 200, contentType: 'application/json', body});
      else req.continue();
    });
    await page.goto('http://localhost:5173', {waitUntil: 'networkidle0'});
    await page.type('input[aria-label=Message]', 'go');
    const t = await page.evaluate(async (n) => {
      const t0 = performance.now();
      document.querySelector('button[type=submit]').click();
      while (document.querySelectorAll('.surfaces a2ui-basic-text').length < n) await new Promise(r => requestAnimationFrame(r));
      await new Promise(r => requestAnimationFrame(r));
      return performance.now() - t0;
    }, n);
    times.push(t); await page.close();
  }
  times.sort((a, b) => a - b);
  out.push({n, median_ms: Math.round(times[2]), bytes: JSON.stringify(surface(n)).length});
  console.log(JSON.stringify(out.at(-1)));
}
await browser.close();
