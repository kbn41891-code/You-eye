// The Friends screen: account, friends, rooms, your AI, and who may see what.
(() => {
  const A = window.AND, get = k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { } };
  const el = (tag, o = {}, ...kids) => { const e = document.createElement(tag); for (const k in o) k in e && k !== 'list' ? e[k] = o[k] : e.setAttribute(k, o[k]); e.append(...kids.filter(x => x != null && x !== false)); return e; };
  const btn = (t, f, c = '') => { const b = el('button', { type: 'button', textContent: t, className: c }); b.onclick = async () => { b.disabled = true; try { await f(b); } finally { b.disabled = false; } }; return b; };
  let me = null, hub = null, S = { friends: [], asks: [], asked: [], blocked: [], rooms: [] }, tab = 'Friends', up = false, msg = '', msgT, found = null, sheet = null, sentAv = '', wantRoom = '';
  const root = el('section', { id: 'soc', hidden: true }); root.setAttribute('aria-label', 'Friends and rooms');
  const say = (t, ms = 6000) => { msg = t || ''; const m = root.querySelector('.msg'); if (m) { m.textContent = msg; m.hidden = !msg; } const n = document.getElementById('note'); if (t && root.hidden && n && !Room.now) { n.textContent = t; n.hidden = false; setTimeout(() => { if (n.textContent === t) n.hidden = true; }, ms); } if (Room.now && t) Room.tell(t); clearTimeout(msgT); if (t) msgT = setTimeout(() => say(''), ms); };
  const ok = r => { if (r.t === 'no') { say(r.error || 'That didn’t work.'); return false; } return true; };

  // ---- the avatar others see: whoever you're looking at in the app, under the name you choose
  const mine = () => { const v = window.APPX && APPX.avatar ? APPX.avatar() : { kind: 'face', id: 'a', sex: 'f' }, a = get('avatar') || {}; return { ...v, name: a.name || (me && me.name) || 'Someone', intro: a.intro || '' }; };
  const pushAvatar = async () => { if (!hub || !up) return; const a = mine(), k = JSON.stringify(a); if (k === sentAv) return; sentAv = k; const r = await hub.ask({ t: 'avatar', avatar: a }); if (r.t === 'no') sentAv = ''; };
  // ---- the song this phone is playing
  let songT; window.SONGNOW = null;
  window.SONG = s => { window.SONGNOW = s; Room.song(s); clearTimeout(songT); songT = setTimeout(sendSong, 700); };
  const sendSong = () => { if (hub && up && S.me) hub.send({ t: 'music', music: S.me.privacy.music === 'nobody' ? null : window.SONGNOW }); };

  const connect = () => {
    if (!me || hub || !Net.server) return; Net.secret = A.unvault('account'); if (!Net.secret) return; hub = new Net.Line('/v1/hub', heard); Net.lines.add(hub);
  };
  const disconnect = () => { if (hub) { hub.close(); Net.lines.delete(hub); hub = null; } up = false; };
  const friend = f => { const i = S.friends.findIndex(x => x.id === f.id); if (i < 0) S.friends.push(f); else S.friends[i] = { ...f }; };
  const heard = m => {
    switch (m.t) {
      case 'hello': up = true; S = m; Mind.shareSong = m.me.privacy.music !== 'nobody'; sentAv = ''; pushAvatar(); sendSong(); if (Room.now) Room.now.line.now(); break;
      case 'presence': { const f = S.friends.find(x => x.id === m.id); if (f) { delete f.music; delete f.room; delete f.on; Object.assign(f, m); } break; }
      case 'ask': S.asks = [...S.asks.filter(a => a.id !== m.from.id), m.from]; say('@' + m.from.name + ' wants to be friends.'); break;
      case 'friend': friend(m.friend); S.asked = S.asked.filter(a => a.id !== m.friend.id); say('You and @' + m.friend.name + ' are now friends.'); break;
      case 'unfriend': S.friends = S.friends.filter(f => f.id !== m.id); S.asks = S.asks.filter(f => f.id !== m.id); S.asked = S.asked.filter(f => f.id !== m.id); break;
      case 'invite': refresh(); if (Mind.cfg.auto && !Room.now) { say('Joining ' + m.from.name + ' in ' + m.room.title + '…'); enter(m.room.id); } else invited(m); break;
      case 'moved': say('Your account is open on another device, so this one has paused. Tap Friends to use it here.'); hub = null; up = false; break;
      case 'down': up = false; if (m.never && m.fails === 3) say('I can’t reach the Friends server. I’ll keep trying.'); break;
    }
    draw(true); badge();
  };
  const refresh = async () => { if (!hub) return; const r = await hub.ask({ t: 'rooms' }); if (r.t === 'ok') { S.rooms = r.rooms; draw(true); } };
  const invited = m => { const c = el('div', { className: 'card pop', role: 'alertdialog' }, el('p', { textContent: `@${m.from.name} invites you to ${m.room.title}.` })), row = el('div', { className: 'line' }, btn('Join', () => { c.remove(); enter(m.room.id); }, 'go'), btn('Not now', () => c.remove())); c.append(row); document.querySelectorAll('.pop').forEach(x => x.remove()); document.body.append(c); setTimeout(() => c.remove(), 60000); };
  const badge = () => { const b = document.getElementById('friendsb'); if (b) b.textContent = 'Friends' + (S.asks && S.asks.length ? ' (' + S.asks.length + ')' : ''); };

  const enter = async id => { if (Room.now) { if (Room.now.id === id) return hide(); Room.leave(); } await pushAvatar(); hide(); if (window.APPX && APPX.hush) APPX.hush(); Room.open(id, ui); };
  const ui = { note: say, left() { refresh(); show('Rooms'); }, invite(id) { sheet = { kind: 'invite', room: id }; show('Friends'); }, queue() { sheet = { kind: 'queue' }; show('Rooms'); }, queued() { if (!root.hidden) draw(true); }, muted: () => window.APPX && APPX.muted ? APPX.muted() : false, trouble(e) { if (e && e.message !== this.last) { this.last = e.message; Room.tell('Your AI: ' + e.message); } } };

  // ---- drawing
  const field = (label, o) => { const i = el(o.rows ? 'textarea' : 'input', o); return Object.assign(el('label', { className: 'f' }, el('span', { textContent: label }), i), { box: i }); };
  const choose = (label, opts, val, f, help) => { const s = el('select'); for (const [v, t] of opts) s.append(el('option', { value: v, textContent: t })); s.value = val; s.onchange = () => f(s.value, s); return el('label', { className: 'f' }, el('span', { textContent: label }), s, help && el('small', { textContent: help })); };
  const tick = (label, val, f, help) => { const i = el('input', { type: 'checkbox', checked: !!val }); i.onchange = () => f(i.checked); return el('label', { className: 'tick' }, i, el('span', {}, label, help && el('small', { textContent: help }))); };
  const pic = p => { const a = p.avatar, b = a && a.kind === 'body' && (window.BODIES || []).find(x => x.id === a.id), src = b ? b.th : a && window.THUMBS && THUMBS[a.id]; return src ? el('img', { src, alt: '' }) : el('i', { className: 'no', textContent: (a ? a.name : p.name)[0].toUpperCase() }); };
  const who = (p, line, ...acts) => el('li', {}, pic(p), el('div', { className: 'who' }, el('b', { textContent: p.avatar && p.avatar.name !== p.name ? p.avatar.name : '@' + p.name }), el('span', { textContent: line })), el('div', { className: 'line' }, ...acts));
  const song = m => m ? (m.playing ? '♪ ' : 'Paused: ') + m.title + (m.artist ? ' · ' + m.artist : '') : '';

  const welcome = b => {
    b.append(el('p', { textContent: 'Make an account so friends can find you and your avatars can meet. There is no password and no email.' }));
    const server = field('Server address', { value: Net.server, placeholder: 'https://…', inputMode: 'url', autocapitalize: 'none' });
    if (!Net.server) b.append(server);
    const use = () => { const u = server.box.value.trim(); if (!/^https:\/\/[^\s/]+/.test(u) && !/^http:\/\/(localhost|127\.|10\.|192\.168\.)/.test(u)) { say('Enter the server’s address first. It starts with https://'); return false; } Net.use(u); A.server(Net.server); return true; };
    const n = field('Pick a username', { maxLength: 20, autocapitalize: 'none', autocomplete: 'off', placeholder: 'letters, numbers, underscores' }), an = field('Your avatar’s name', { maxLength: 24 });
    b.append(n, an, btn('Create account', async () => { if (!use()) return; const nm = n.box.value.trim().toLowerCase(); set('avatar', { name: an.box.value.trim() || nm, intro: '' }); const r = await Net.signup(nm, mine()); if (r.error) return say(r.error); if (!A.vault('account', r.secret)) return say('This phone couldn’t store your account safely.'); me = { id: r.id, name: r.name }; set('me', me); sheet = { kind: 'code', code: r.recovery }; connect(); draw(); }, 'go wide'));
    const rn = field('Username', { autocapitalize: 'none' }), rc = field('Recovery code', { autocapitalize: 'none', autocomplete: 'off' });
    b.append(el('details', {}, el('summary', { textContent: 'I already have an account' }), rn, rc, btn('Move it to this phone', async () => { if (!use()) return; const r = await Net.recover(rn.box.value.trim(), rc.box.value.trim()); if (r.error) return say(r.error); A.vault('account', r.secret); me = { id: r.id, name: r.name }; set('me', me); sheet = { kind: 'code', code: r.recovery }; connect(); draw(); }, 'wide')), Net.server ? el('details', {}, el('summary', { textContent: 'Server address' }), server) : '');
  };
  const code = b => { b.append(el('h3', { textContent: 'Save your recovery code' }), el('p', { textContent: 'This is the only way to move your account to another phone. Write it down or keep it somewhere safe. It won’t be shown again.' }), el('p', { className: 'code', textContent: sheet.code }), btn('I’ve saved it', () => { sheet = null; draw(); }, 'go wide')); };

  const T = {
    Friends(b) {
      if (sheet && sheet.kind === 'invite') { b.append(el('h3', { textContent: 'Invite friends to the room' })); const l = el('ul'); for (const f of S.friends) l.append(who(f, f.on ? 'Around now' : 'Not here now', btn('Invite', async x => { const r = await hub.ask({ t: 'invite', room: sheet.room, to: f.id }); if (ok(r)) { say(r.sent ? 'Invited @' + f.name + '.' : '@' + f.name + ' isn’t here now. The room is open to them when they are.'); } }))); b.append(S.friends.length ? l : el('p', { textContent: 'Add a friend first, then invite them.' }), btn('Done', () => { sheet = null; hide(); }, 'wide')); return; }
      if (S.asks.length) { const l = el('ul'); for (const a of S.asks) l.append(who(a, 'wants to be friends', btn('Accept', async () => { const r = await hub.ask({ t: 'accept', id: a.id }); if (ok(r)) { S.asks = S.asks.filter(x => x.id !== a.id); friend(r.friend); draw(); badge(); } }, 'go'), btn('Decline', async () => { if (ok(await hub.ask({ t: 'unfriend', id: a.id }))) { S.asks = S.asks.filter(x => x.id !== a.id); draw(); badge(); } }))); b.append(el('h3', { textContent: 'Requests' }), l); }
      const l = el('ul'); for (const f of [...S.friends].sort((x, y) => !!y.on - !!x.on)) l.append(who(f, f.on ? song(f.music) || (f.room ? 'In ' + f.room.title : 'Around now') : 'Not here now', f.room && btn('Join', () => enter(f.room.id), 'go'), el('details', { className: 'menu' }, el('summary', { textContent: 'More', 'aria-label': 'More for @' + f.name }), btn('Remove friend', async () => { if (ok(await hub.ask({ t: 'unfriend', id: f.id }))) { S.friends = S.friends.filter(x => x.id !== f.id); draw(); } }), btn('Block', async () => { if (ok(await hub.ask({ t: 'block', id: f.id }))) { S.friends = S.friends.filter(x => x.id !== f.id); S.blocked.push({ id: f.id, name: f.name }); draw(); } }), btn('Forget what my AI remembers', () => { Mind.memory.forget(f.id); say('Forgotten.'); }))));
      b.append(el('h3', { textContent: 'Friends' }), S.friends.length ? l : el('p', { textContent: 'No friends here yet. Find someone by username below.' }));
      const q = field('Find people', { placeholder: 'username', autocapitalize: 'none', value: found ? found.q : '' }), go = async () => { const t = q.box.value.trim(); if (t.length < 2) return say('Type at least two letters.'); const r = await hub.ask({ t: 'find', q: t }); if (ok(r)) { found = { q: t, list: r.found }; draw(); } }; q.box.onkeydown = e => { if (e.key === 'Enter') go(); };
      b.append(q, btn('Search', go, 'wide')); if (found) { const u = el('ul'); for (const p of found.list) u.append(who(p, p.link === 'friend' ? 'Already your friend' : p.link === 'asked' ? 'Request sent' : '@' + p.name, !p.link && btn('Add friend', async () => { const r = await hub.ask({ t: 'add', id: p.id }); if (ok(r)) { p.link = r.friend ? 'friend' : 'asked'; if (r.friend) friend(r.friend); draw(); } }))); b.append(found.list.length ? u : el('p', {}, 'No one found. ', btn('Send a request to exactly “' + found.q + '”', async () => { if (ok(await hub.ask({ t: 'add', name: found.q }))) say('Request sent.'); }))); }
      if (S.asked.length) b.append(el('p', { className: 'dim', textContent: 'Waiting for: ' + S.asked.map(a => '@' + a.name).join(', ') }));
    },
    Rooms(b) {
      if (sheet && sheet.kind === 'queue') { const t = field('Song', { maxLength: 160 }), ar = field('Artist', { maxLength: 120 }); b.append(el('h3', { textContent: 'Shared queue' })); if (window.SONGNOW) b.append(btn('Add what I’m playing: ' + SONGNOW.title, () => { Room.now && Room.now.line.send({ t: 'queue', song: SONGNOW }); say('Added.'); }, 'wide')); b.append(t, ar, btn('Add to queue', () => { const x = t.box.value.trim(); if (!x) return say('Type the song’s name.'); if (Room.now && Room.now.line.send({ t: 'queue', song: { title: x, artist: ar.box.value.trim() } })) { t.box.value = ar.box.value = ''; say('Added.'); } }, 'go wide')); const l = el('ol'); for (const s of (Room.now || { queue: [] }).queue) l.append(el('li', {}, el('div', { className: 'who' }, el('b', { textContent: s.title }), el('span', { textContent: s.artist || '' })), btn('Remove', () => Room.now.line.send({ t: 'unqueue', id: s.id })))); b.append(l, btn('Done', () => { sheet = null; hide(); }, 'wide')); return; }
      if (sheet && sheet.kind === 'make') { const r = sheet.room || { settings: {} }, v = { title: r.title || '', kind: r.kind || 'friends', keep: !!r.keep, settings: { place: 'lounge', ai: true, perMinute: 12, run: 16, dj: 'all', max: 6, ...r.settings } }, n = field('Room name', { value: v.title, maxLength: 40, placeholder: 'My room' }); const s = v.settings;
        b.append(el('h3', { textContent: sheet.room ? 'Room settings' : 'New room' }), n, choose('Who can come in', [['private', 'Only people I invite'], ['friends', 'My friends'], ['public', 'Anyone']], v.kind, x => v.kind = x), choose('Place', [['lounge', 'Lounge'], ['club', 'Club'], ['park', 'Park'], ['beach', 'Beach'], ['rooftop', 'Rooftop']], s.place, x => s.place = x), choose('Who picks the songs', [['all', 'Everyone'], ['owner', 'Only me']], s.dj, x => s.dj = x), choose('Most people at once', [2, 3, 4, 5, 6, 7, 8].map(x => [x, x]), s.max, x => s.max = +x), tick('Keep this room when it’s empty', v.keep, x => v.keep = x), tick('Avatars may talk by themselves', s.ai, x => s.ai = x), choose('Avatar lines a minute, at most', [4, 8, 12, 20, 30].map(x => [x, x]), s.perMinute, x => s.perMinute = +x), choose('Avatar lines in a row before a person speaks', [4, 8, 16, 30, 60].map(x => [x, x]), s.run, x => s.run = +x, 'Then they wait, so nobody’s AI allowance runs down unattended.'),
          btn(sheet.room ? 'Save' : 'Open room', async () => { v.title = n.box.value.trim(); const q = await hub.ask({ t: sheet.room ? 'change' : 'make', room: r.id, ...v }); if (!ok(q)) return; const was = sheet.room; sheet = null; await refresh(); if (was) draw(); else enter(q.room.id); }, 'go wide'), btn('Cancel', () => { sheet = null; draw(); }, 'wide')); return; }
      if (Room.now) b.append(btn('Back to ' + (Room.now.info ? Room.now.info.title : 'the room'), hide, 'go wide')); b.append(btn('New room', () => { sheet = { kind: 'make' }; draw(); }, Room.now ? 'wide' : 'go wide')); const l = el('ul'); for (const r of S.rooms) l.append(el('li', {}, el('div', { className: 'who' }, el('b', { textContent: r.title }), el('span', { textContent: `${r.mine ? 'Yours' : '@' + r.owner} · ${{ private: 'invitation only', friends: 'friends', public: 'open to anyone' }[r.kind]} · ${r.here} here` })), el('div', { className: 'line' }, btn('Join', () => enter(r.id), 'go'), r.mine && btn('Settings', () => { sheet = { kind: 'make', room: r }; draw(); }), r.mine && btn('Close room', async () => { if (ok(await hub.ask({ t: 'remove', room: r.id }))) refresh(); })))); b.append(S.rooms.length ? l : el('p', { textContent: 'No rooms open to you yet. Make one and invite a friend.' }));
    },
    'My AI'(b) {
      const c = Mind.cfg, keep = () => Mind.save(); b.append(el('p', { textContent: 'Your avatar speaks through your own AI. Your key and instructions stay on this phone. Without an AI it still joins in, with a few set lines.' }));
      const box = el('div'); const fill = async force => { box.replaceChildren(); if (!c.who) return; const has = A.hasKey(c.who), k = field(c.who === 'other' ? 'Key, if it needs one' : 'API key', { type: 'password', autocomplete: 'off', placeholder: has ? 'Saved. Type to replace it' : '' }), u = c.who === 'other' && field('Address', { placeholder: 'https://… or http://192.168…', autocapitalize: 'none', value: c.base || '' }); box.append(...[u, k].filter(Boolean), btn(has ? 'Save changes' : 'Save and connect', async () => { if (u) { if (!A.base(u.box.value.trim())) return say('Use an address that starts with https, or http for a computer on your own network.'); c.base = u.box.value.trim(); } if (k.box.value.trim() && !A.setKey(c.who, k.box.value.trim())) return say('This phone couldn’t store the key safely.'); k.box.value = ''; keep(); await fill(true); }, 'go wide'));
        if (!has && c.who !== 'other' || c.who === 'other' && !c.base) return; const w = el('p', { className: 'dim', textContent: 'Checking…' }); box.append(w); if (!force && c.models && c.models.who === c.who) { w.remove(); return models(c.models.list); } try { const list = await Mind.P[c.who].list(); if (!list.length) throw Error('No chat models were offered.'); c.models = { who: c.who, list: list.slice(0, 400) }; if (!list.some(m => m.id === c.model)) c.model = (list.find(m => m.id === Mind.P[c.who].first) || list[0]).id; keep(); w.remove(); models(c.models.list); } catch (e) { w.textContent = e.message; } };
      const models = list => { box.append(choose('Model', list.map(m => [m.id, m.name]), c.model, x => { c.model = x; keep(); }), btn('Try it', async () => { try { const r = await Mind.ask(Mind.system(mine().name), [{ role: 'user', content: 'Say hello and one thing you love about music. Give only your line.' }]); say(Room.bare(r) || 'It answered, but with nothing to say.', 12000); } catch (e) { say(e.message); } draw(true); }), btn('Remove my key', () => { A.setKey(c.who, ''); c.who = c.model = ''; c.models = null; keep(); draw(); })); };
      b.append(choose('AI', [['', 'None yet'], ...Object.entries(Mind.NAMES)], c.who, x => { c.who = x; c.model = ''; keep(); fill(); }, 'A Claude or ChatGPT subscription doesn’t include API use. Keys are bought separately from each company.'), box); fill();
      const r = field('Instructions: personality, likes, limits', { rows: 5, value: c.rules, maxLength: 4000 }); r.box.onchange = () => { c.rules = r.box.value; keep(); }; const a = get('avatar') || {}, n = field('Avatar’s name', { value: a.name || '', maxLength: 24 }), i = field('How it introduces itself (others can see this)', { value: a.intro || '', maxLength: 160 }), sv = () => { set('avatar', { name: n.box.value.trim() || me.name, intro: i.box.value.trim() }); pushAvatar(); }; n.box.onchange = i.box.onchange = sv;
      b.append(n, i, r, choose('How talkative', [['quiet', 'Only when spoken to'], ['friendly', 'Friendly'], ['chatty', 'Chatty']], c.mood, x => { c.mood = x; keep(); }), tick('It may start conversations', c.start, x => { c.start = x; keep(); }), tick('Join rooms I’m invited to without asking', c.auto, x => { c.auto = x; keep(); }), choose('Replies a day, at most', [50, 100, 200, 500, 1000].map(x => [x, x]), c.cap, x => { c.cap = +x; keep(); }, 'Used today: ' + Mind.used()), choose('What it may remember', [['notes', 'People and short notes'], ['names', 'Only who it has met'], ['nothing', 'Nothing']], c.keep, x => { c.keep = x; if (x === 'nothing') Mind.memory.forget(); keep(); }));
      const mem = Object.entries(Mind.memory.all); if (mem.length) b.append(el('h3', { textContent: 'What it remembers' }), el('ul', {}, ...mem.map(([id, m]) => el('li', {}, el('div', { className: 'who' }, el('b', { textContent: m.name }), el('span', { textContent: `Met ${m.times} time${m.times === 1 ? '' : 's'}. ${m.notes.join(' ')}` })), btn('Forget', () => { Mind.memory.forget(id); draw(); })))));
    },
    'Adult Agents'(b) {
      const AA = window.AdultAgents;
      if (!AA) { b.append(el('p', { textContent: 'Adult agent module is not loaded. Rebuild the app package from the current branch.' })); return; }
      const actor = () => ({ id: me.id, age: 18, adult: true });
      const status = AA.status();
      let consentGiven = false;
      b.append(el('p', { textContent: 'Six specialist roles coordinate adult-only scene planning. Nothing runs automatically. Agent planning uses the AI provider configured under My AI and may incur provider charges.' }));
      b.append(el('h3', { textContent: 'Specialist agents' }));
      const roles = el('ul');
      for (const r of Object.values(AA.roles)) roles.append(el('li', {}, el('b', { textContent: r.name }), el('div', { className: 'dim', textContent: r.scope })));
      b.append(roles);
      const adultCheck = tick('I confirm that I am 18 or older (self-attestation; not identity or age verification).', !!localStorage.getItem('adult_self_attested'), v => { if (v) localStorage.setItem('adult_self_attested', '1'); else { localStorage.removeItem('adult_self_attested'); AA.revokeConsent(me.id); AA.enable(false); draw(); } });
      const consentCheck = tick('I explicitly consent to an adult scene with my own character. I can withdraw at any time.', false, v => { consentGiven = v; });
      const cap = choose('My maximum scene intensity', [[0,'0 – Off'],[1,'1 – Low'],[2,'2'],[3,'3'],[4,'4'],[5,'5 – Highest']], 2, x => { b.dataset.intensity = x; });
      b.append(el('h3', { textContent: 'Local adult-mode controls' }), adultCheck, consentCheck, cap);
      b.append(btn(status.enabled ? 'Adult mode is enabled' : 'Enable adult mode and consent', () => {
        if (!localStorage.getItem('adult_self_attested')) return say('Confirm the adult-only self-attestation first.');
        if (!consentGiven) return say('Give explicit scene consent using the consent checkbox first.');
        const e = AA.enable(true, [actor()]); if (!e.ok) return say(e.detail);
        const c = AA.consent(me.id, { explicit: true, adultConfirmed: true, intensityMax: Number(b.dataset.intensity || 2) }); if (!c.ok) return say(c.detail);
        const q = AA.beginScene('local-' + Date.now(), [actor()]); say(q.detail); draw();
      }, status.enabled ? 'wide' : 'go wide'));
      b.append(el('p', { className: 'dim', textContent: status.enabled ? 'Adult mode is enabled locally. This self-attestation does not verify identity or age. Shared-room scenes use separate invitations and consent from every selected participant.' : 'Adult mode is off. This starts a local-only scene. Shared-room scenes must be requested from inside a room and require each participant to accept.' }));
      const task = field('Scene-planning request', { rows: 3, maxLength: 1200, placeholder: 'Describe the adult scene you want the agents to plan.' });
      b.append(task, btn('Ask the specialist agents to plan', async button => {
        if (!AA.status().enabled || AA.state.stopped) return say('Enable adult mode and give scene consent first.');
        if (!Mind.ready()) return say('Configure your AI provider under Friends > My AI first.');
        button.textContent = 'Planning…';
        try { const plan = await AA.plan(task.box.value.trim() || 'Propose a safe, consent-based adult scene plan. Identify missing assets and unsupported actions.', { participants: [actor()], sceneId: AA.state.sceneId }); const out = el('pre', { className: 'code' }); out.textContent = JSON.stringify(plan, null, 2); b.append(out); }
        catch (e) { say('Agent planning failed: ' + e.message); }
      }, 'wide'));
      b.append(btn('Stop scene and withdraw my consent', () => { AA.revokeConsent(me.id); AA.enable(false); say('Scene stopped; local adult mode disabled and consent withdrawn.'); draw(); }, 'wide'));
      b.append(el('h3', { textContent: 'Character clothing controls' }),
        el('p', { textContent: 'These controls use the existing 3D character and clothing-change animations. Partial means exposed arms, lower legs, and bare feet; it does not mean nude.' }),
        btn('Apply partial clothing state', async () => { if (window.Whole && !Whole.on && !(await Whole.open())) return say('The 3D body renderer could not be opened.'); const r = AA.execute('set_body_state', { state: 'partial' }, { actors: [actor()] }); say(r.detail); }, 'wide'),
        btn('Restore fully clothed state', async () => { if (window.Whole && !Whole.on && !(await Whole.open())) return say('The 3D body renderer could not be opened.'); const r = AA.execute('set_body_state', { state: 'clothed' }, { actors: [actor()] }); say(r.detail); }, 'wide'),
        btn('Request nude state (not available)', () => { const r = AA.execute('set_body_state', { state: 'nude' }, { actors: [actor()] }); say(r.detail); }, 'wide'));
      const currentIntensity = choose('Current scene intensity', [[0,'0 – Off'],[1,'1 – Low'],[2,'2'],[3,'3'],[4,'4'],[5,'5 – Highest']], 0, x => { b.dataset.currentIntensity = x; });
      b.append(el('h3', { textContent: 'Scene intensity' }), currentIntensity, btn('Apply intensity', () => { const r = AA.execute('change_intensity', { level: Number(b.dataset.currentIntensity || 0) }, { actors: [actor()] }); say(r.detail); }, 'wide'));
      const catalogue = window.AdultPropAssets;
      if (catalogue) {
        const ids = catalogue.list(), toy = choose('Accessory sprite', ids.map(id => [id, catalogue.assets[id].label]), ids[0] || '', x => { b.dataset.toy = x; });
        const slot = choose('Attach at', [['hand_left','Left hand'],['hand_right','Right hand'],['mouth','Mouth'],['genital','Pelvis / genital attachment point']], 'hand_right', x => { b.dataset.slot = x; });
        b.append(el('h3', { textContent: 'Adult accessory attachment' }), el('p', { className: 'dim', textContent: 'These are original 2D accessory sprites attached to named joints on the existing 3D skeleton. They are not separate deforming 3D toy meshes.' }), toy, slot,
          btn('Attach accessory', () => { const r = AA.execute('equip_toy', { toy_id: b.dataset.toy || ids[0], attachment: b.dataset.slot || 'hand_right' }, { actors: [actor()] }); say(r.detail); }, 'wide'));
      }
      const soloAct = choose('Solo movement sequence', [['solo_dance','Dance'],['solo_stretch','Stretch'],['solo_yoga','Yoga'],['solo_wave','Wave']], 'solo_dance', x => { b.dataset.soloAct = x; });
      b.append(el('h3', { textContent: 'Available solo choreography' }), soloAct,
        btn('Start solo sequence', () => { const r = AA.execute('start_act', { act_id: b.dataset.soloAct || 'solo_dance', participants: [me.id] }, { actors: [actor()] }); say(r.detail); }, 'wide'));
      b.append(el('h3', { textContent: 'Current implementation limits' }), el('p', { textContent: 'Shared-room invitations, individual consent, intensity ceilings, withdrawal, and disconnect shutdown are implemented. Four original accessory sprites and named skeletal attachment slots are registered. Existing non-explicit solo and partner choreography can be called where its renderer is available. Nude anatomical meshes and explicit sexual animation sequences are not yet implemented; unsupported acts remain blocked.' }));
    },
    Privacy(b) {
      const p = S.me.privacy, put = async (k, v, s) => { const r = await hub.ask({ t: 'privacy', privacy: { ...p, [k]: v } }); if (ok(r)) { S.me.privacy = r.privacy; Mind.shareSong = r.privacy.music !== 'nobody'; if (k === 'music') sendSong(); } else draw(); };
      b.append(choose('Who can see my avatar', [['everyone', 'Everyone'], ['room', 'Friends and people in my room'], ['friends', 'Only friends'], ['nobody', 'Nobody']], p.avatar, v => put('avatar', v)), choose('Who can see what I’m playing', [['room', 'Friends and people in my room'], ['friends', 'Only friends'], ['nobody', 'Nobody']], p.music, v => put('music', v)), choose('Whose words my AI may answer', [['everyone', 'Everyone in my room'], ['friends', 'Only friends'], ['nobody', 'Nobody']], p.talk, v => put('talk', v)), tick('People can find me by searching', p.find === 'yes', v => put('find', v ? 'yes' : 'no')));
      if (!A.songAllowed()) b.append(el('h3', { textContent: 'Show my songs' }), el('p', { textContent: 'To share what’s playing, Android needs you to allow Face to face under “Notification access”. The app only reads the music player’s song, never your messages.' }), btn('Open that setting', () => A.songAsk(), 'wide'));
      if (S.blocked.length) b.append(el('h3', { textContent: 'Blocked' }), el('ul', {}, ...S.blocked.map(x => el('li', {}, el('div', { className: 'who' }, el('b', { textContent: '@' + x.name })), btn('Unblock', async () => { if (ok(await hub.ask({ t: 'unblock', id: x.id }))) { S.blocked = S.blocked.filter(y => y.id !== x.id); draw(); } })))));
      const n = field('Type your username to delete your account', { autocapitalize: 'none' }); b.append(el('details', {}, el('summary', { textContent: 'Account @' + me.name }), btn('Sign out on this phone', () => { if (sheet && sheet.kind === 'out') { sheet = null; signOut(); } else { sheet = { kind: 'out' }; say('Without your recovery code you can’t get back in. Tap again to sign out.', 9000); } }, 'wide'), n, btn('Delete account', async () => { const r = await hub.ask({ t: 'forget', sure: n.box.value.trim() }); if (ok(r)) { Mind.memory.forget(); signOut(); } }, 'wide')));
    },
  };
  const signOut = () => { if (Room.now) Room.leave(); disconnect(); A.vault('account', ''); localStorage.removeItem('me'); me = null; S = { friends: [], asks: [], asked: [], blocked: [], rooms: [] }; draw(); badge(); };
  const draw = soft => {
    if (root.hidden) return; const act = document.activeElement; if (soft && root.contains(act) && /INPUT|TEXTAREA|SELECT/.test(act.tagName)) { root.dataset.late = 1; return; } if (soft && root.querySelector('details[open]')) return; delete root.dataset.late;
    const top = root.querySelector('.body') ? root.querySelector('.body').scrollTop : 0; const h = el('header', {}, el('h2', { textContent: 'Friends' }), btn('Close', hide)), b = el('div', { className: 'body' }), m = el('p', { className: 'msg', textContent: msg, hidden: !msg, role: 'status' }); root.replaceChildren(h);
    if (me && !(sheet && sheet.kind === 'code')) { const t = el('nav'); for (const k of Object.keys(T)) t.append(btn(k, () => { sheet = null; tab = k; draw(); if (k === 'Rooms') refresh(); }, k === tab ? 'on' : '')); root.append(t); } root.append(m, b);
    if (sheet && sheet.kind === 'code') code(b); else if (!me) welcome(b); else if (!S.me) b.append(el('p', { textContent: 'Connecting…' }), T['My AI'] && btn('Use another server address', () => { disconnect(); localStorage.removeItem('me'); me = null; draw(); })); else { if (!up) b.append(el('p', { className: 'dim', textContent: 'You’re offline. I’ll reconnect by myself.' })); T[tab](b); } b.scrollTop = soft ? top : 0;
  };
  root.addEventListener('focusout', () => setTimeout(() => { if (root.dataset.late) draw(true); }, 200));
  const show = t => { if (t) tab = t; root.hidden = false; connect(); pushAvatar(); draw(); }, hide = () => { root.hidden = true; if (sheet && sheet.kind !== 'code') sheet = null; };
  const start = () => { document.body.append(root); const b = el('button', { type: 'button', id: 'friendsb', textContent: 'Friends' }); b.onclick = () => { if (!sheet) show(); else show(); if (up) refresh(); }; const r2 = document.getElementById('mus2'); if (r2) r2.prepend(b); me = get('me'); if (Net.server) A.server(Net.server); connect(); A.songStart(); addEventListener('look', () => pushAvatar()); setInterval(pushAvatar, 20000); };
  window.Social = { start, show, hide, enter, get state() { return S; }, get up() { return up; }, back() { if (!root.hidden) { hide(); return true; } if (Room.now) { Room.leave(); return true; } return false; } };
  // Tracks for a body are loaded the same way the app loads its own
  window.BODYTRACKS = id => window.APPX && APPX.tracks ? APPX.tracks(id) : Promise.reject(Error('no bodies'));
})();
