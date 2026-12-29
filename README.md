# Broadway Overstock & Liquidation Depot — Hero Page + Sharon Chatbot

Single-page hero site for Broadway Overstock & Liquidation Depot (opening soon on Willow Ave, Long Branch, NJ) with a virtual assistant named **Sharon**.

**Live site:** https://actionadventuredivers-beep.github.io/broadway-overstock/ (project page on the same GitHub account as the aadivers site; the account root domain is not used by this project)

## Architecture

```
index.html            — the whole site (fonts + photos embedded; served by GitHub Pages)
worker/src/index.js   — Cloudflare Worker "broadway-sharon": the chat backend (production)
worker/wrangler.toml  — Worker config
local-server.py       — optional local dev server (same /api/chat contract as the Worker)
```

The browser never sees the NVIDIA API key:

- On the live site, Sharon's widget posts `{ messages: [...] }` to
  `https://broadway-sharon.wentlandwordsworth.workers.dev/chat`. The Worker adds the key
  (stored as the Cloudflare **secret** `NVIDIA_API_KEY`), forces the model and Sharon's system
  prompt, caps `max_tokens`, and only allows the site's origins (CORS).
- In a local preview (`http://localhost:8000/...`) the widget posts to the same-origin
  `/api/chat`, which `local-server.py` implements.

NVIDIA's endpoint (`integrate.api.nvidia.com`) sends no CORS headers, so the browser cannot
call it directly — that is why a small proxy is required.

## Files

| File | Purpose |
|------|---------|
| `index.html` | Hero page + gallery + map banner + Sharon chat UI (no secrets) |
| `broadway-overstock-hero.html` | Redirects to `./` (old local filename still works) |
| `worker/src/index.js` | Cloudflare Worker chat proxy (`POST /chat`, `GET /health`) |
| `worker/wrangler.toml` | Worker name / entry / compatibility date |
| `local-server.py` | Local preview server: static files + `POST /api/chat` |

## Chat backend (Cloudflare Worker)

Deployed at `https://broadway-sharon.wentlandwordsworth.workers.dev`:

- `POST /chat` → body `{ "messages": [ {role, content}, ... ] }` → returns the OpenAI-style
  completion JSON from NVIDIA (`choices[0].message.content`).
- `GET /health` → `{ "ok": true, "model": "..." }`.
- CORS allowed origins: `https://actionadventuredivers-beep.github.io`, `http://localhost:8000`,
  `http://127.0.0.1:8000`. Any other `Origin` gets `403`.
- Requests must start with Sharon's system prompt (`"You are Sharon…"`), max 16 messages,
  2000 chars each, `max_tokens` fixed at 700.

Redeploy after editing the Worker:

```bash
cd worker
wrangler deploy
wrangler secret put NVIDIA_API_KEY   # only needed when rotating the key
```

## Local preview

```bash
set NVIDIA_API_KEY=nvapi-YOUR_KEY     # PowerShell: $env:NVIDIA_API_KEY="nvapi-YOUR_KEY"
python local-server.py
# open http://localhost:8000/index.html
```

## GitHub Pages

Pages serves the `main` branch, root folder (`/`). Any push to `main` goes live at
https://actionadventuredivers-beep.github.io/broadway-overstock/.

## Security notes

- No API key in `index.html` or anywhere in this repo; the key lives in the Cloudflare Worker
  secret and (for local dev only) in your environment.
- The Worker is not a general-purpose LLM proxy: model, system prompt, token cap and origins
  are enforced server-side. For heavier use, add rate limiting (e.g. a Workers KV counter per IP).
