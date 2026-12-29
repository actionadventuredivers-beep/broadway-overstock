# Broadway Overstock & Liquidation Depot — Hero Page + Sharon Chatbot

Single-page hero site for Broadway Overstock & Liquidation Depot (opening soon on Willow Ave, Long Branch, NJ) with a virtual assistant named **Sharon**.

**Live site:** https://broadway-overstock.wentlandwordsworth.workers.dev/

## Architecture

```
index.html                 — the whole site (fonts + photos embedded)
site-worker/build.py       — builds site-worker/dist/worker.js from index.html
site-worker/wrangler.toml  — Cloudflare Worker "broadway-overstock" (serves the page)
worker/src/index.js        — Cloudflare Worker "broadway-sharon" (chat backend)
worker/wrangler.toml       — its config
local-server.py            — optional local dev server (static files + /api/chat)
```

- **Page hosting:** the `broadway-overstock` Worker returns `index.html` for `/` and `/index.html`
  and 301-redirects `/broadway-overstock-hero.html` → `/`. Rebuild + redeploy after editing the page:
  `python site-worker/build.py` then `wrangler deploy` inside `site-worker/`.
- **Chat backend:** the page posts `{ messages: [...] }` to
  `https://broadway-sharon.wentlandwordsworth.workers.dev/chat`. The Worker adds the NVIDIA API key
  (Cloudflare **secret** `NVIDIA_API_KEY`), forces the model and Sharon's system prompt, caps
  `max_tokens` at 700, and only allows these origins: the `broadway-overstock…workers.dev` site,
  `https://actionadventuredivers-beep.github.io` (GitHub Pages mirror) and `http://localhost:8000`.
- In a local preview (`http://localhost:8000/…`) the widget posts to same-origin `/api/chat`
  (`local-server.py`). Opened as `file://` it shows a "run the server" note.
- NVIDIA's endpoint sends no CORS headers, so the browser cannot call it directly — hence the proxy.

## Files

| File | Purpose |
|------|---------|
| `index.html` | Hero page + gallery + map banner + Sharon chat UI (no secrets) |
| `site-worker/build.py` | Embeds `index.html` into the site Worker |
| `site-worker/dist/worker.js` | Generated output (git-ignored) |
| `worker/src/index.js` | Chat proxy Worker (`POST /chat`, `GET /health`) |
| `local-server.py` | Local preview: static files + `POST /api/chat` |
| `broadway-overstock-hero.html` | Old filename; redirects to `./` |

## Deploy notes

- Workers were deployed with `wrangler deploy` (needs Workers Scripts edit). Secrets:
  `wrangler secret put NVIDIA_API_KEY` inside `worker/`.
- GitHub Pages (`main` branch root) still mirrors the page at
  `https://actionadventuredivers-beep.github.io/broadway-overstock/`; the Workers URL above is the
  public address to share.

## Local preview

```bash
set NVIDIA_API_KEY=nvapi-YOUR_KEY     # PowerShell: $env:NVIDIA_API_KEY="nvapi-YOUR_KEY"
python local-server.py
# open http://localhost:8000/index.html
```

## Security notes

- No API key in `index.html` or anywhere in this repo; the key lives in the `broadway-sharon`
  Worker secret and (for local dev only) in your environment.
- The chat Worker is not a general-purpose LLM proxy: model, system prompt, token cap and origins
  are enforced server-side. For heavier use, add rate limiting.
