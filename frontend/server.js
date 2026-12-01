const http = require('http');
const { parse } = require('url');
const { join } = require('path');
const next = require('next');
const { register, Counter, Histogram, Gauge } = require('prom-client');
const httpProxy = require('http-proxy');

const dev = process.env.NODE_ENV !== 'production';
const app = next({ dev });
const handle = app.getRequestHandler();
const backendUrl = process.env.BACKEND_URL || 'http://localhost:8000';

// Prometheus metrics
const httpRequests = new Counter({
  name: 'taskflow_frontend_http_requests_total',
  help: 'Total HTTP requests',
  labelNames: ['method', 'route', 'status'],
});

const httpDuration = new Histogram({
  name: 'taskflow_frontend_http_request_duration_seconds',
  help: 'HTTP request latency',
  labelNames: ['method', 'route'],
  buckets: [0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0],
});

const buildInfo = new Gauge({
  name: 'taskflow_frontend_build_info',
  help: 'Application build information',
  labelNames: ['version', 'environment'],
});

buildInfo.set({ version: '0.1.0', environment: process.env.NODE_ENV || 'development' }, 1);

// API proxy
const proxy = httpProxy.createProxyServer({
  target: backendUrl,
  changeOrigin: true,
  pathRewrite: {
    '^/api': '/api',
  },
});

proxy.on('error', (err, req, res) => {
  console.error('Proxy error:', err);
  res.writeHead(503, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({ error: 'Service unavailable' }));
});

app.prepare().then(() => {
  const server = http.createServer((req, res) => {
    const startTime = Date.now();
    const parsedUrl = parse(req.url, true);
    const { pathname } = parsedUrl;

    // Metrics endpoint
    if (pathname === '/metrics') {
      res.setHeader('Content-Type', register.contentType);
      res.end(register.metrics());
      return;
    }

    // Health endpoints
    if (pathname === '/healthz' || pathname === '/livez') {
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ status: 'ok' }));
      return;
    }

    if (pathname === '/readyz') {
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ status: 'ready' }));
      return;
    }

    // API proxy
    if (pathname.startsWith('/api/')) {
      proxy.web(req, res);
      return;
    }

    // Track metrics for NextJS routes
    const originalEnd = res.end;
    res.end = function (...args) {
      const duration = (Date.now() - startTime) / 1000;
      const status = res.statusCode;
      const route = pathname;

      httpRequests.labels(req.method, route, status).inc();
      httpDuration.labels(req.method, route).observe(duration);

      return originalEnd.apply(res, args);
    };

    handle(req, res, parsedUrl);
  });

  const port = parseInt(process.env.PORT || '3000', 10);
  server.listen(port, (err) => {
    if (err) throw err;
    console.log(`> Ready on http://localhost:${port}`);
  });
});
