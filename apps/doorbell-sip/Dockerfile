FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates ffmpeg \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN git init && git fetch --depth=1 https://github.com/Fusseldieb/unifiprotect-sip-bridge.git 1a3e8f47338d71be811ac9013483e7fb9d649725 \
    && git checkout --detach FETCH_HEAD && npm ci --omit=dev \
    && grep -q '^const DEBOUNCE_MS = 1000;' index.js \
    && sed -i 's/^const DEBOUNCE_MS = 1000;/const DEBOUNCE_MS = 120000;/' index.js \
    && grep -q 'if (!s.ext || s.ducked) return;' index.js \
    && sed -i 's/if (!s.ext || s.ducked) return;/if (!s.ext) return; if (s.unDuckTimer) clearTimeout(s.unDuckTimer); if (s.ducked) return;/; s/}, 250);/}, 500);/' index.js \
    && grep -q '^startGo2Rtc();' index.js \
    && grep -q 'app.post(WEBHOOK_PATH, async' index.js \
    && sed -i "s/app.post(WEBHOOK_PATH, async (req, res) => {/app.all(WEBHOOK_PATH, async (req, res) => { if (!['GET', 'POST'].includes(req.method)) return res.sendStatus(405);/" index.js \
    && sed -i '/^startGo2Rtc();/d; s/ARI and go2rtc are active/ARI is active/' index.js \
    && sed 's/{{RX_PORT_FROM_ASTERISK}}/9999/' sdp/from_asterisk.sdp.template > sdp/from_asterisk_9999.sdp
RUN grep -q 'app.listen(WEBHOOK_PORT, WEBHOOK_BIND)' index.js \
    && sed -i 's/app.listen(WEBHOOK_PORT, WEBHOOK_BIND);/app.listen(process.env.WEBHOOK_SOCKET);/' index.js \
    && mkdir -p /run/doorbell && chown node:node /run/doorbell
COPY start.js gateway.js protect-events.js ./
USER node
CMD ["node", "start.js"]
