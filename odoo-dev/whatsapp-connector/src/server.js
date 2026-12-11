"use strict";

/**
 * Internal command server: Odoo -> connector.
 *
 * Built for the «إنشاء رمز QR» button (owner order 2026-12-11): the
 * owner presses the button in the number form, Odoo calls
 * POST /sessions/<key>/qr/start, and pairing starts immediately
 * instead of the old automatic QR loop.
 *
 * Authentication mirrors signer.js / signing.py exactly:
 *   canonical = timestamp \n nonce \n raw_body
 *   signature = HMAC-SHA256(secret, canonical).hexdigest()
 * with a 300-second timestamp window. The port is never published
 * outside the Docker network; signing is defence in depth.
 */

const http = require("http");
const crypto = require("crypto");

const config = require("./config");
const { WhatsAppSession } = require("./wa");
const { registerSession } = require("./registry");
const logger = require("./logger");
const {
  TIMESTAMP_HEADER,
  NONCE_HEADER,
  SIGNATURE_HEADER,
} = require("./signer");

const MAX_BODY_BYTES = 64 * 1024;
const seenNonces = new Map(); // nonce -> expiry epoch seconds

function verifySignature(req, rawBody) {
  const timestamp = String(req.headers[TIMESTAMP_HEADER.toLowerCase()] || "").trim();
  const nonce = String(req.headers[NONCE_HEADER.toLowerCase()] || "").trim();
  const signature = String(req.headers[SIGNATURE_HEADER.toLowerCase()] || "")
    .trim()
    .toLowerCase();
  if (!timestamp || !nonce || !signature) return "missing_signature";
  const requestTime = parseInt(timestamp, 10);
  if (!Number.isFinite(requestTime)) return "invalid_timestamp";
  const now = Math.floor(Date.now() / 1000);
  if (Math.abs(now - requestTime) > 300) return "stale_request";
  if (nonce.length < 16 || nonce.length > 128) return "invalid_nonce";
  const canonical = `${timestamp}\n${nonce}\n${rawBody}`;
  const expected = crypto
    .createHmac("sha256", config.secret)
    .update(canonical, "utf8")
    .digest("hex");
  const a = Buffer.from(expected, "utf8");
  const b = Buffer.from(signature, "utf8");
  if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {
    return "invalid_signature";
  }
  for (const [seen, expiry] of seenNonces) {
    if (expiry < now) seenNonces.delete(seen);
  }
  if (seenNonces.has(nonce)) return "replayed_request";
  seenNonces.set(nonce, now + 600);
  return null;
}

function sendJson(res, status, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(status, { "Content-Type": "application/json" });
  res.end(body);
}

function startCommandServer(sessions, registry = {}) {
  const server = http.createServer((req, res) => {
    const chunks = [];
    let size = 0;
    req.on("data", (chunk) => {
      size += chunk.length;
      if (size > MAX_BODY_BYTES) {
        sendJson(res, 413, { error: "body_too_large" });
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", async () => {
      const rawBody = Buffer.concat(chunks).toString("utf8");
      const url = new URL(req.url, "http://connector");
      if (req.method === "GET" && url.pathname === "/health") {
        return sendJson(res, 200, { ok: true });
      }
      const match = url.pathname.match(/^\/sessions\/([^/]+)\/qr\/start$/);
      if (req.method !== "POST" || !match) {
        return sendJson(res, 404, { error: "not_found" });
      }
      const authError = verifySignature(req, rawBody);
      if (authError) {
        logger.warn({ error: authError }, "Rejected unsigned connector command");
        return sendJson(res, 401, { error: authError });
      }
      const sessionKey = decodeURIComponent(match[1]);
      let payload = {};
      try { payload = JSON.parse(rawBody || "{}"); } catch (_) { /* empty */ }
      // Routing sent by the calling Odoo database in the signed body.
      // First press from a tenant registers its session here; later
      // presses refresh the routing (e.g. after a domain change).
      const routing = {
        db: payload.db || null,
        baseUrl: payload.odoo_base_url || null,
        host: payload.odoo_host || null,
      };
      let session = sessions.get(sessionKey);
      if (!session) {
        if (!routing.db) {
          return sendJson(res, 404, { error: "unknown_session" });
        }
        session = new WhatsAppSession(sessionKey, routing);
        sessions.set(sessionKey, session);
        registerSession(registry, sessionKey, routing);
      } else if (routing.db) {
        session.setRouting(routing);
        registerSession(registry, sessionKey, routing);
      }
      try {
        const result = await session.requestQr();
        logger.info({ session: sessionKey, result }, "QR requested from Odoo");
        return sendJson(res, 200, { session_key: sessionKey, ...result });
      } catch (err) {
        logger.error(
          { session: sessionKey, err: err.message },
          "QR request failed"
        );
        return sendJson(res, 500, { error: "qr_request_failed" });
      }
    });
  });
  server.listen(config.httpPort, "0.0.0.0", () => {
    logger.info({ port: config.httpPort }, "Connector command server listening");
  });
  return () => server.close();
}

module.exports = { startCommandServer };
