const http = require('node:http')
const WebSocket = require('ws')

function subscribeToRings(env) {
  const url = new URL('/proxy/protect/integration/v1/subscribe/events', env.PROTECT_BASE)
  url.protocol = 'wss:'
  let lastRing = 0

  function connect() {
    const socket = new WebSocket(url, {
      headers: { 'X-API-Key': env.PROTECT_API_KEY },
      // The local Protect console uses the same self-signed certificate as the talkback API.
      rejectUnauthorized: false,
      handshakeTimeout: 10_000,
      followRedirects: false,
    })
    let alive = true
    const heartbeat = setInterval(() => {
      if (!alive) return socket.terminate()
      alive = false
      if (socket.readyState === WebSocket.OPEN) socket.ping()
    }, 30_000)
    socket.on('open', () => console.log('Protect event subscription connected'))
    socket.on('pong', () => { alive = true })
    socket.on('error', () => console.warn('Protect event connection failed'))
    socket.on('close', () => {
      clearInterval(heartbeat)
      setTimeout(connect, 5000)
    })
    socket.on('message', raw => {
      let event
      try {
        event = JSON.parse(raw)
      } catch {
        return
      }
      const item = event.item
      if (event.type !== 'add' || item?.type !== 'ring' || item.device !== env.CAMERA_ID) return
      if (!Number.isFinite(item.start) || item.start <= lastRing || Math.abs(Date.now() - item.start) > 30_000) return
      lastRing = item.start
      const request = http.request({
        socketPath: env.WEBHOOK_SOCKET,
        path: env.WEBHOOK_PATH,
        method: 'GET',
        headers: { 'X-Token': env.WEBHOOK_TOKEN },
        timeout: 5000,
      }, response => {
        response.resume()
        console.log('Protect ring forwarded to bridge, HTTP', response.statusCode)
      })
      request.on('timeout', () => request.destroy())
      request.on('error', () => console.error('Protect ring could not reach bridge'))
      request.end()
    })
  }
  connect()
}

if (require.main === module) subscribeToRings(process.env)
module.exports = { subscribeToRings }
