// Runs Ballyhoo on a computer, with the same addresses the app serves, for trying changes and for
// Tools/play.py. Phones: http://localhost:8080   The host's phone: /hostpage   TV: /tv
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { fileURLToPath } from 'node:url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'Ballyhoo');
for (const n of ['room', 'eights', 'liars', 'moonrise', 'fictionary', 'oddone', 'zingers']) vm.runInThisContext(fs.readFileSync(`${root}/Game/${n}.js.txt`, 'utf8'), { filename: n });
const B = globalThis.Ballyhoo, PORT = +process.env.PORT || 8080;
for (const d of ['words', 'oddone', 'oddtasks', 'zingers', 'fakes']) B.load(d, JSON.parse(fs.readFileSync(`${root}/Game/${d}.json`, 'utf8')));
const HOST_KEY = 'host-seat-0000000000000000';
B.handle('host', { t: 'hostKey', key: HOST_KEY }, Date.now());
const live = new Set(); let sent = 0; const heard = [];
const types = { '.html': 'text/html; charset=utf-8', '.woff2': 'font/woff2' };
// A stand-in QR code: the real one comes from the app.
const qr = 'data:image/svg+xml;utf8,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 37 37"><rect width="37" height="37" fill="#fff"/><g fill="#15100D"><path d="M0 0h11v11H0zM2 2v7h7V2zM4 4h3v3H4zM26 0h11v11H26zM28 2v7h7V2zM30 4h3v3h-3zM0 26h11v11H0zM2 28v7h7v-7zM4 30h3v3H4z" fill-rule="evenodd"/><path d="M14 0h3v3h-3zM19 2h3v3h-3zM14 6h2v4h-2zM18 7h4v2h-4zM13 13h3v3h-3zM19 12h2v5h-2zM24 14h4v2h-4zM31 13h3v3h-3zM0 14h4v2H0zM6 15h3v3H6zM14 19h5v2h-5zM22 20h3v4h-3zM28 19h3v3h-3zM33 20h4v2h-4zM14 24h2v4h-2zM18 26h4v3h-4zM26 26h3v2h-3zM31 25h3v5h-3zM14 32h4v2h-4zM21 31h3v6h-3zM27 32h6v2h-6zM34 34h3v3h-3z"/></g></svg>');
function push() { if (B.version === sent) return; sent = B.version; for (const c of live) c.res.write('data: ' + JSON.stringify(B.view(c.key, Date.now())) + '\n\n'); }
setInterval(() => { B.tick(Date.now()); heard.push(...B.events()); push(); }, 100);
setInterval(() => { for (const c of live) c.res.write(':\n\n'); }, 5000);
http.createServer((q, res) => {
  const u = new URL(q.url, 'http://x');
  if (q.method === 'POST') {
    let b = ''; q.on('data', c => b += c); q.on('end', () => {
      let m; try { m = JSON.parse(b); } catch { res.statusCode = 400; return res.end(); }
      const host = u.pathname === '/host', r = B.handle(host ? 'host' : m.key, host ? m : m.msg, Date.now());
      res.setHeader('content-type', 'application/json'); res.end(JSON.stringify(r)); push();
    }); return;
  }
  if (u.pathname === '/events') {
    const c = { key: u.searchParams.get('key'), res }; res.writeHead(200, { 'content-type': 'text/event-stream', 'cache-control': 'no-store' });
    live.add(c); B.connected(c.key, true, Date.now()); res.write('retry: 1000\n\ndata: ' + JSON.stringify(B.view(c.key, Date.now())) + '\n\n');
    q.on('close', () => { live.delete(c); if (![...live].some(x => x.key === c.key)) B.connected(c.key, false, Date.now()); push(); }); push(); return;
  }
  if (u.pathname === '/room') return res.end(JSON.stringify({ qr, address: '192.168.1.20:8080' }));
  if (u.pathname === '/heard') return res.end(JSON.stringify(heard));
  if (u.pathname === '/state') return res.end(JSON.stringify(B.view(u.searchParams.get('key') || 'host', Date.now())));
  const hostPage = u.pathname === '/hostpage' || u.searchParams.has('host');
  const f = u.pathname === '/' || u.pathname === '/hostpage' ? 'phone.html' : u.pathname === '/tv' ? 'tv.html' : path.basename(u.pathname), p = root + '/Web/' + f;
  if (!fs.existsSync(p)) { res.statusCode = 404; return res.end(); }
  res.setHeader('content-type', types[path.extname(f)] || 'application/octet-stream'); res.setHeader('cache-control', 'no-store');
  // The host's page is the app's own copy of the phone page, which knows it's the host.
  if (f === 'phone.html' && hostPage) return res.end(fs.readFileSync(p, 'utf8').replace('<head>', `<head><script>window.KEY='${HOST_KEY}';window.HOST=true;window.DEV=true</script>`));
  fs.createReadStream(p).pipe(res);
}).listen(PORT, () => console.log('Ballyhoo on http://localhost:' + PORT));
