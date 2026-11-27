# QuickTools Video & Audio API (starter)

This API powers the optional Video & Audio page. GitHub Pages hosts the static frontend only; it cannot run Python, yt-dlp, or FFmpeg.

## Authorized use only
Use only media you own, public-domain content, or content you have permission to save. Follow source platform terms. This starter does not bypass DRM, paywalls, private-account access, or authentication restrictions. Some URLs may fail or require sign-in; the starter intentionally does not support cookies or private access.

## Requirements
- Python 3.11+
- FFmpeg installed on PATH (MP3 extraction and merging)
- A server with storage/bandwidth and HTTPS

## Local run
```bash
pip install -r requirements.txt
export QUICKTOOLS_API_KEY="use-a-long-random-secret"
export QUICKTOOLS_ALLOWED_ORIGINS="https://suminuj.github.io,http://localhost:8000"
uvicorn main:app --host 0.0.0.0 --port 8000
```
Check `/health`. POST `/api/download` with Bearer API key and JSON:
```json
{"url":"https://www.youtube.com/watch?v=YOUR_OWN_VIDEO_ID","format":"mp4","quality":"720"}
```
Formats: mp4 or mp3. Quality: best, 720, or 480.

## Environment
- `QUICKTOOLS_API_KEY`: required secret; never commit it.
- `QUICKTOOLS_ALLOWED_ORIGINS`: comma-separated origins; defaults to QuickTools GitHub Pages.
- `QUICKTOOLS_MAX_BYTES`: max output bytes; default 250 MiB.

## Before public launch
This is a starter, not production-ready. Add persistent rate limiting, per-user quotas, job timeouts, monitoring, secure temp cleanup, abuse controls, and a source/platform compliance review. Never expose an unauthenticated public endpoint or put the API key in frontend code. Instagram links may fail; platform extractors change frequently.
