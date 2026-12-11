"use strict";

const {
  default: makeWASocket,
  useMultiFileAuthState,
  DisconnectReason,
  fetchLatestBaileysVersion,
  makeCacheableSignalKeyStore,
  isJidGroup,
} = require("@whiskeysockets/baileys");
const QRCode = require("qrcode");

const config = require("./config");
const logger = require("./logger");
const { OdooClient } = require("./odoo");
const { handleInboundUpsert, handleMessageUpdates, sendOutbound } = require("./handlers");

// fetchLatestBaileysVersion is a network call; caching it removes
// seconds from every QR generation after the first.
let _cachedVersion = null;
async function cachedBaileysVersion() {
  if (!_cachedVersion) {
    const { version } = await fetchLatestBaileysVersion();
    _cachedVersion = version;
  }
  return _cachedVersion;
}

class WhatsAppSession {
  constructor(sessionKey, routing = {}) {
    this.sessionKey = sessionKey;
    this.routing = routing; // { db, baseUrl, host }
    this.odoo = new OdooClient(routing);
    this.socket = null;
    this.lastQr = null;
    this.lastQrReportedAt = 0;
    this.connecting = false;
    this.connected = false;
    this.retryTimer = null;
    // True once WhatsApp credentials are registered (paired). An
    // unpaired session must NOT auto-loop QR cycles: pairing starts
    // only when the owner presses «إنشاء رمز QR» in Odoo
    // (owner order 2026-12-11).
    this.registered = false;
    // Track last inbound per chat (for the 24h customer-service window).
    this.lastInboundAt = new Map(); // remoteJid -> Date
  }

  setRouting(routing) {
    this.routing = routing;
    this.odoo = new OdooClient(routing);
  }

  get authDir() {
    return config.authDirFor(this.sessionKey);
  }

  async start() {
    logger.info({ session: this.sessionKey }, "Starting WhatsApp session");
    await this.connect();
    // Send a heartbeat to Odoo so the number reflects reality if we are up but
    // the socket is idle. The outbox poller also acts as a liveness signal.
  }

  async connect() {
    if (this.connecting) return;
    this.connecting = true;
    try {
      const { state, saveCreds } = await useMultiFileAuthState(this.authDir);
      this.registered = Boolean(state.creds && state.creds.registered);
      const version = await cachedBaileysVersion();
      const socket = makeWASocket({
        version,
        auth: {
          creds: state.creds,
          keys: makeCacheableSignalKeyStore(state.keys, logger),
        },
        logger: logger.child({ session: this.sessionKey, component: "baileys" }),
        printQRInTerminal: false,
        browser: ["FlousFlow", "Chrome", "20.0.04"],
        markOnlineOnConnect: true,
        syncFullHistory: false,
        generateHighQualityLinkPreview: false,
      });
      this.socket = socket;

      socket.ev.on("connection.update", (update) => this._onConnectionUpdate(update));
      socket.ev.on("creds.update", saveCreds);
      socket.ev.on("messages.upsert", (payload) => this._onMessagesUpsert(payload));
      socket.ev.on("messages.update", (updates) => handleMessageUpdates(this, updates));
    } catch (err) {
      logger.error({ session: this.sessionKey, err: err.message }, "Failed to start Baileys socket");
      this._scheduleReconnect();
    } finally {
      this.connecting = false;
    }
  }

  async _onConnectionUpdate(update) {
    const { connection, lastDisconnect, qr } = update;
    if (qr) {
      this.lastQr = qr;
      await this._reportQr(qr);
    }
    if (connection === "connecting") {
      this.connected = false;
      await this._safeReport("connecting");
    } else if (connection === "open") {
      this.connected = true;
      this.registered = true;
      this.lastQr = null;
      logger.info({ session: this.sessionKey }, "WhatsApp connected");
      await this._safeReport("connected");
    } else if (connection === "close") {
      this.connected = false;
      const statusCode = lastDisconnect?.error?.output?.statusCode;
      logger.warn({ session: this.sessionKey, statusCode }, "WhatsApp connection closed");
      if (statusCode === DisconnectReason.loggedOut) {
        // Credentials are gone; the number must be re-paired.
        this.socket = null;
        await this._safeReport("disabled", "Session was logged out; scan the QR again.");
        await this._clearAuthAndRestart();
        return;
      }
      const shouldReconnect =
        statusCode === DisconnectReason.connectionClosed ||
        statusCode === DisconnectReason.connectionLost ||
        statusCode === DisconnectReason.restartRequired ||
        statusCode === DisconnectReason.timedOut ||
        statusCode === undefined ||
        statusCode === DisconnectReason.badSession;
      if (shouldReconnect && !this.registered) {
        // QR expired unscanned. Stop here — the next QR is generated
        // only when the owner presses the button in Odoo.
        this.socket = null;
        this.lastQr = null;
        await this._safeReport(
          "reconnect",
          "انتهت صلاحية رمز QR دون مسح. اضغط «إنشاء رمز QR» لتوليد رمز جديد."
        );
      } else if (shouldReconnect) {
        await this._safeReport("reconnect", "Connection lost; reconnecting.");
        this._scheduleReconnect();
      } else {
        await this._safeReport("error", lastDisconnect?.error?.message || `Disconnected (${statusCode})`);
        this._scheduleReconnect();
      }
    }
  }

  async _reportQr(qr) {
    const now = Date.now();
    if (now - this.lastQrReportedAt < config.qrReportEveryMs) return;
    this.lastQrReportedAt = now;
    try {
      const png = await QRCode.toBuffer(qr, { type: "png", width: 512, margin: 2 });
      const qrImage = png.toString("base64");
      await this.odoo.reportSession(this.sessionKey, { state: "qr", qrImage });
      logger.debug({ session: this.sessionKey }, "QR image reported to Odoo");
    } catch (err) {
      logger.warn({ session: this.sessionKey, err: err.message }, "Failed to report QR to Odoo");
    }
  }

  async _safeReport(state, errorSummary) {
    try {
      await this.odoo.reportSession(this.sessionKey, { state, errorSummary });
    } catch (err) {
      logger.warn({ session: this.sessionKey, state, err: err.message }, "Failed to report session state");
    }
  }

  _scheduleReconnect() {
    if (this.retryTimer) return;
    logger.info({ session: this.sessionKey }, `Reconnecting in ${config.connectRetryMs}ms`);
    this.retryTimer = setTimeout(async () => {
      this.retryTimer = null;
    // True once WhatsApp credentials are registered (paired). An
    // unpaired session must NOT auto-loop QR cycles: pairing starts
    // only when the owner presses «إنشاء رمز QR» in Odoo
    // (owner order 2026-12-11).
    this.registered = false;
      await this.connect();
    }, config.connectRetryMs);
  }

  async _clearAuthAndRestart() {
    // Remove the stale credentials so a fresh QR is issued, then reconnect.
    const fs = require("fs");
    try {
      fs.rmSync(this.authDir, { recursive: true, force: true });
    } catch (_) {
      /* ignore */
    }
    if (this.socket) {
      try {
        this.socket.end(undefined);
      } catch (_) {
        /* ignore */
      }
      this.socket = null;
    }
    this._scheduleReconnect();
  }

  async _onMessagesUpsert({ messages, type }) {
    if (type !== "notify" && type !== "append") return;
    for (const msg of messages) {
      await handleInboundUpsert(this, msg);
    }
  }

  /**
   * Owner pressed «إنشاء رمز QR» in Odoo: start pairing NOW.
   * Cancels any pending retry, resets the QR report throttle so the
   * first QR is pushed immediately, and re-reports the current QR
   * instantly when a pairing socket is already alive.
   */
  async requestQr() {
    if (this.connected) return { status: "already_connected" };
    if (this.retryTimer) {
      clearTimeout(this.retryTimer);
      this.retryTimer = null;
    }
    this.lastQrReportedAt = 0;
    if (this.socket && this.lastQr) {
      await this._reportQr(this.lastQr);
      return { status: "qr_reported" };
    }
    if (this.socket) {
      try { this.socket.end(undefined); } catch (_) { /* ignore */ }
      this.socket = null;
    }
    await this.connect();
    return { status: "connecting" };
  }

  /** Send one outbound message that was claimed from Odoo. */
  async send(claimed) {
    return sendOutbound(this, claimed);
  }
}

module.exports = { WhatsAppSession };
