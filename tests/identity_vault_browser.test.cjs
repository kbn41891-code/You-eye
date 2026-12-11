// Browser test of the owner's page: a virtual passkey (Chrome's WebAuthn test authenticator, with PRF) against the
// real worker code on localhost. The CAPTCHA is a TEST STAND-IN that the test page answers itself; the real Turnstile
// is never loaded or solved by automation. Run: node tests/identity_vault_browser.test.cjs
const http = require("http"), assert = require("assert");
const { chromium } = require("playwright");

(async () => {
  const { default: worker } = await import("../apps/identity-vault/worker.js");
  const kv = new Map();
  const env = { TURNSTILE_SECRET: "t", SETUP_CODE: "setup-123", ALERT_TOPIC: "", IP_SALT: "s", TURNSTILE_SITEKEY: "test",
    VAULT: { get: async k => kv.has(k) ? kv.get(k) : null, put: async (k, v) => kv.set(k, String(v)), delete: async k => kv.delete(k),
             list: async ({ prefix }) => ({ keys: [...kv.keys()].filter(k => k.startsWith(prefix)).sort().map(name => ({ name })) }) } };
  const realFetch = globalThis.fetch;
  globalThis.fetch = async (url, opts) => String(url).includes("turnstile")
    ? new Response(JSON.stringify({ success: new URLSearchParams(opts.body).get("response") === "stand-in" })) : realFetch(url, opts);
  const srv = http.createServer(async (req, res) => {
    const body = await new Promise(r => { let b = ""; req.on("data", c => b += c); req.on("end", () => r(b)); });
    const headers = { ...req.headers, "cf-connecting-ip": "127.0.0.1" };
    const r = await worker.fetch(new Request("http://localhost:8799" + req.url, { method: req.method, headers,
      body: ["GET", "HEAD"].includes(req.method) ? undefined : body }), env);
    const h = Object.fromEntries(r.headers); delete h["content-security-policy"];   // the test page injects its stand-in script
    res.writeHead(r.status, h); res.end(Buffer.from(await r.arrayBuffer()));
  }).listen(8799);

  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errors = []; page.on("pageerror", e => errors.push(e.message));
  await page.route("https://challenges.cloudflare.com/**", r => r.fulfill({ contentType: "text/javascript",
    body: "setTimeout(() => window.human('stand-in'), 50); window.turnstile = { reset() { setTimeout(() => window.human('stand-in'), 50); } };" }));
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("WebAuthn.enable");
  await cdp.send("WebAuthn.addVirtualAuthenticator", { options: { protocol: "ctap2", transport: "internal", hasResidentKey: true,
    hasUserVerification: true, isUserVerified: true, hasPrf: true, automaticPresenceSimulation: true } });
  const dialogs = [];
  page.on("dialog", async d => { dialogs.push(d.message()); await (d.type() === "prompt" ? d.accept(d.message().includes("Name") ? "Pixel" : "") : d.accept()); });

  await page.goto("http://localhost:8799/");
  await page.click("text=First-time setup");
  await page.fill("#scode", "setup-123");
  await page.waitForTimeout(200);
  await page.click("#setup");
  await page.waitForFunction(() => /Passkey saved/.test(document.getElementById("msg").textContent), null, { timeout: 15000 });
  const code = (dialogs.find(d => d.includes("recovery code")) || "").split("\n\n")[1];
  assert.ok(/^[A-Z2-9]{4}(-[A-Z2-9]{4}){5}$/.test(code), "a recovery code is shown once");

  // log in with the passkey; first time the list is linked to the passkey's own key (PRF) using the recovery code
  await page.goto("http://localhost:8799/");
  page.removeAllListeners("dialog");
  page.on("dialog", d => d.accept(code));
  await page.waitForTimeout(300);
  await page.click("#unlock");
  await page.waitForSelector("#vault:not(.hide)", { timeout: 15000 });
  await page.fill("#w", "work-0002"); await page.fill("#p", "Alex Example"); await page.fill("#c", "alex@example.com");
  await page.click("#add");
  await page.waitForTimeout(500);
  const stored = kv.get("vault");
  assert.ok(stored && !stored.includes("Alex") && !stored.includes("alex@"), "only ciphertext is stored");
  assert.ok(Object.keys(JSON.parse(stored).wraps).length >= 2, "list key wrapped for the passkey and the recovery code");

  // a fresh visit unlocks with the passkey alone (no recovery code needed now)
  await page.goto("http://localhost:8799/");
  page.removeAllListeners("dialog");
  page.on("dialog", d => { throw new Error("unexpected prompt: " + d.message()); });
  await page.waitForTimeout(300);
  await page.click("#unlock");
  await page.waitForSelector("#vault:not(.hide)", { timeout: 15000 });
  assert.ok((await page.textContent("#rows")).includes("Alex Example"));
  await page.click("#showlog");
  await page.waitForTimeout(300);
  assert.ok((await page.textContent("#log")).includes("login"));
  await page.click("#lock");
  await page.waitForTimeout(300);
  const after = await page.evaluate(() => fetch("/api/vault").then(r => r.status));
  assert.equal(after, 401);
  assert.deepEqual(errors, []);
  console.log("all passed");
  await browser.close(); srv.close();
})().catch(e => { console.error("FAIL", e.message); process.exit(1); });
