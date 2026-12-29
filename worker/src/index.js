/**
 * broadway-sharon — Cloudflare Worker chat proxy for the Broadway Overstock hero page.
 *
 * The page on GitHub Pages posts { messages: [...] } to POST /chat; this worker adds the
 * NVIDIA API key (Worker secret NVIDIA_API_KEY) and forwards the request. The key never
 * reaches the browser, and CORS is only granted to the site origins listed below.
 */

const UPSTREAM = 'https://integrate.api.nvidia.com/v1/chat/completions';
const MODEL = 'nvidia/nemotron-3.5-super-vl-120b-a12b';

// GitHub Pages origin (any path on it) + local preview servers.
const ALLOWED_ORIGINS = [
  'https://broadway-overstock.wentlandwordsworth.workers.dev',
  'https://actionadventuredivers-beep.github.io',
  'http://localhost:8000',
  'http://127.0.0.1:8000',
];

const MAX_MESSAGES = 16;
const MAX_CHARS = 2000;
const MAX_TOKENS = 700;

function corsHeaders(origin) {
  const allowed = !!origin && ALLOWED_ORIGINS.includes(origin);
  return {
    'Access-Control-Allow-Origin': allowed ? origin : ALLOWED_ORIGINS[0],
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization',
    'Access-Control-Max-Age': '86400',
    'Vary': 'Origin',
  };
}

function jsonResponse(obj, status, origin) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      ...corsHeaders(origin),
    },
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const origin = request.headers.get('Origin');

    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: corsHeaders(origin) });
    }
    if (url.pathname === '/health') {
      return jsonResponse({ ok: true, model: MODEL }, 200, origin);
    }
    if (request.method === 'GET') {
      return jsonResponse({ ok: true, service: 'broadway-sharon', use: 'POST /chat with { messages: [...] }' }, 200, origin);
    }
    if (request.method !== 'POST') {
      return jsonResponse({ error: 'method not allowed' }, 405, origin);
    }
    if (url.pathname !== '/chat' && url.pathname !== '/') {
      return jsonResponse({ error: 'not found' }, 404, origin);
    }
    // Soft gate: browsers always send Origin on cross-origin POSTs. Scripts can spoof it,
    // but together with the fixed model / capped tokens / forced Sharon prompt below it
    // keeps this from being a general-purpose open proxy.
    if (origin && !ALLOWED_ORIGINS.includes(origin)) {
      return jsonResponse({ error: 'origin not allowed' }, 403, origin);
    }
    if (!env.NVIDIA_API_KEY) {
      return jsonResponse({ error: 'server not configured' }, 500, origin);
    }

    let payload;
    try {
      payload = await request.json();
    } catch {
      return jsonResponse({ error: 'invalid JSON' }, 400, origin);
    }
    const messages = Array.isArray(payload && payload.messages) ? payload.messages : null;
    if (!messages || messages.length === 0) {
      return jsonResponse({ error: 'messages required' }, 400, origin);
    }
    if (messages.length > MAX_MESSAGES) {
      return jsonResponse({ error: 'too many messages' }, 400, origin);
    }
    const clean = [];
    for (const m of messages) {
      if (!m || typeof m.content !== 'string' || !['system', 'user', 'assistant'].includes(m.role)) {
        return jsonResponse({ error: 'bad message' }, 400, origin);
      }
      clean.push({ role: m.role, content: m.content.slice(0, MAX_CHARS) });
    }
    // Only Sharon's own system prompt is accepted, and only in first position.
    if (clean[0].role !== 'system' || !clean[0].content.startsWith('You are Sharon')) {
      return jsonResponse({ error: 'system prompt must be Sharon' }, 400, origin);
    }
    if (clean.slice(1).some((m) => m.role === 'system')) {
      return jsonResponse({ error: 'unexpected system message' }, 400, origin);
    }

    const body = {
      model: MODEL,
      messages: clean,
      temperature: 0.6,
      max_tokens: MAX_TOKENS,
      stream: false,
    };

    let upstream;
    try {
      upstream = await fetch(UPSTREAM, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ' + env.NVIDIA_API_KEY,
        },
        body: JSON.stringify(body),
      });
    } catch (err) {
      return jsonResponse({ error: 'upstream unreachable' }, 502, origin);
    }

    const text = await upstream.text();
    if (!upstream.ok) {
      return jsonResponse({ error: 'upstream error', status: upstream.status }, 502, origin);
    }
    return new Response(text, {
      status: 200,
      headers: {
        'Content-Type': 'application/json; charset=utf-8',
        'Cache-Control': 'no-store',
        ...corsHeaders(origin),
      },
    });
  },
};
