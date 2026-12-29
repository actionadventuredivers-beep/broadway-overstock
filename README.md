# Broadway Overstock & Liquidation Depot — Hero Page + Sharon Chatbot

A single-page hero site for Broadway Overstock & Liquidation Depot (opening soon in Long Branch, NJ) with a virtual assistant named **Sharon**.

## Architecture

```
frontend/index.html   — served to the browser; NO API key embedded
backend/app.py        — Flask proxy; holds NVIDIA API key server-side
```

The frontend calls `POST /api/chat` on your backend. The backend adds the NVIDIA API key (from an environment variable) and forwards the request to NVIDIA NIM. This keeps the key out of the browser and out of Git.

## Files

| File | Purpose |
|------|---------|
| `frontend/index.html` | Hero page + Sharon chat UI (no secrets) |
| `backend/app.py` | Flask proxy server with NVIDIA NIM integration |
| `.env.example` | Template for environment variables |
| `.gitignore` | Excludes `.env`, `__pycache__`, etc. |

## Local Development

1. Copy `.env.example` to `.env` and add your NVIDIA API key:
   ```bash
   cp .env.example .env
   # Edit .env and set NVIDIA_API_KEY=nvapi-YOUR_KEY
   ```

2. Start the backend:
   ```bash
   python backend/app.py
   ```

3. Open `http://localhost:8000/` in your browser.

## Deploy to GitHub (Frontend Only)

**Never commit your `.env` or any file containing the API key.**

1. Initialize a repo:
   ```bash
   git init
   git add .
   git commit -m "Initial commit: hero page + Sharon chat backend"
   ```

2. Create a new repository on GitHub (do NOT initialize with README).

3. Add the remote and push:
   ```bash
   git remote add origin https://github.com/YOUR_USERNAME/broadway-overstock.git
   git branch -M main
   git push -u origin main
   ```

4. Add your `NVIDIA_API_KEY` as a **Repository Secret** or **Environment Variable** in your hosting platform (e.g., Render, Railway, Fly.io, PythonAnywhere, or your own server). The `.env` file is in `.gitignore` and will not be pushed.

## Production Deployment

Deploy `backend/app.py` to any Python hosting platform with the `NVIDIA_API_KEY` environment variable set. Serve `frontend/index.html` from the same origin (or configure CORS in `app.py` if serving from a different domain).

The backend CORS is currently permissive (`CORS(app)`). For production, restrict it to your domain:
```python
CORS(app, origins=["https://your-domain.com"])
```

## Security

- The NVIDIA API key lives only in `.env` (server-side, never committed).
- The frontend contains no secrets.
- Rotate your key immediately if it is ever accidentally committed.
- For highest security, add rate limiting and request validation to `/api/chat`.
