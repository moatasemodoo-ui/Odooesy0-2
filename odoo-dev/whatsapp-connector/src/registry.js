"use strict";

/**
 * Persistent session registry (multi-tenant, 2026-12-11).
 *
 * Env-configured sessions (WHATSAPP_SESSIONS) belong to the provider's
 * control database. SaaS tenant sessions register themselves through
 * the signed QR-start command from their own Odoo database and are
 * persisted here so they survive connector restarts:
 *   { "<session_key>": { db, baseUrl, host } }
 * Routing values come only from signed Odoo commands; the shared
 * secret lives solely in the Odoo/connector server environments, so
 * a tenant user cannot forge another tenant's routing.
 */

const fs = require("fs");
const path = require("path");

const config = require("./config");
const logger = require("./logger");

const registryPath = path.join(config.dataDir, "registry.json");

function loadRegistry() {
  try {
    const raw = fs.readFileSync(registryPath, "utf8");
    const parsed = JSON.parse(raw);
    if (parsed && typeof parsed === "object") return parsed;
  } catch (_) {
    /* first run: no registry yet */
  }
  return {};
}

function saveRegistry(registry) {
  const tmp = `${registryPath}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(registry, null, 2));
  fs.renameSync(tmp, registryPath);
}

function registerSession(registry, sessionKey, routing) {
  registry[sessionKey] = {
    db: routing.db || null,
    baseUrl: routing.baseUrl || null,
    host: routing.host || null,
  };
  saveRegistry(registry);
  logger.info(
    { session: sessionKey, db: registry[sessionKey].db },
    "Session registered"
  );
}

module.exports = { loadRegistry, registerSession };
