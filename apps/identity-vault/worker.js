// Private creator identity registry: owner-only, human-verified (creator's requirement, 2026-12-11).
//
// One Cloudflare Worker (free plan, no card): it serves the owner's page and a small API. The hive has NO credentials
// for it: the owner deploys it from their own Cloudflare account (see README.md), and the hive's code never calls it.
//
// Layers (all must pass):
//   1. CAPTCHA: Cloudflare Turnstile, checked on the server (siteverify) before any login challenge is issued.
//   2. Owner authentication: a passkey (fingerprint / screen lock / hardware security key), user verification required,
//      verified on the server (WebAuthn signature over a fresh one-time challenge).
//   3. Server-side authorisation: a short session (10 min, HttpOnly cookie bound to the browser) is required for every
//      read; there is no other way in, and no API that lists or returns identities without it.
//   4. Encryption on the owner's device: the registry is encrypted in the browser before it is sent. The server, the
//      hive, Cloudflare and any backup only ever hold ciphertext. The key comes from the passkey itself (WebAuthn PRF),
//      or from the owner's paper recovery code; neither ever reaches the server.
// Plus: every attempt is logged; repeated failures are rate-limited and locked; the owner is alerted (ntfy) on every
// login, lock, new passkey and recovery use. New passkeys can be added only with the owner's one-time setup code
// (a Worker secret only the owner sets) for the first one, and only from a logged-in session afterwards.
// Recovery if Turnstile is unavailable: the paper recovery code replaces the CAPTCHA step (passkey still required),
// limited to 3 tries a day, and the owner is alerted every time.
//
// Bindings (set by the owner in the Cloudflare dashboard): KV namespace VAULT; secrets TURNSTILE_SECRET,
// SETUP_CODE, ALERT_TOPIC (a private ntfy topic name), IP_SALT; variable TURNSTILE_SITEKEY.

const SESSION_S = 600;            // a login lasts 10 minutes
const CHALLENGE_S = 300;          // a login challenge must be used within 5 minutes
const WINDOW_S = 900;             // rate-limit window: 15 minutes
const MAX_FAILS_IP = 5;           // failures per address per window before a lock
const MAX_FAILS_ALL = 20;         // failures from everyone per hour before a global lock
const LOCK_S = 3600;              // lock length
const MAX_RECOVERY_PER_DAY = 3;
const LOG_KEEP_S = 400 * 86400;   // access log kept a little over a year
const enc = new TextEncoder();

// ---- small helpers ------------------------------------------------------------------------------------------------
const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unb64u = (s) => Uint8Array.from(atob(String(s).replace(/-/g, "+").replace(/_/g, "/") + "===".slice((String(s).length + 3) % 4)), c => c.charCodeAt(0));
const rand = (n = 32) => crypto.getRandomValues(new Uint8Array(n));
const sha256 = async (data) => new Uint8Array(await crypto.subtle.digest("SHA-256", typeof data === "string" ? enc.encode(data) : data));
const hex = (u8) => Array.from(u8, b => b.toString(16).padStart(2, "0")).join("");
function same(a, b) {   // constant-time comparison of two byte arrays / strings
  a = typeof a === "string" ? enc.encode(a) : a; b = typeof b === "string" ? enc.encode(b) : b;
  let d = a.length ^ b.length;
  for (let i = 0; i < Math.max(a.length, b.length); i++) d |= (a[i % (a.length || 1)] || 0) ^ (b[i % (b.length || 1)] || 0);
  return d === 0;
}
const json = (obj, status = 200, headers = {}) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json", "cache-control": "no-store", ...SECURITY_HEADERS, ...headers } });
const deny = (status = 401) => json({ ok: false, error: status === 429 ? "Too many attempts. Try again later." : "Not allowed." }, status);

const SECURITY_HEADERS = {
  "content-security-policy": "default-src 'none'; script-src 'self' 'unsafe-inline' https://challenges.cloudflare.com; " +
    "frame-src https://challenges.cloudflare.com; connect-src 'self'; style-src 'unsafe-inline'; img-src 'self' data:; " +
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
  "x-frame-options": "DENY", "referrer-policy": "no-referrer", "x-content-type-options": "nosniff",
  "strict-transport-security": "max-age=63072000", "permissions-policy": "camera=(), microphone=(), geolocation=()",
  "x-robots-tag": "noindex, nofollow",
};

// ---- minimal CBOR (what WebAuthn attestation needs) ---------------------------------------------------------------
function cbor(buf) {
  let p = 0;
  const u = (n) => { let v = 0; for (let i = 0; i < n; i++) v = v * 256 + buf[p++]; return v; };
  function item() {
    const ib = buf[p++], mt = ib >> 5, ai = ib & 31;
    let len = ai < 24 ? ai : ai === 24 ? u(1) : ai === 25 ? u(2) : ai === 26 ? u(4) : ai === 27 ? u(8) : NaN;
    if (Number.isNaN(len)) throw new Error("unsupported CBOR");
    switch (mt) {
      case 0: return len;
      case 1: return -1 - len;
      case 2: { const v = buf.slice(p, p + len); p += len; return v; }
      case 3: { const v = new TextDecoder().decode(buf.slice(p, p + len)); p += len; return v; }
      case 4: { const a = []; for (let i = 0; i < len; i++) a.push(item()); return a; }
      case 5: { const m = new Map(); for (let i = 0; i < len; i++) { const k = item(); m.set(k, item()); } return m; }
      case 7: return ai === 20 ? false : ai === 21 ? true : null;
      default: throw new Error("unsupported CBOR type");
    }
  }
  const v = item();
  return { value: v, end: p };
}

function parseAuthData(ad) {
  const flags = ad[32], out = { rpIdHash: ad.slice(0, 32), up: !!(flags & 1), uv: !!(flags & 4),
    signCount: (ad[33] << 24 >>> 0) + (ad[34] << 16) + (ad[35] << 8) + ad[36] };
  if (flags & 64) {   // attested credential data
    const idLen = (ad[53] << 8) + ad[54];
    out.credId = ad.slice(55, 55 + idLen);
    const { value } = cbor(ad.slice(55 + idLen));
    out.cose = value;
  }
  return out;
}

async function importCose(cose) {
  // ES256 (-7) only: what phone passkeys and security keys use
  if (cose.get(1) !== 2 || cose.get(3) !== -7 || cose.get(-1) !== 1) throw new Error("only ES256 passkeys are accepted");
  return { kty: "EC", crv: "P-256", x: b64u(cose.get(-2)), y: b64u(cose.get(-3)), ext: true };
}

function derToRaw(der) {   // ECDSA signature: DER (WebAuthn) -> r||s (WebCrypto)
  let p = 2;
  const part = () => { p++; const len = der[p++]; let v = der.slice(p, p + len); p += len;
    while (v.length > 32 && v[0] === 0) v = v.slice(1);
    const o = new Uint8Array(32); o.set(v, 32 - v.length); return o; };
  const r = part(), s = part(), out = new Uint8Array(64); out.set(r); out.set(s, 32); return out;
}

// ---- logging, rate limits, alerts ---------------------------------------------------------------------------------
async function who(req, env) {
  const ip = req.headers.get("cf-connecting-ip") || "unknown";
  return { ipHash: hex(await sha256((env.IP_SALT || "") + ip)).slice(0, 16),
           ua: (req.headers.get("user-agent") || "").slice(0, 120), country: (req.cf && req.cf.country) || "" };
}

async function log(env, w, event, ok, reason = "") {
  const at = new Date().toISOString();
  await env.VAULT.put(`log:${at}:${b64u(rand(6))}`, JSON.stringify({ at, event, ok, reason, ip: w.ipHash, ua: w.ua, country: w.country }),
    { expirationTtl: LOG_KEEP_S });
}

async function alert(env, text, priority = "4") {
  if (!env.ALERT_TOPIC) return;
  try {
    await fetch(`https://ntfy.sh/${env.ALERT_TOPIC}`, { method: "POST", body: text,
      headers: { Title: "Identity registry", Priority: priority, Tags: "lock" } });
  } catch (e) { /* alerts must not break access control */ }
}

async function locked(env, w) {
  return (await env.VAULT.get(`lock:${w.ipHash}`)) || (await env.VAULT.get("lock:all"));
}

async function fail(env, w, event, reason) {
  await log(env, w, event, false, reason);
  const win = Math.floor(Date.now() / 1000 / WINDOW_S), hr = Math.floor(Date.now() / 3600000);
  const kIp = `fails:${w.ipHash}:${win}`, kAll = `fails:all:${hr}`;
  const nIp = (+(await env.VAULT.get(kIp)) || 0) + 1, nAll = (+(await env.VAULT.get(kAll)) || 0) + 1;
  await env.VAULT.put(kIp, String(nIp), { expirationTtl: WINDOW_S * 2 });
  await env.VAULT.put(kAll, String(nAll), { expirationTtl: 7200 });
  if (nIp >= MAX_FAILS_IP) {
    await env.VAULT.put(`lock:${w.ipHash}`, "1", { expirationTtl: LOCK_S });
    await alert(env, `Locked an address after ${nIp} failed attempts (${event}: ${reason}). Country ${w.country || "?"}.`, "5");
  }
  if (nAll >= MAX_FAILS_ALL) {
    await env.VAULT.put("lock:all", "1", { expirationTtl: LOCK_S });
    await alert(env, `Locked ALL access for an hour: ${nAll} failed attempts in the last hour. Possible attack.`, "5");
  }
}

// ---- Turnstile ------------------------------------------------------------------------------------------------------
async function turnstile(env, token, w) {
  // "ok" | "invalid" | "unavailable" (provider down: the recovery path may be used instead)
  if (!token) return "invalid";
  try {
    const r = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST",
      body: new URLSearchParams({ secret: env.TURNSTILE_SECRET, response: token, remoteip: "" }) });
    if (!r.ok) return "unavailable";
    const d = await r.json();
    return d.success ? "ok" : "invalid";
  } catch (e) { return "unavailable"; }
}

// ---- sessions -----------------------------------------------------------------------------------------------------
async function session(req, env, w) {
  const m = (req.headers.get("cookie") || "").match(/(?:^|;\s*)__Host-vs=([A-Za-z0-9_-]{40,})/);
  if (!m) return null;
  const s = JSON.parse((await env.VAULT.get(`sess:${hex(await sha256(m[1]))}`)) || "null");
  if (!s || s.ip !== w.ipHash || s.ua !== w.ua) return null;   // bound to this browser and address
  return s;
}

async function newSession(env, w, credId) {
  const token = b64u(rand(32));
  await env.VAULT.put(`sess:${hex(await sha256(token))}`, JSON.stringify({ ip: w.ipHash, ua: w.ua, cred: credId, at: Date.now() }),
    { expirationTtl: SESSION_S });
  return `__Host-vs=${token}; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=${SESSION_S}`;
}

// ---- WebAuthn ------------------------------------------------------------------------------------------------------
async function credentials(env) { return JSON.parse((await env.VAULT.get("creds")) || "[]"); }

function checkClientData(cd, type, challenge, origin) {
  if (cd.type !== type) throw new Error("wrong ceremony");
  if (!same(cd.challenge, challenge)) throw new Error("wrong challenge");
  if (cd.origin !== origin) throw new Error("wrong origin");
}

async function takeChallenge(env, id, purpose, w) {
  const c = JSON.parse((await env.VAULT.get(`chal:${id}`)) || "null");
  if (c) await env.VAULT.delete(`chal:${id}`);   // one use only
  if (!c || c.purpose !== purpose || c.ip !== w.ipHash) throw new Error("challenge missing, expired or used");
  return c;
}

async function issueChallenge(env, purpose, w, extra = {}) {
  const id = b64u(rand(16)), challenge = b64u(rand(32));
  await env.VAULT.put(`chal:${id}`, JSON.stringify({ purpose, challenge, ip: w.ipHash, ...extra }), { expirationTtl: CHALLENGE_S });
  return { id, challenge };
}

async function verifyAssertion(env, body, chal, origin, rpId) {
  const creds = await credentials(env);
  const cred = creds.find(c => c.id === body.credId);
  if (!cred) throw new Error("unknown passkey");
  const clientJSON = unb64u(body.clientDataJSON), authData = unb64u(body.authenticatorData);
  checkClientData(JSON.parse(new TextDecoder().decode(clientJSON)), "webauthn.get", chal.challenge, origin);
  const ad = parseAuthData(authData);
  if (!same(ad.rpIdHash, await sha256(rpId))) throw new Error("wrong site");
  if (!ad.up || !ad.uv) throw new Error("the passkey did not verify the person (fingerprint / screen lock)");
  const key = await crypto.subtle.importKey("jwk", cred.jwk, { name: "ECDSA", namedCurve: "P-256" }, false, ["verify"]);
  const signed = new Uint8Array(authData.length + 32);
  signed.set(authData); signed.set(await sha256(clientJSON), authData.length);
  const ok = await crypto.subtle.verify({ name: "ECDSA", hash: "SHA-256" }, key, derToRaw(unb64u(body.signature)), signed);
  if (!ok) throw new Error("bad signature");
  if (ad.signCount && ad.signCount <= (cred.signCount || 0)) throw new Error("passkey counter went backwards (possible clone)");
  cred.signCount = ad.signCount; cred.lastUsed = new Date().toISOString();
  await env.VAULT.put("creds", JSON.stringify(creds));
  return cred;
}

async function verifyRegistration(body, chal, origin, rpId) {
  const clientJSON = unb64u(body.clientDataJSON);
  checkClientData(JSON.parse(new TextDecoder().decode(clientJSON)), "webauthn.create", chal.challenge, origin);
  const att = cbor(unb64u(body.attestationObject)).value;
  const ad = parseAuthData(att.get("authData"));
  if (!same(ad.rpIdHash, await sha256(rpId))) throw new Error("wrong site");
  if (!ad.up || !ad.uv) throw new Error("the passkey did not verify the person");
  if (!ad.credId) throw new Error("no passkey in the reply");
  return { id: b64u(ad.credId), jwk: await importCose(ad.cose), signCount: ad.signCount, added: new Date().toISOString(),
           name: String(body.name || "passkey").slice(0, 40), prf: !!body.prf };
}

// ---- recovery code --------------------------------------------------------------------------------------------------
async function recoveryHash(code, salt) {
  const k = await crypto.subtle.importKey("raw", enc.encode(String(code).replace(/\s|-/g, "").toUpperCase()), "PBKDF2", false, ["deriveBits"]);
  return b64u(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: unb64u(salt), iterations: 100000 }, k, 256));
}

async function recoveryOk(env, code) {
  const r = JSON.parse((await env.VAULT.get("recovery")) || "null");
  return !!(r && code && same(await recoveryHash(code, r.salt), r.hash));
}

// ---- API ------------------------------------------------------------------------------------------------------------
async function api(req, env, url) {
  const w = await who(req, env), path = url.pathname, origin = url.origin, rpId = url.hostname;
  if (req.method !== "GET" && req.headers.get("origin") !== origin) return deny(403);   // no cross-site requests
  if (await locked(env, w)) { await log(env, w, path, false, "locked"); return deny(429); }
  const body = req.method === "POST" || req.method === "PUT" ? await req.json().catch(() => ({})) : {};

  // Step 1: CAPTCHA (or, if the CAPTCHA provider is down, the paper recovery code), then a one-time passkey challenge.
  if (path === "/api/challenge" && req.method === "POST") {
    let t = await turnstile(env, body.turnstile, w);
    if (t !== "ok" && body.recoveryCode) {
      const day = `recov:${new Date().toISOString().slice(0, 10)}`, n = (+(await env.VAULT.get(day)) || 0) + 1;
      await env.VAULT.put(day, String(n), { expirationTtl: 172800 });
      if (n > MAX_RECOVERY_PER_DAY) { await fail(env, w, "recovery", "daily limit"); return deny(429); }
      await alert(env, `Recovery code used instead of the CAPTCHA (attempt ${n} today). If this was not you, rotate SETUP_CODE and review the log.`, "5");
      if (await recoveryOk(env, body.recoveryCode)) t = "ok";
      else { await fail(env, w, "recovery", "wrong recovery code"); return deny(); }
    }
    if (t !== "ok") {
      await fail(env, w, "captcha", t);
      return json({ ok: false, error: t === "unavailable" ? "The CAPTCHA service is unavailable. Use your recovery code."
        : "The human check failed.", captcha: t }, 401);
    }
    const creds = await credentials(env);
    if (!creds.length) return json({ ok: false, error: "No passkey yet. Use first-time setup." }, 409);
    const c = await issueChallenge(env, "login", w, { prfSalt: (await env.VAULT.get("prfSalt")) || "" });
    return json({ ok: true, id: c.id, challenge: c.challenge, rpId, allow: creds.map(x => x.id),
                  prfSalt: c.prfSalt || (await env.VAULT.get("prfSalt")) });
  }

  // Step 2: the passkey answers the challenge; success opens a 10-minute session.
  if (path === "/api/login" && req.method === "POST") {
    try {
      const chal = await takeChallenge(env, body.id, "login", w);
      const cred = await verifyAssertion(env, body, chal, origin, rpId);
      await log(env, w, "login", true, cred.name);
      await alert(env, `Owner login to the identity registry (${cred.name}). If this was not you, rotate SETUP_CODE now.`, "3");
      return json({ ok: true }, 200, { "set-cookie": await newSession(env, w, cred.id) });
    } catch (e) { await fail(env, w, "login", String(e.message || e)); return deny(); }
  }

  // First passkey: needs the owner's setup code (a secret only the owner set in Cloudflare) AND the CAPTCHA.
  // Later passkeys: only from a logged-in session. Nothing else can add a passkey.
  if (path === "/api/register/begin" && req.method === "POST") {
    const s = await session(req, env, w), creds = await credentials(env);
    if (!s) {
      if (creds.length) { await fail(env, w, "register", "passkey exists; login required"); return deny(); }
      if (!env.SETUP_CODE || !same(String(body.setupCode || ""), env.SETUP_CODE)) { await fail(env, w, "register", "wrong setup code"); return deny(); }
      if ((await turnstile(env, body.turnstile, w)) !== "ok") { await fail(env, w, "register", "captcha"); return deny(); }
    }
    let prfSalt = await env.VAULT.get("prfSalt");
    if (!prfSalt) { prfSalt = b64u(rand(32)); await env.VAULT.put("prfSalt", prfSalt); }
    const c = await issueChallenge(env, "register", w);
    return json({ ok: true, id: c.id, challenge: c.challenge, rpId, userId: b64u(enc.encode("owner")), exclude: creds.map(x => x.id), prfSalt });
  }
  if (path === "/api/register/finish" && req.method === "POST") {
    try {
      const chal = await takeChallenge(env, body.id, "register", w);
      const cred = await verifyRegistration(body, chal, origin, rpId);
      const creds = await credentials(env);
      if (creds.length && !(await session(req, env, w))) throw new Error("login required");
      creds.push(cred);
      await env.VAULT.put("creds", JSON.stringify(creds));
      if (body.recoverySalt && body.recoveryHash && !(await env.VAULT.get("recovery")))
        await env.VAULT.put("recovery", JSON.stringify({ salt: body.recoverySalt, hash: body.recoveryHash }));
      await log(env, w, "register", true, cred.name);
      await alert(env, `A passkey was ADDED to the identity registry: "${cred.name}". If this was not you, act now.`, "5");
      return json({ ok: true }, 200, { "set-cookie": await newSession(env, w, cred.id) });
    } catch (e) { await fail(env, w, "register", String(e.message || e)); return deny(); }
  }

  // Everything below needs a session from a passkey login.
  const s = await session(req, env, w);
  if (!s) { await fail(env, w, path, "no session"); return deny(); }
  if (path === "/api/vault" && req.method === "GET") {
    await log(env, w, "read", true, "");
    return json({ ok: true, vault: JSON.parse((await env.VAULT.get("vault")) || "null") });
  }
  if (path === "/api/vault" && req.method === "PUT") {
    const v = body.vault;   // ciphertext only: the page encrypts before sending
    if (!v || typeof v.ct !== "string" || typeof v.iv !== "string" || typeof v.wraps !== "object") return json({ ok: false, error: "bad vault" }, 400);
    const old = await env.VAULT.get("vault");
    if (old) await env.VAULT.put(`vault-prev:${new Date().toISOString()}`, old, { expirationTtl: 90 * 86400 });   // undo for 90 days
    await env.VAULT.put("vault", JSON.stringify(v));
    await log(env, w, "write", true, `${v.ct.length} bytes`);
    return json({ ok: true });
  }
  if (path === "/api/log" && req.method === "GET") {
    const list = await env.VAULT.list({ prefix: "log:", limit: 1000 });
    const rows = await Promise.all(list.keys.slice(-200).map(k => env.VAULT.get(k.name)));
    return json({ ok: true, log: rows.filter(Boolean).map(r => JSON.parse(r)).reverse(),
                  passkeys: (await credentials(env)).map(c => ({ name: c.name, added: c.added, lastUsed: c.lastUsed, prf: c.prf })) });
  }
  if (path === "/api/logout" && req.method === "POST") {
    const m = (req.headers.get("cookie") || "").match(/__Host-vs=([A-Za-z0-9_-]+)/);
    if (m) await env.VAULT.delete(`sess:${hex(await sha256(m[1]))}`);
    return json({ ok: true }, 200, { "set-cookie": "__Host-vs=; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=0" });
  }
  return deny(404);
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.protocol !== "https:" && url.hostname !== "localhost") return new Response("https only", { status: 400 });
    if (url.pathname.startsWith("/api/")) {
      try { return await api(req, env, url); }
      catch (e) { return json({ ok: false, error: "Server error." }, 500); }   // no details leak
    }
    if (url.pathname === "/" || url.pathname === "/index.html")
      return new Response(PAGE.replace("__SITEKEY__", env.TURNSTILE_SITEKEY || ""), { headers: {
        "content-type": "text/html; charset=utf-8", "cache-control": "no-store", ...SECURITY_HEADERS } });
    return new Response("Not found", { status: 404, headers: SECURITY_HEADERS });
  },
};

// Exported for the tests only (tests/identity_vault.test.mjs).
export const _test = { cbor, parseAuthData, derToRaw, importCose, recoveryHash, b64u, unb64u, sha256 };

// ---- the owner's page ----------------------------------------------------------------------------------------------
// Everything sensitive happens here, in the owner's browser: the registry is decrypted and encrypted locally.
const PAGE = String.raw`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>Private registry</title>
<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>
<style>
 body{margin:0;background:#0b0b0c;color:#eee;font:16px/1.5 system-ui,sans-serif}
 main{max-width:640px;margin:auto;padding:20px}
 h1{font-size:22px;color:#ffb300;font-weight:500} .note{color:#aaa;font-size:14px}
 button{background:#ffb300;color:#111;border:0;border-radius:14px;padding:12px 16px;font-size:16px;margin:6px 0;width:100%}
 button.alt{background:#262626;color:#eee} input,textarea{width:100%;box-sizing:border-box;background:#161616;color:#eee;
 border:1px solid #3a3220;border-radius:12px;padding:10px;margin:4px 0;font-size:15px}
 table{width:100%;border-collapse:collapse;font-size:14px} td,th{border-bottom:1px solid #333;padding:6px;text-align:left}
 .hide{display:none} .err{color:#ff8a80} .ok{color:#a5d6a7} pre{white-space:pre-wrap;font-size:12px;color:#ccc}
</style></head><body><main>
<h1>Private creator registry</h1>
<p class="note">Owner only. Prove you are a person, then unlock with your passkey (fingerprint or screen lock).
Nothing here is ever sent to the hive; the list is encrypted on this phone before it is stored.</p>
<div id="gate">
  <div class="cf-turnstile" data-sitekey="__SITEKEY__" data-callback="human"></div>
  <button id="unlock" disabled>🔐 Unlock with my passkey</button>
  <details><summary class="note">CAPTCHA not working?</summary>
    <p class="note">Use your paper recovery code instead of the CAPTCHA. Your passkey is still needed. You get 3 tries a day and you
    will get an alert each time.</p><input id="rcode" placeholder="Recovery code" autocomplete="off">
    <button class="alt" id="unlock-r">Unlock with recovery code + passkey</button></details>
  <details><summary class="note">First-time setup</summary>
    <p class="note">Enter the setup code you chose in Cloudflare, complete the CAPTCHA above, then create your passkey. You will be
    shown a recovery code once: write it on paper and keep it safe.</p>
    <input id="scode" placeholder="Setup code" autocomplete="off"><button class="alt" id="setup">Create my passkey</button></details>
  <p id="msg" class="note"></p>
</div>
<div id="vault" class="hide">
  <p class="ok">Unlocked for 10 minutes.</p>
  <table><thead><tr><th>Work (archive ID)</th><th>Made or asked for by</th><th>Contact / notes</th><th></th></tr></thead><tbody id="rows"></tbody></table>
  <input id="w" placeholder="Archive ID, e.g. work-0002 or build-0004"><input id="p" placeholder="Person's name">
  <input id="c" placeholder="Contact or notes (optional)"><button id="add">➕ Add</button>
  <button class="alt" id="copy">📋 Copy the whole list</button>
  <button class="alt" id="addkey">➕ Add a backup passkey (e.g. a hardware key)</button>
  <button class="alt" id="showlog">📜 Access log and passkeys</button><pre id="log"></pre>
  <button class="alt" id="lock">🔒 Lock now</button>
</div>
<script>
const $ = id => document.getElementById(id), te = new TextEncoder(), td = new TextDecoder();
const b64u = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
const unb64u = s => Uint8Array.from(atob(s.replace(/-/g,"+").replace(/_/g,"/")+"===".slice((s.length+3)%4)), c=>c.charCodeAt(0));
let human = null, key = null, vault = null, rows = [], credUsed = null, prfOut = null;
window.human = t => { human = t; $("unlock").disabled = false; };
const say = (t, bad) => { $("msg").textContent = t; $("msg").className = bad ? "err" : "note"; };
const post = (p, b, m = "POST") => fetch(p, { method: m, headers: { "content-type": "application/json" }, body: JSON.stringify(b), credentials: "same-origin" }).then(r => r.json());
async function aes(raw) { return crypto.subtle.importKey("raw", raw, "AES-GCM", false, ["encrypt", "decrypt"]); }
async function hkdf(bits, info) { const k = await crypto.subtle.importKey("raw", bits, "HKDF", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "HKDF", hash: "SHA-256", salt: new Uint8Array(32), info: te.encode(info) }, k, 256)); }
async function fromCode(code, salt) { const k = await crypto.subtle.importKey("raw", te.encode(code.replace(/\s|-/g,"").toUpperCase()), "PBKDF2", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt, iterations: 600000 }, k, 256)); }
async function wrap(dek, kek) { const iv = crypto.getRandomValues(new Uint8Array(12));
  return { iv: b64u(iv), ct: b64u(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, await aes(kek), dek)) }; }
async function unwrap(w, kek) { return new Uint8Array(await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64u(w.iv) }, await aes(kek), unb64u(w.ct))); }
function newCode() { const a = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789", r = crypto.getRandomValues(new Uint8Array(24));
  return Array.from(r, x => a[x % 32]).join("").match(/.{4}/g).join("-"); }

async function login(recoveryCode) {
  say("Checking…");
  const c = await post("/api/challenge", { turnstile: human, recoveryCode });
  if (!c.ok) { say(c.error || "Not allowed.", true); if (window.turnstile) turnstile.reset(); return; }
  const a = await navigator.credentials.get({ publicKey: { challenge: unb64u(c.challenge), rpId: c.rpId, userVerification: "required",
    allowCredentials: c.allow.map(id => ({ type: "public-key", id: unb64u(id) })), timeout: 60000,
    extensions: c.prfSalt ? { prf: { eval: { first: unb64u(c.prfSalt) } } } : {} } });
  const r = await post("/api/login", { id: c.id, credId: b64u(a.rawId), clientDataJSON: b64u(a.response.clientDataJSON),
    authenticatorData: b64u(a.response.authenticatorData), signature: b64u(a.response.signature) });
  if (!r.ok) { say(r.error || "Not allowed.", true); return; }
  credUsed = b64u(a.rawId);
  const prf = a.getClientExtensionResults().prf; prfOut = prf && prf.results && prf.results.first ? new Uint8Array(prf.results.first) : null;
  await open(recoveryCode);
}

async function open(recoveryCode) {
  const v = (await fetch("/api/vault", { credentials: "same-origin" }).then(r => r.json())).vault;
  if (!v) { key = crypto.getRandomValues(new Uint8Array(32)); vault = { wraps: {}, salt: b64u(crypto.getRandomValues(new Uint8Array(16))) }; rows = []; }
  else {
    vault = v;
    try {
      if (prfOut && v.wraps[credUsed]) key = await unwrap(v.wraps[credUsed], await hkdf(prfOut, "vault"));
      else { const code = recoveryCode || prompt("This passkey cannot unlock the list by itself. Enter your recovery code:");
             key = await unwrap(v.wraps.recovery, await fromCode(code || "", unb64u(v.salt))); }
      rows = JSON.parse(td.decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64u(v.iv) }, await aes(key), unb64u(v.ct))));
    } catch (e) { say("Could not unlock the list (wrong key).", true); return; }
  }
  $("gate").classList.add("hide"); $("vault").classList.remove("hide"); draw();
  if (prfOut && credUsed && !vault.wraps[credUsed]) await save();   // link this passkey: no recovery code needed next time
  setTimeout(() => location.reload(), 600000);   // the session ends after 10 minutes: clear everything
}
function esc(s) { return String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
function draw() { $("rows").innerHTML = rows.map((r, i) => '<tr><td>' + esc(r.w) + '</td><td>' + esc(r.p) + '</td><td>' + esc(r.c || "") +
  '</td><td><button class="alt" data-i="' + i + '">✕</button></td></tr>').join("");
  document.querySelectorAll("[data-i]").forEach(b => b.onclick = async () => { rows.splice(+b.dataset.i, 1); await save(); draw(); }); }
async function save() {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, await aes(key), te.encode(JSON.stringify(rows)));
  if (prfOut && credUsed && !vault.wraps[credUsed]) vault.wraps[credUsed] = await wrap(key, await hkdf(prfOut, "vault"));
  const r = await post("/api/vault", { vault: { ...vault, iv: b64u(iv), ct: b64u(ct) } }, "PUT");
  if (!r.ok) say("Not saved: " + (r.error || "session ended"), true);
}
async function register(setupCode) {
  const b = await post("/api/register/begin", { setupCode, turnstile: human });
  if (!b.ok) { say(b.error || "Not allowed.", true); return; }
  const c = await navigator.credentials.create({ publicKey: { challenge: unb64u(b.challenge), rp: { id: b.rpId, name: "Private registry" },
    user: { id: unb64u(b.userId), name: "owner", displayName: "Owner" }, pubKeyCredParams: [{ type: "public-key", alg: -7 }],
    authenticatorSelection: { residentKey: "preferred", userVerification: "required" }, excludeCredentials: b.exclude.map(id => ({ type: "public-key", id: unb64u(id) })),
    extensions: { prf: { eval: { first: unb64u(b.prfSalt) } } }, timeout: 60000 } });
  const ext = c.getClientExtensionResults().prf || {};
  let extra = {};
  if (!key) {   // first setup: make the recovery code (shown once) and the list's key
    const code = newCode(), salt = crypto.getRandomValues(new Uint8Array(16)), hsalt = crypto.getRandomValues(new Uint8Array(16));
    key = crypto.getRandomValues(new Uint8Array(32));
    vault = { wraps: { recovery: await wrap(key, await fromCode(code, salt)) }, salt: b64u(salt) }; rows = [];
    const hk = await crypto.subtle.importKey("raw", te.encode(code.replace(/-/g, "")), "PBKDF2", false, ["deriveBits"]);
    extra = { recoverySalt: b64u(hsalt), recoveryHash: b64u(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: hsalt, iterations: 100000 }, hk, 256)) };
    alert("Your recovery code (write it on paper now; it is shown only once):\n\n" + code);
  }
  const r = await post("/api/register/finish", { id: b.id, clientDataJSON: b64u(c.response.clientDataJSON),
    attestationObject: b64u(c.response.attestationObject), name: prompt("Name this passkey (e.g. Pixel, YubiKey):") || "passkey",
    prf: !!ext.enabled, ...extra });
  if (!r.ok) { say(r.error || "Not allowed.", true); return; }
  say("Passkey saved. " + (ext.enabled ? "It can unlock the list by itself." : "This device cannot unlock the list by itself; it will ask for the recovery code."));
  if (ext.enabled) say($("msg").textContent + " Log in once more to link it to the list.");
  credUsed = null; prfOut = null;
  if ($("vault").classList.contains("hide")) await save().catch(() => {});
}
$("unlock").onclick = () => login().catch(e => say("Stopped: " + e.message, true));
$("unlock-r").onclick = () => login($("rcode").value).catch(e => say("Stopped: " + e.message, true));
$("setup").onclick = () => register($("scode").value).catch(e => say("Stopped: " + e.message, true));
$("add").onclick = async () => { if (!$("w").value || !$("p").value) return; rows.push({ w: $("w").value.trim(), p: $("p").value.trim(), c: $("c").value.trim() });
  $("w").value = $("p").value = $("c").value = ""; await save(); draw(); };
$("copy").onclick = () => navigator.clipboard.writeText(rows.map(r => r.w + "\t" + r.p + "\t" + (r.c || "")).join("\n"));
$("addkey").onclick = () => register("").catch(e => say("Stopped: " + e.message, true));
$("showlog").onclick = async () => { const r = await fetch("/api/log", { credentials: "same-origin" }).then(r => r.json());
  $("log").textContent = r.ok ? "PASSKEYS\n" + r.passkeys.map(p => "- " + p.name + " (added " + p.added + ", last used " + (p.lastUsed || "never") + ")").join("\n")
    + "\n\nLAST 200 ATTEMPTS\n" + r.log.map(l => l.at + "  " + (l.ok ? "OK  " : "FAIL") + "  " + l.event + "  " + l.reason + "  " + l.country).join("\n") : "Session ended."; };
$("lock").onclick = async () => { await post("/api/logout", {}); location.reload(); };
</script></main></body></html>`;
