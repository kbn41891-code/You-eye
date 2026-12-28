// The live connections: one to the hub (friends, presence) and one to the room you're in. Both mend themselves after a dropped signal.
// an older WebView has no replaceChildren
if (!Element.prototype.replaceChildren) Element.prototype.replaceChildren = function (...k) { while (this.firstChild) this.firstChild.remove(); this.append(...k); };
(() => {
  const clean = u => (u || '').trim().replace(/\/+$/, '');
  class Line {
    constructor(path, on) { this.path = path; this.on = on; this.tries = 0; this.n = 0; this.asks = new Map(); this.open(); }
    open() {
      if (this.over) return; clearTimeout(this.again); let ws; this.began = Date.now();
      try { ws = this.ws = new WebSocket(Net.server.replace(/^http/, 'ws') + this.path, ['f2f', Net.secret]); } catch { return this.retry(); }
      const slow = setTimeout(() => ws.close(), 15000);
      ws.binaryType = 'arraybuffer'; ws.onopen = () => { clearTimeout(slow); if (ws !== this.ws || ws.dead) return ws.close(); this.up = true; this.heard = Date.now(); this.fails = 0; clearInterval(this.beat); this.beat = setInterval(() => { if (Date.now() - this.heard > 75000) { ws.close(); return this.lost(ws); } ws.send('ping'); }, 30000); };
      ws.onmessage = e => { if (ws !== this.ws || ws.dead) return; this.heard = Date.now(); if (e.data === 'pong') return; if (typeof e.data !== 'string') { if (this.raw) { const u = new Uint8Array(e.data), n = u[0]; this.raw(new TextDecoder().decode(u.subarray(1, 1 + n)), u.slice(1 + n)); } return; } const m = JSON.parse(e.data); this.tries = 0; const a = m.n && this.asks.get(m.n); if (a && (m.t === 'ok' || m.t === 'no')) { this.asks.delete(m.n); a(m); if (this.path === '/v1/hub') return; } if (m.t === 'moved') { this.over = true; } this.on(m); };
      ws.onclose = () => { clearTimeout(slow); this.lost(ws); };
    }
    lost(ws) { if (ws !== this.ws || ws.dead) return; ws.dead = true; clearInterval(this.beat); const was = this.up; this.up = false; for (const a of this.asks.values()) a({ t: 'no', error: 'The connection dropped. Try again.' }); this.asks.clear(); if (this.over) return; if (!was) this.fails = (this.fails || 0) + 1; this.on({ t: 'down', never: !was, fails: this.fails || 0 }); this.retry(); }
    retry() { if (this.over) return; clearTimeout(this.again); this.again = setTimeout(() => navigator.onLine === false ? this.retry() : this.open(), Math.min(30000, 700 * 2 ** this.tries++) * (.7 + Math.random() * .6)); }
    now() { if (!this.up && !this.over) { this.tries = 0; const w = this.ws; if (w && w.readyState < 2) { if (Date.now() - this.began < 2500) return; w.dead = true; try { w.close(); } catch { } } this.open(); } }
    send(m) { if (this.up && this.ws.readyState === 1) { this.ws.send(JSON.stringify(m)); return true; } return false; }
    bytes(u) { if (this.up && this.ws.readyState === 1 && this.ws.bufferedAmount < 30000) this.ws.send(u); }
    ask(m) { return new Promise(r => { const n = ++this.n; if (!this.send({ ...m, n })) return r({ t: 'no', error: 'You’re not connected right now.' }); this.asks.set(n, r); setTimeout(() => { if (this.asks.delete(n)) r({ t: 'no', error: 'No answer yet. Try again.' }); }, 12000); }); }
    close() { this.over = true; clearTimeout(this.again); clearInterval(this.beat); try { this.ws.close(); } catch { } }
  }
  const post = async (path, body) => { try { const r = await fetch(Net.server + path, { method: 'POST', body: JSON.stringify(body) }); return await r.json(); } catch { return { error: 'I couldn’t reach the server. Check the address and your connection.' }; } };
  const Net = window.Net = {
    Line, server: clean(localStorage.getItem('server') || window.SERVER || ''), secret: '',
    use(u) { this.server = clean(u); try { localStorage.setItem('server', this.server); } catch { } },
    signup: (name, avatar) => post('/v1/signup', { name, avatar }), recover: (name, recovery) => post('/v1/recover', { name, recovery }), lines: new Set(),
  };
  addEventListener('online', () => Net.lines.forEach(l => l.now())); document.addEventListener('visibilitychange', () => { if (!document.hidden) Net.lines.forEach(l => l.now()); });
})();
