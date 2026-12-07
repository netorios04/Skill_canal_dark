// Uso: node render3d.js estados.json pasta_saida
// estados.json = lista de estados (um por frame). Gera pasta_saida/000001.jpg ...
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');

const [, , arqEstados, saida, LARG = '1080', ALT = '1920'] = process.argv;
const estados = JSON.parse(fs.readFileSync(arqEstados, 'utf8'));
fs.mkdirSync(saida, { recursive: true });

const RAIZ = __dirname;
const TIPOS = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const srv = http.createServer((req, res) => {
  const p = path.join(RAIZ, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(RAIZ) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TIPOS[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
}).listen(0, async () => {
  const port = srv.address().port;
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: +LARG, height: +ALT } });
  page.on('console', m => { if (m.type() === 'error') console.error('PAGE:', m.text()); });
  page.on('pageerror', e => console.error('PAGEERR:', e.message));
  await page.goto(`http://127.0.0.1:${port}/cena.html?w=${LARG}&h=${ALT}`);
  await page.waitForFunction(() => window.pronto === true, null, { timeout: 60000 });
  const t0 = Date.now(); const projs = [];
  for (let i = 0; i < estados.length; i++) {
    const { url, proj } = await page.evaluate(s => ({ url: window.draw(s), proj: window.ultimaProj }), estados[i]);
    projs.push(proj);
    fs.writeFileSync(path.join(saida, String(i + 1).padStart(6, '0') + '.jpg'), Buffer.from(url.split(',')[1], 'base64'));
    if (i % 60 === 0) console.log(`  3D frame ${i}/${estados.length} (${((Date.now() - t0) / (i + 1)).toFixed(0)} ms/frame)`);
  }
  fs.writeFileSync(path.join(saida, 'proj.json'), JSON.stringify(projs));
  await browser.close();
  srv.close();
});
