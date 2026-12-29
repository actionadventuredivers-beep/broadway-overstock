#!/usr/bin/env python3
"""Build the static-site Worker: embeds ../index.html (base64) and serves it at the Worker URL.

Usage:  python build.py            -> writes dist/worker.js
Deploy: wrangler deploy (from this folder) or PUT the script via the Cloudflare API.
"""
import base64
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
HTML = (ROOT.parent / "index.html").read_bytes()
B64 = base64.b64encode(HTML).decode("ascii")

WORKER = r'''/**
 * broadway-overstock — serves the hero page (index.html, embedded below as base64).
 * Public address: https://broadway-overstock.wentlandwordsworth.workers.dev/
 * Sharon's chat widget on the page calls the separate "broadway-sharon" Worker.
 */
const SITE_B64 = "__SITE_B64__";

let cached = null;

function siteBytes() {
  if (!cached) {
    const bin = atob(SITE_B64);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    cached = out;
  }
  return cached;
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (request.method !== "GET" && request.method !== "HEAD") {
      return new Response("Method Not Allowed", { status: 405, headers: { Allow: "GET, HEAD" } });
    }
    if (url.pathname === "/" || url.pathname === "/index.html") {
      return new Response(request.method === "HEAD" ? null : siteBytes(), {
        status: 200,
        headers: {
          "Content-Type": "text/html; charset=utf-8",
          "Cache-Control": "public, max-age=300",
          "X-Content-Type-Options": "nosniff",
        },
      });
    }
    if (url.pathname === "/broadway-overstock-hero.html") {
      return Response.redirect(url.origin + "/", 301);
    }
    if (url.pathname === "/health") {
      return new Response(JSON.stringify({ ok: true, site: "broadway-overstock" }), {
        headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
      });
    }
    return new Response("Not Found", { status: 404, headers: { "Content-Type": "text/plain; charset=utf-8" } });
  },
};
'''

out = ROOT / "dist"
out.mkdir(exist_ok=True)
js = WORKER.replace("__SITE_B64__", B64)
(out / "worker.js").write_text(js, encoding="utf-8")
print("index.html", len(HTML), "bytes ->", out / "worker.js", len(js), "bytes")
