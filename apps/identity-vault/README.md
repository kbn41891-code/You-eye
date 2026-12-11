# Private creator registry (owner only)

The hive's archive (team-memory, the ledger, reports, backups) is **anonymous**. Every piece of work has an archive
ID such as `work-0002` or `build-0004`, and no human names. This registry is the one place that links an archive ID
to the real people who made it or asked for it, and only you can open it.

## How it is protected

| Requirement | How |
|---|---|
| Never exposed through AI interfaces, APIs, exports or backups | The list is encrypted **on your phone** before it is stored. The server, Cloudflare, the hive and every backup hold only scrambled data. The hive has no keys to this service and none of its code calls it (a test checks this). |
| Human check | Cloudflare Turnstile CAPTCHA, checked by the server before a login can even start. |
| More than a CAPTCHA | Your **passkey** (fingerprint or screen lock, or a hardware key), checked by the server with a fresh one-time challenge. The decryption key comes from the passkey itself. |
| No AI solving, bypassing or delegating | The passkey needs your finger or screen lock on your device. Nothing in the hive automates this page; the hive can't change this code (protected), and work tasks can't read it. |
| Nothing shown without verification | Every request without a passkey session gets "Not allowed" and nothing else. |
| Separate permissions | The anonymous archive is open to the hive; this registry is a separate service with separate credentials that only you hold. |
| Every attempt logged | Successful and failed attempts, with time, country and a scrambled address. You see the log after unlocking. |
| Rate limits and alerts | 5 failures from one address in 15 minutes locks it for an hour; 20 failures in an hour locks everything for an hour. You get a phone alert for every lock, every login, every new passkey and every recovery-code use. |
| The hive can't grant itself access | The first passkey needs your **setup code**, a secret only you type into Cloudflare. After that, new passkeys can only be added while you are logged in. |
| Recovery if the CAPTCHA service is down | Your **paper recovery code** replaces the CAPTCHA (your passkey is still needed), limited to 3 tries a day, with an alert each time. If you lose your passkey: change `SETUP_CODE` in Cloudflare, delete the `creds` entry in KV, set up a new passkey, and unlock the list with the recovery code. |

## Setting it up (about 15 minutes, free, no card)

Do this yourself, in Chrome (not inside the hive app). Don't give these settings to the hive or to Claude.

1. Make a free account at **dash.cloudflare.com** (email only).
2. **Workers & Pages → Create → Worker.** Name it anything (for example `my-registry`). Deploy the starter, then
   **Edit code**: replace everything with the contents of `worker.js` from this folder, and **Deploy**.
   Check the code is the reviewed version: its SHA-256 fingerprint must match the one in this README's last line.
3. **Storage & Databases → KV → Create** a namespace (any name). In your Worker: **Settings → Bindings → Add → KV
   namespace**, variable name `VAULT`.
4. **Turnstile → Add widget.** Hostname: your Worker's address (for example `my-registry.yourname.workers.dev`), mode
   "Managed". Copy the **site key** and **secret key**.
5. In your Worker: **Settings → Variables and secrets**:
   - `TURNSTILE_SITEKEY` (text): the site key.
   - `TURNSTILE_SECRET` (secret): the secret key.
   - `SETUP_CODE` (secret): a long phrase only you know (at least 20 characters).
   - `IP_SALT` (secret): any long random text.
   - `ALERT_TOPIC` (secret): a long random name, for example `reg-alerts-7f3k9q2m8x`. In the **ntfy** app on your
     phone, subscribe to that same name to get the alerts.
6. Open your Worker's address in Chrome. Pass the CAPTCHA, open **First-time setup**, type your setup code, and
   create your passkey with your fingerprint.
7. A **recovery code** appears once. **Write it on paper** and keep it somewhere safe. It is the only way back in if
   the CAPTCHA service is down or you lose your passkey.
8. Unlock once more with your passkey. After that, your passkey alone unlocks the list. Optional: add a hardware
   security key as a backup passkey (**Add a backup passkey**).

## Using it

Open the address in Chrome, pass the CAPTCHA, tap **Unlock with my passkey**, and touch the fingerprint sensor.
Add rows (archive ID, person, contact or notes). **Copy the whole list** gives tab-separated text for a spreadsheet.
The page locks itself after 10 minutes.

## Limits, honestly

- A phone that is itself hacked can see whatever you unlock on it; no website can prevent that.
- Rate limits use Cloudflare KV, which updates within seconds, not instantly, so a burst of tries can slightly
  exceed the limit before the lock lands.
- Claude wrote this code and tested it with a simulated passkey and a real browser (`tests/identity_vault*.`).
  The CAPTCHA in those tests is a stand-in; the real one was never solved by automation. An independent human
  review before you rely on it is worth having.

SHA-256 of worker.js: `1616622caadf1c7d8fbe95072a4ec7511a52810ee5c689b5a743352f586a8b49`
