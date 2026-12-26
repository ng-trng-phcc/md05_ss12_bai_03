// Adapted from SS12/01 committed fixture; no dependencies or security headers.
import http from 'node:http';

function handler(req, res) {
  const path = new URL(req.url, 'http://localhost').pathname;
  let status = 200;
  let type = 'application/json; charset=utf-8';
  let data;
  switch (path) {
    case '/':
      type = 'text/html; charset=utf-8';
      data = '<!doctype html><html lang="vi"><meta charset="utf-8"><title>SS12 E03</title><h1>Nginx HTTPS Security Headers</h1><p>Du lieu giao duc tong hop.</p></html>\n';
      break;
    case '/health':
      data = { service: 'rikkei-ss12-bai03-backend', status: 'ok', pid: process.pid };
      break;
    case '/api/products':
      data = { products: [{ id: 1, name: 'Educational notebook', price: 25000 }] };
      break;
    case '/verification/error':
      status = 500;
      data = { error: 'controlled educational error' };
      break;
    default:
      status = 404;
      data = { error: 'controlled not found' };
  }
  if (!['GET', 'HEAD'].includes(req.method)) {
    status = 405;
    type = 'application/json; charset=utf-8';
    data = { error: 'method not allowed' };
  }
  const body = typeof data === 'string' ? data : JSON.stringify(data) + '\n';
  res.writeHead(status, {
    'Content-Type': type,
    'Content-Length': Buffer.byteLength(body),
    'X-Upstream-App': 'rikkei-ss12-bai03-backend',
  });
  res.end(req.method === 'HEAD' ? undefined : body);
}

// Nginx resolves localhost to both families; neither 8080 listener is published.
for (const host of ['127.0.0.1', '::1']) {
  const server = http.createServer(handler);
  server.on('error', err => { console.error(err.message); process.exit(1); });
  server.listen({ host, port: 8080, ipv6Only: host === '::1' });
}
