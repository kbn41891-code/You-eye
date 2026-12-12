// Security tests for apps/identity-vault/worker.js, with a simulated passkey (real ECDSA P-256 signatures) and an
// in-memory KV store. Run: node tests/identity_vault.test.mjs   (tests/test_identity_vault.py runs it under pytest)
import assert from "node:assert/strict";
import worker, { _test } from "../apps/identity-vault/worker.js";

const { b64u, unb64u, sha256 } = _test;
const ORIGIN = "https://vault.example.workers.dev", RP = "vault.example.workers.dev";
const te = new TextEncoder();

// ---- fakes --------------------------------------------------------------------------------------------------------
class KV {
  constructor() { this.m = new Map(); }
  async get(k) { return this.m.has(k) ? this.m.get(k) : null; }
  async put(k, v) { this.m.set(k, String(v)); }
  async delete(k) { this.m.delete(k); }
  async list({ prefix }) { return { keys: [...this.m.keys()].filter(k => k.startsWith(prefix)).sort().map(name => ({ name })) }; }
}
let captcha = "ok";          // what the CAPTCHA provider says: ok | invalid | down
const alerts = [];
globalThis.fetch = async (url, opts) => {
  url = String(url);
  if (url.includes("turnstile")) {
    if (captcha === "down") throw new Error("network");
    const token = new URLSearchParams(opts.body).get("response");
    return new Response(JSON.stringify({ success: captcha === "ok" && token === "human-token" }));
  }
  if (url.startsWith("https://ntfy.sh/")) { alerts.push(opts.body); return new Response("ok"); }
  throw new Error("unexpected fetch " + url);
};
const env = () => ({ VAULT: new KV(), TURNSTILE_SECRET: "t", SETUP_CODE: "owner-setup-code-123", ALERT_TOPIC: "owner-alerts", IP_SALT: "s" });

// ---- a simulated passkey ------------------------------------------------------------------------------------------
function cborEnc(v) {
  const head = (mt, n) => n < 24 ? [mt << 5 | n] : n < 256 ? [mt << 5 | 24, n] : [mt << 5 | 25, n >> 8, n & 255];
  if (typeof v === "number") return v >= 0 ? head(0, v) : head(1, -1 - v);
  if (typeof v === "string") { const b = [...te.encode(v)]; return [...head(3, b.length), ...b]; }
  if (v instanceof Uint8Array) return [...head(2, v.length), ...v];
  if (v instanceof Map) return [...head(5, v.size), ...[...v].flatMap(([k, x]) => [...cborEnc(k), ...cborEnc(x)])];
  throw new Error("cbor");
}
function der(raw) {
  const int = (b) => { let i = 0; while (i < b.length - 1 && b[i] === 0) i++; b = b.slice(i); return b[0] & 128 ? [0, ...b] : [...b]; };
  const r = int(raw.slice(0, 32)), s = int(raw.slice(32));
  return new Uint8Array([0x30, r.length + s.length + 4, 2, r.length, ...r, 2, s.length, ...s]);
}
class Passkey {
  async init() {
    this.keys = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
    this.id = crypto.getRandomValues(new Uint8Array(16)); this.count = 0; return this;
  }
  async authData(flags, attested) {
    const out = [...(await sha256(RP)), flags, 0, 0, 0, ++this.count];
    if (attested) {
      const jwk = await crypto.subtle.exportKey("jwk", this.keys.publicKey);
      const cose = new Map([[1, 2], [3, -7], [-1, 1], [-2, unb64u(jwk.x)], [-3, unb64u(jwk.y)]]);
      out.push(...new Array(16).fill(0), 0, this.id.length, ...this.id, ...cborEnc(cose));
    }
    return new Uint8Array(out);
  }
  async create(challenge, { uv = true } = {}) {
    const cd = te.encode(JSON.stringify({ type: "webauthn.create", challenge, origin: ORIGIN }));
    const ad = await this.authData(uv ? 0x45 : 0x41, true);
    const att = new Uint8Array(cborEnc(new Map([["fmt", "none"], ["attStmt", new Map()], ["authData", ad]])));
    return { clientDataJSON: b64u(cd), attestationObject: b64u(att) };
  }
  async get(challenge, { uv = true, origin = ORIGIN, key = this.keys.privateKey } = {}) {
    const cd = te.encode(JSON.stringify({ type: "webauthn.get", challenge, origin }));
    const ad = await this.authData(uv ? 0x05 : 0x01, false);
    const signed = new Uint8Array([...ad, ...(await sha256(cd))]);
    const sig = new Uint8Array(await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key, signed));
    return { credId: b64u(this.id), clientDataJSON: b64u(cd), authenticatorData: b64u(ad), signature: b64u(der(sig)) };
  }
}

// ---- requests -----------------------------------------------------------------------------------------------------
let cookie = "";
async function call(e, path, body, { method = body ? "POST" : "GET", ip = "1.2.3.4", origin = ORIGIN, keepCookie = true } = {}) {
  const headers = { "cf-connecting-ip": ip, "user-agent": "test-phone", origin, "content-type": "application/json" };
  if (cookie && keepCookie) headers.cookie = cookie;
  const r = await worker.fetch(new Request(ORIGIN + path, { method, headers, body: body ? JSON.stringify(body) : undefined }), e);
  const sc = r.headers.get("set-cookie");
  if (sc && keepCookie) cookie = sc.split(";")[0];
  return { status: r.status, body: await r.json().catch(() => null), headers: r.headers };
}
const logs = async (e) => (await Promise.all((await e.VAULT.list({ prefix: "log:" })).keys.map(k => e.VAULT.get(k.name)))).map(JSON.parse);

async function setup(e, pk) {
  const b = await call(e, "/api/register/begin", { setupCode: "owner-setup-code-123", turnstile: "human-token" });
  assert.equal(b.status, 200);
  const f = await call(e, "/api/register/finish", { id: b.body.id, ...(await pk.create(b.body.challenge)), name: "Pixel",
    recoverySalt: b64u(new Uint8Array(16)), recoveryHash: await _test.recoveryHash("ABCD-EFGH", b64u(new Uint8Array(16))) });
  assert.equal(f.status, 200, JSON.stringify(f.body));
}
async function login(e, pk, opts = {}) {
  const c = await call(e, "/api/challenge", { turnstile: opts.token ?? "human-token", recoveryCode: opts.recoveryCode }, { ip: opts.ip });
  if (c.status !== 200) return c;
  return call(e, "/api/login", { id: c.body.id, ...(await pk.get(c.body.challenge, opts)) }, { ip: opts.ip });
}

const tests = {
  async "nothing is readable without a passkey login"() {
    const e = env(); cookie = "";
    for (const p of ["/api/vault", "/api/log"]) {
      const r = await call(e, p);
      assert.equal(r.status, 401); assert.deepEqual(Object.keys(r.body).sort(), ["error", "ok"]);
    }
    assert.ok((await logs(e)).every(l => !l.ok));
  },
  async "the first passkey needs the owner's setup code and the CAPTCHA"() {
    const e = env(); cookie = "";
    assert.equal((await call(e, "/api/register/begin", { setupCode: "guess", turnstile: "human-token" })).status, 401);
    assert.equal((await call(e, "/api/register/begin", { setupCode: "owner-setup-code-123", turnstile: "bot" })).status, 401);
    const pk = await new Passkey().init(); await setup(e, pk);
    assert.ok(alerts.some(a => a.includes("ADDED")));
    // a second passkey without a logged-in session is refused, even with the setup code
    cookie = "";
    assert.equal((await call(e, "/api/register/begin", { setupCode: "owner-setup-code-123", turnstile: "human-token" })).status, 401);
  },
  async "login needs the CAPTCHA AND a verified passkey; then the ciphertext is readable"() {
    const e = env(); cookie = ""; const pk = await new Passkey().init(); await setup(e, pk); cookie = "";
    assert.equal((await login(e, pk, { token: "bot" })).status, 401);              // CAPTCHA failed
    assert.equal((await login(e, pk, { uv: false })).status, 401);                  // no fingerprint / screen lock
    const other = await new Passkey().init(); other.id = pk.id;                    // a forged key with the same id
    assert.equal((await login(e, other)).status, 401);
    const ok = await login(e, pk);
    assert.equal(ok.status, 200);
    assert.match(ok.headers.get("set-cookie"), /HttpOnly; SameSite=Strict/);
    const put = await call(e, "/api/vault", { vault: { ct: "AAAA", iv: "BBBB", wraps: {}, salt: "x" } }, { method: "PUT" });
    assert.equal(put.status, 200);
    const v = await call(e, "/api/vault");
    assert.equal(v.status, 200); assert.equal(v.body.vault.ct, "AAAA");
    assert.equal((await call(e, "/api/vault", { vault: { names: ["plain text"] } }, { method: "PUT" })).status, 400);
  },
  async "a challenge works once, only from where it was asked, only for this site"() {
    const e = env(); cookie = ""; const pk = await new Passkey().init(); await setup(e, pk); cookie = "";
    const c = await call(e, "/api/challenge", { turnstile: "human-token" });
    const a = await pk.get(c.body.challenge);
    assert.equal((await call(e, "/api/login", { id: c.body.id, ...a }, { ip: "9.9.9.9" })).status, 401);   // other address
    const c2 = await call(e, "/api/challenge", { turnstile: "human-token" });
    assert.equal((await call(e, "/api/login", { id: c2.body.id, ...(await pk.get(c2.body.challenge, { origin: "https://evil.example" })) })).status, 401);
    const c3 = await call(e, "/api/challenge", { turnstile: "human-token" });
    const a3 = await pk.get(c3.body.challenge);
    assert.equal((await call(e, "/api/login", { id: c3.body.id, ...a3 })).status, 200);
    assert.equal((await call(e, "/api/login", { id: c3.body.id, ...a3 })).status, 401);                   // replay
  },
  async "a session is bound to the browser and address"() {
    const e = env(); cookie = ""; const pk = await new Passkey().init(); await setup(e, pk); cookie = "";
    assert.equal((await login(e, pk)).status, 200);
    assert.equal((await call(e, "/api/vault", null, { ip: "5.6.7.8" })).status, 401);
  },
  async "cross-site requests are refused"() {
    const e = env(); cookie = "";
    assert.equal((await call(e, "/api/challenge", { turnstile: "human-token" }, { origin: "https://evil.example" })).status, 403);
  },
  async "repeated failures lock the address, alert the owner, and every attempt is logged"() {
    const e = env(); cookie = ""; alerts.length = 0;
    for (let i = 0; i < 5; i++) await call(e, "/api/challenge", { turnstile: "bot" });
    const r = await call(e, "/api/challenge", { turnstile: "human-token" });
    assert.equal(r.status, 429);
    assert.ok(alerts.some(a => a.includes("Locked")));
    const l = await logs(e);
    assert.ok(l.length >= 6 && l.some(x => x.reason === "locked"));
    assert.ok(l.every(x => !JSON.stringify(x).includes("1.2.3.4")));   // addresses are stored only as salted hashes
  },
  async "if the CAPTCHA provider is down, the paper recovery code replaces it (passkey still needed)"() {
    const e = env(); cookie = ""; const pk = await new Passkey().init(); await setup(e, pk); cookie = ""; alerts.length = 0;
    captcha = "down";
    try {
      const no = await call(e, "/api/challenge", { turnstile: "human-token" });
      assert.equal(no.status, 401); assert.equal(no.body.captcha, "unavailable");
      assert.equal((await login(e, pk, { recoveryCode: "WRONG-CODE" })).status, 401);
      assert.equal((await login(e, pk, { recoveryCode: "abcd efgh" })).status, 200);
      assert.ok(alerts.some(a => a.includes("Recovery code used")));
      cookie = "";
      await login(e, pk, { recoveryCode: "ABCD-EFGH" });
      assert.equal((await login(e, pk, { recoveryCode: "ABCD-EFGH" })).status, 429);   // more than 3 a day
    } finally { captcha = "ok"; }
  },
  async "the page sends no identities anywhere: only ciphertext is stored"() {
    const src = await (await import("node:fs/promises")).readFile(new URL("../apps/identity-vault/worker.js", import.meta.url), "utf8");
    assert.ok(src.includes('crypto.subtle.encrypt({ name: "AES-GCM", iv }, await aes(key), te.encode(JSON.stringify(rows)))'));
    assert.ok(!/fetch\([^)]*(hf\.space|huggingface|ntfy)[^)]*rows/.test(src));
  },
};

let failed = 0;
for (const [name, fn] of Object.entries(tests)) {
  try { await fn(); console.log("ok  ", name); }
  catch (e) { failed++; console.log("FAIL", name, "\n     ", e.message); }
}
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
