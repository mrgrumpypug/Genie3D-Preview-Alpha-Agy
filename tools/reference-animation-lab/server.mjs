import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
const port = Number(process.env.ANIMATION_LAB_PORT || 1432);
const allowed = new Set(['index.html', 'style.css', 'lab.mjs', 'settings.mjs', 'renderer.mjs']);
const types = { html: 'text/html', css: 'text/css', mjs: 'text/javascript' };
const server = createServer(async (request, response) => {
  const path = new URL(request.url, 'http://localhost').pathname;
  const name = path === '/' ? 'index.html' : path.slice(1);
  if (!allowed.has(name) || !['GET', 'HEAD'].includes(request.method)) { response.writeHead(404); response.end('Not found'); return; }
  try {
    const data = await readFile(new URL(name, import.meta.url));
    response.writeHead(200, { 'Content-Type': `${types[name.split('.').pop()]}; charset=utf-8`, 'Cache-Control': 'no-store',
      'Content-Security-Policy': "default-src 'self'; connect-src 'none'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'" });
    response.end(request.method === 'HEAD' ? undefined : data);
  } catch { response.writeHead(500); response.end('Unable to read lab file.'); }
});
server.on('error', error => { console.error(`Animation Lab: ${error.message}. Choose another ANIMATION_LAB_PORT if busy.`); process.exitCode = 1; });
server.listen(port, '127.0.0.1', () => console.log(`Animation Lab ready: http://127.0.0.1:${server.address().port}`));
