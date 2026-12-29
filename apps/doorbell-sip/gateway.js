const http = require('node:http')
const socketPath = '/run/doorbell/webhook.sock'

http.createServer((request, response) => {
  if (request.url !== '/doorbell/ring' || !['GET', 'POST'].includes(request.method)) {
    response.writeHead(404).end()
    return
  }
  const upstream = http.request({
    socketPath,
    path: request.url,
    method: request.method,
    headers: { 'X-Token': request.headers['x-token'] || '' },
    timeout: 5000,
  }, result => {
    response.writeHead(result.statusCode)
    result.pipe(response)
  })
  upstream.on('timeout', () => upstream.destroy())
  upstream.on('error', () => response.writeHead(503).end())
  request.resume()
  upstream.end()
}).listen(3000)
