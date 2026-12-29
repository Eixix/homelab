const env = process.env
const required = ['ARI_PASS', 'PROTECT_API_KEY', 'CAMERA_ID', 'WEBHOOK_TOKEN']
for (const name of required) {
  if (!env[name]) throw new Error(name + ' is required')
}
if (!/^https:\/\/[^/@\s]+$/.test(env.PROTECT_BASE)) throw new Error('Invalid PROTECT_BASE')
if (!/^PJSIP\/vodafone\/sip:\+?[0-9]{5,15}@[a-zA-Z0-9.-]+(?::[0-9]{1,5})?$/.test(env.RING_ENDPOINTS)) {
  throw new Error('Configure a Vodafone destination number')
}
if (env.WEBHOOK_TOKEN.length < 32) throw new Error('WEBHOOK_TOKEN is too short')
// The IVR healthcheck also covers the independent secondary line.
async function start() {
  const auth = Buffer.from(env.ARI_USER + ':' + env.ARI_PASS).toString('base64')
  for (let attempt = 0; attempt < 30; attempt++) {
    const response = await fetch(env.ARI_URL + '/ari/api-docs/resources.json', {
      headers: { Authorization: 'Basic ' + auth },
      signal: AbortSignal.timeout(2000),
    }).catch(() => null)
    if (response?.ok) {
      require('./index.js')
      return
    }
    if (response?.status === 401) throw new Error('ARI authentication failed')
    await new Promise(resolve => setTimeout(resolve, 1000))
  }
  throw new Error('ARI is unavailable')
}

start()
