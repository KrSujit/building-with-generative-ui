import puppeteer from 'puppeteer';
const B = 'https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json';
const n = 1000;
const rows = Array.from({length: n}, (_, i) => ({id: `r${i}`, component: 'Text', text: {'@path': `/items/${i}`}}));
const items = Array.from({length: n}, (_, i) => `Order A${1000 + i}: shipped`);
const create = [{version: '1.0', createSurface: {surfaceId: 'list', catalogId: B, components: [{id: 'root', component: 'Column', children: rows.map(r => r.id)}, ...rows], dataModel: {items}}}];
const items2 = [...items]; items2[500] = 'CHANGED';
const small = [{version: '1.0', updateDataModel: {surfaceId: 'list', path: '/items/500', value: 'CHANGED'}}];
const big = [{version: '1.0', updateComponents: {surfaceId: 'list', components: [{id: 'root', component: 'Column', children: rows.map(r => r.id)}, ...rows]}},
             {version: '1.0', updateDataModel: {surfaceId: 'list', path: '/', value: {items: items2}}}];
const browser = await puppeteer.launch({executablePath: process.env.CHROME_PATH, args: ['--no-sandbox']});
for (const [name, upd] of [['updateDataModel, one value', small], ['resend everything', big]]) {
  const times = [];
  for (let rep = 0; rep < 5; rep++) {
    const page = await browser.newPage();
    await page.setRequestInterception(true);
    let k = 0;
    page.on('request', req => {
      if (req.url().endsWith('/chat') && req.method() === 'POST') {
        k++; req.respond({status: 200, contentType: 'application/json', body: JSON.stringify({text: 'ok', messages: k === 1 ? create : upd})});
      } else req.continue();
    });
    await page.goto('http://localhost:5173', {waitUntil: 'networkidle0'});
    await page.type('input[aria-label=Message]', 'go'); await page.click('button[type=submit]');
    await page.waitForFunction(n => document.querySelectorAll('.surfaces a2ui-basic-text').length >= n, {}, n);
    await page.type('input[aria-label=Message]', 'again');
    const t = await page.evaluate(async () => {
      const t0 = performance.now();
      document.querySelector('button[type=submit]').click();
      while (!document.querySelector('.surfaces').textContent.includes('CHANGED')) await new Promise(r => requestAnimationFrame(r));
      await new Promise(r => requestAnimationFrame(r));
      return performance.now() - t0;
    });
    times.push(t); await page.close();
  }
  times.sort((a, b) => a - b);
  console.log(JSON.stringify({update: name, median_ms: Math.round(times[2]), bytes: JSON.stringify(upd).length}));
}
await browser.close();
