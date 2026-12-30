# go2rtc and the doorbell

The `unifi_doorbell` stream provides video and audio from Protect with H.264 conversion and an Opus talkback channel. The existing `doorbell` stream serves the other camera.

## Setup

Enable secure RTSPS with audio in Protect. Set `GO2RTC_DOORBELL_CONFIG=/etc/go2rtc/doorbell.yaml`, `DOORBELL_PROTECT_HOST`, `DOORBELL_RTSP_ALIAS`, `DOORBELL_CAMERA_ID` and `UNIFI_API_KEY` in the deployment environment. Generate a key as an administrator in Protect under Integrations.

## Home Assistant

Install WebRTC Camera via HACS, select the existing server at `https://go2rtc.home/` and add the [dashboard card](https://github.com/Eixix/homelab/blob/main/config/homeassistant/doorbell-card.yaml). Grant microphone access. WebRTC requires a reachable ICE candidate or TURN relay. The station and app can listen together. Only one microphone speaks at a time.

## Phone calls

The [SIP bridge](doorbell-sip.md) uses local RTSP and a separate Protect talkback session. Configure the Vodafone primary line, `DOORBELL_PROTECT_BASE`, `DOORBELL_ARI_PASSWORD` and `DOORBELL_WEBHOOK_TOKEN`. Generate the two secrets independently. See [webhook troubleshooting](doorbell-webhook.md).
