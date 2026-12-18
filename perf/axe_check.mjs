import puppeteer from 'puppeteer';
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
const which = process.argv[2] || 'before';  // before | after
const here = path.dirname(fileURLToPath(import.meta.url));
const canned = JSON.parse(fs.readFileSync(path.join(here, `a11y_${which}.json`), 'utf8'));
const axe = fs.readFileSync(createRequire(import.meta.url).resolve('axe-core/axe.min.js'), 'utf8');
// A 1x1 grey PNG stands in for the product photo.
const SHOE = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAACklEQVR4nGNgAAAAAgAB4iG8MwAAAABJRU5ErkJggg==', 'base64');
const browser = await puppeteer.launch({executablePath: process.env.CHROME_PATH, args: ['--no-sandbox']});
const page = await browser.newPage();
await page.setViewport({width: 640, height: 560, deviceScaleFactor: 2});
await page.setRequestInterception(true);
page.on('request', req => {
  if (req.url().endsWith('/chat') && req.method() === 'POST') {
    req.respond({status: 200, contentType: 'application/json', body: JSON.stringify(canned.first)});
  } else if (req.url().includes('img.shophelp.example')) {
    req.respond({status: 200, contentType: 'image/png', body: SHOE});
  } else req.continue();
});
await page.goto('http://localhost:5173', {waitUntil: 'networkidle0'});
await page.type('input[aria-label=Message]', 'I want to return my shoes');
await page.click('button[type=submit]');
await new Promise(r => setTimeout(r, 1500));
await page.screenshot({path: path.join(here, `a11y-${which}.png`)});
await page.addScriptTag({content: axe});
const res = await page.evaluate(async () => {
  const r = await axe.run('.surfaces', {resultTypes: ['violations']});
  return r.violations.map(v => ({id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.map(n => n.target.join(' '))}));
});
console.log(JSON.stringify(res, null, 1));
const imgs = await page.evaluate(() => [...document.querySelectorAll(".surfaces img, .surfaces a2ui-icon, .surfaces [aria-live]")].map(e => e.outerHTML.slice(0,200))); console.log(imgs.join("\n"));
const tree = await page.accessibility.snapshot({root: await page.$('.surfaces')});
const flat = []; const walk = (n, d) => { if (n.role !== 'generic' && n.role !== 'none') flat.push('  '.repeat(d) + n.role + (n.name ? ` "${n.name}"` : '') + (n.live ? ` live=${n.live}` : '')); (n.children||[]).forEach(c => walk(c, d+1)); };
walk(tree, 0); console.log(flat.join('\n'));
await browser.close();
