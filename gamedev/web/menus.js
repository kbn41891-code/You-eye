// The room's menus (talk, moves, music) and what words mean here. Words come from the box, or from the app's microphone.
const el = (t, p = {}, ...k) => { const e = Object.assign(document.createElement(t), p); e.append(...k); return e; }, $ = id => document.getElementById(id);
export function menus(G) {
  const { host, beat } = G, sheet = $('sheet'); let kind = '', withWho = null, last = '';
  const B = (t, f, c = '') => el('button', { type: 'button', textContent: t, onclick: f, className: c }), row = (...k) => el('div', { className: 'r' }, ...k);
  const open = (k, title, ...body) => { kind = k; sheet.replaceChildren(el('div', { className: 'h' }, el('h2', { textContent: title }), B('Close', () => sheet.close())), ...body); if (!sheet.open) sheet.show(); };
  sheet.addEventListener('close', () => { kind = ''; });
  const line = (label, go, f) => { const i = el('input', { type: 'text', placeholder: label, ariaLabel: label, enterKeyHint: 'send', autocomplete: 'off' }), send = () => { const t = i.value.trim(); if (t) { i.value = ''; i.blur(); f(t); } }; i.addEventListener('keydown', e => { if (e.key === 'Enter') send(); }); return row(i, B(go, send, 'go')); };
  const MOVES = [['Dances', G.DANCES], ['Moves', ['big wave', 'deep bow', 'laughing', 'stretch out', 'yoga', 'jumping jacks', 'boxing', 'tai chi']]], cap = s => s[0].toUpperCase() + s.slice(1).replace(/ dance$/, '');
  const act = n => { if (G.held) return G.say('Put that down first.'); if (G.me.busy && !G.me.loose) return; G.me.stop(); const p = G.me, go = () => p.busy ? setTimeout(go, 60) : p.play(n, true); go(); };
  const moves = () => open('moves', 'Moves', ...MOVES.flatMap(([t, L]) => [el('h3', { textContent: t }), row(...L.map(n => B(cap(n), () => act(n))))]));
  const talk = (t = withWho || G.near) => { withWho = t && t.person ? t : null; const n = withWho && withWho.item.name; open('talk', n ? 'With ' + n : 'Say something', line(n ? 'Say something to ' + n : 'Dance, sit down, play a song…', 'Say', hear), row(...(host ? [B(host.hearing() ? 'Stop listening' : 'Talk out loud', () => { host.listen(); setTimeout(() => kind === 'talk' && talk(), 700); })] : []), ...(n ? [B('Be ' + n, () => { if (G.be(withWho)) { withWho = null; sheet.close(); } }), B('Dance together', () => { const w = withWho; w.person.stop(); act(G.DANCES[0]); const go = () => w.person.busy ? setTimeout(go, 60) : w.person.play(G.DANCES[0]); go(); })] : []))); };

  // ---- music: the hand goes to the radio first, then it happens
  const out = (u, t) => el('a', { href: u, target: '_blank', rel: 'noopener', textContent: t });
  const play = (k, q = '') => { const go = () => { if (host) host.music(k, q); else if (k === 'pause' || (k === 'toggle' && beat.on)) beat.stop(); else beat.start(); setTimeout(tick, 400); }; if (G.held || G.me.busy || k === 'up' || k === 'down') return go(); G.atRadio(undefined, go).then(ok => { if (!ok) go(); }); };
  const state = () => { if (!host) return { playing: beat.on, title: beat.on ? 'The room’s own beat' : '', artist: '' }; try { return host.now(); } catch { return { playing: false, title: '', artist: '' }; } };
  const music = () => {
    const s = state(); last = JSON.stringify(s); let q = ''; const links = el('div', { className: 'r' }), show = () => links.replaceChildren(out('https://music.youtube.com/search?q=' + encodeURIComponent(q), 'Find in YouTube Music'), out('https://www.youtube.com/results?search_query=' + encodeURIComponent(q), 'Find on YouTube'));
    const head = [el('p', { className: 'song', textContent: s.title || (s.playing ? 'Music is playing' : 'Nothing playing') }), el('p', { textContent: s.artist || '' })], mid = host ? row(B('Back', () => play('back')), B(s.playing ? 'Pause' : 'Play', () => play('toggle'), 'go'), B('Skip', () => play('next'))) : row(B(s.playing ? 'Stop the beat' : 'Play the room’s beat', () => play('toggle'), 'go'));
    if (host) open('music', 'Radio', ...head, mid, line('Song or artist', 'Play it', t => play('find', t)), row(B('Quieter', () => play('down')), B('Louder', () => play('up')), B('YouTube Music', () => host.music('page', 'home')), B('Search on YouTube', () => { const i = sheet.querySelector('input'); host.music('video', i.value.trim() || s.title || 'music'); })));
    else { const i = el('input', { type: 'text', placeholder: 'Song or artist', ariaLabel: 'Song or artist', autocomplete: 'off' }); i.addEventListener('input', () => { q = i.value; show(); }); show(); open('music', 'Radio', ...head, mid, row(i), links, el('p', { className: 'small', textContent: 'These open YouTube outside this page. In the Face to face app, this radio runs YouTube Music on your phone.' })); }
  };
  // ---- the computer: the real browser, first on its screen, then behind everybody
  const full = t => /^https?:\/\//i.test(t) ? t : /^[^\s/]+\.[a-z]{2,}([/?#].*)?$/i.test(t) ? 'https://' + t : 'https://www.google.com/search?q=' + encodeURIComponent(t);
  let shared = null, page = { title: '', url: '', back: false };
  const live = host && host.browser, share = !host && navigator.mediaDevices && navigator.mediaDevices.getDisplayMedia;
  const off = () => { if (live) live.close(); if (shared) { shared.getTracks().forEach(t => t.stop()); shared = null; $('back').srcObject = null; } G.screenOff(); sheet.close(); };
  const show = async url => {
    if (live) { if (G.behind) return live.open(full(url)); sheet.close(); if (!await G.screenOn(() => live.open(full(url)))) { live.close(); G.say('Free your hands first, then try the computer again.'); } return; }
    let s; try { s = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false }); } catch (e) { return G.say(e.name === 'NotAllowedError' ? 'Your screen wasn’t shared. If you weren’t asked, this page isn’t allowed to: use the Face to face app instead.' : 'This browser can’t share its screen.', 7); }
    shared = s; $('back').srcObject = s; $('back').classList.add('on'); $('back').play().catch(() => { }); s.getVideoTracks()[0].onended = off; sheet.close(); if (!await G.screenOn()) off();
  };
  const paged = p => { page = p; $('where').textContent = p.title || p.url || 'Loading…'; $('w1').disabled = !p.back; };
  const computer = () => {
    if (live) return open('computer', 'Computer', el('p', { textContent: G.behind ? 'Tap anything on the page and someone will try it. Tap Use the page to scroll and tap it yourself.' : 'Pick a page. It becomes the background, live.' }), line('Search or web address', 'Open', show), row(...[['YouTube', 'https://m.youtube.com/'], ['YouTube Music', 'https://music.youtube.com/'], ['Google', 'https://www.google.com/'], ['Wikipedia', 'https://en.m.wikipedia.org/']].map(([n, u]) => B(n, () => { show(u); sheet.close(); }))), el('p', { className: 'small', textContent: 'To bring a page from Chrome: tap Share there, then Face to face.' }), ...(G.behind ? [row(B('Turn it off', off))] : []));
    if (share) return open('computer', 'Computer', el('p', { textContent: 'Choose your browser window or a tab. It shows live behind everyone, only on this page.' }), row(G.behind ? B('Turn it off', off) : B('Show my browser', () => show(), 'go')));
    open('computer', 'Computer', el('p', { textContent: 'A phone’s web browser can’t show its own screen here. In the Face to face app, this computer puts a live browser behind everyone.' }));
  };
  const using = on => { document.body.classList.toggle('using', on); $('w2').textContent = on ? 'Move people' : 'Use the page'; if (live) live.use(on); };
  $('w1').onclick = () => live && live.back(); $('w2').onclick = () => using(!document.body.classList.contains('using')); $('w3').onclick = () => { using(false); off(); }; $('w1').hidden = $('w2').hidden = !live; if (!live) $('where').textContent = 'Your browser';
  if (host) { host.paged = paged; host.shared = u => show(u); }

  const tick = () => { const s = state(); if (s.playing !== G.music()) G.party(s.playing); if (kind === 'music' && JSON.stringify(s) !== last && document.activeElement !== sheet.querySelector('input')) music(); };
  setInterval(tick, 1000);

  // ---- things on the page behind them
  const folk = () => [{ item: G.mine, person: G.me }, ...G.things.filter(t => t.person)], closest = i => { const x = G.buy.spot(i, 0).at.x; return folk().filter(t => !t.person.trying).sort((a, b) => Math.abs(a.person.o.position.x - x) - Math.abs(b.person.o.position.x - x))[0]; };
  const pickItem = (i, who = closest(i)) => { if (!who) return; const p = who.person, name = who.item.name === 'You' ? 'you' : who.item.name;
    open('item', G.buy.short(i.title), el('p', { textContent: i.price || '' }), el('h3', { textContent: 'Who tries it?' }), row(...folk().map(t => { const b = B(t.item.name, () => pickItem(i, t), t === who ? 'go' : ''); b.setAttribute('aria-pressed', String(t === who)); return b; })), row(B('Try it', () => { sheet.close(); G.buy.use(p, i); }, 'go'), B('Everyone try it', () => { sheet.close(); folk().forEach((t, n) => setTimeout(() => G.buy.use(t.person, i), n * 500)); }), ...(i.link ? [B('Open it', () => { sheet.close(); G.buy.open(p, i); })] : []), ...(p.prop ? [B('Put it back', () => { sheet.close(); G.buy.back(p); })] : []), B('Own clothes', () => { sheet.close(); G.buy.undress(p); }))); };
  const tapped = async (x, y) => { if (!G.buy.live || y < 56) return; const L = await G.buy.list(x / innerWidth, (y - 56) / (innerHeight - 56)); if (L[0]) pickItem(L[0]); else if (sheet.open && kind === 'item') sheet.close(); };
  const shopWords = async (s, who) => { // true: it was about the page
    if (!G.behind || !G.buy.live) return false; const all = /\b(everyone|everybody|all of you)\b/.test(s), L = all ? folk() : [who || { person: G.me }];
    const d = /\bscroll (up|down)\b/.exec(s) || (/^(next|more) (page|items|things)$/.test(s) ? [0, 'down'] : null); if (d) { G.buy.scroll(L[0].person, d[1] === 'up' ? -1 : 1); return true; }
    if (/\b(put (it|that|them|everything) back|give it back)\b/.test(s)) { for (const t of all || !who ? folk() : L) G.buy.back(t.person); return true; } if (/\b(take (it|that|them|everything) off|own clothes)\b/.test(s)) { for (const t of all || !who ? folk() : L) G.buy.undress(t.person); return true; }
    const m = /\b(?:try(?: on| out)?|wear|put on|grab|take|hold|pick up|get|show me|drink|use)\b(.*)$/.exec(s); if (!m) return false; const i = await G.buy.named(m[1]); if (!i) { if (!/\btry|wear|put on\b/.test(s)) return false; L[0].person.say('I can’t see that on this page.'); return true; } L.forEach((t, n) => setTimeout(() => G.buy.use(t.person, i), n * 500)); return true;
  };

  // ---- what words mean
  const SMALL = [[/how are you|how's it going/, ['Doing well. You?', 'Good. I like this floor.']], [/your name|who are you/, null], [/\b(hi|hello|hey)\b/, ['Hello!', 'Hey there.']], [/thank/, ['Any time.']], [/bye|see you/, ['See you around.']], [/joke/, ['I would tell you the one about the roof, but it’s over your head.']]];
  async function hear(text) {
    const s = text.toLowerCase().replace(/[^\p{L}\p{N}' ]/gu, ' ').replace(/\s+/g, ' ').trim(), people = G.things.filter(t => t.person), named = people.find(t => new RegExp('\\b' + t.item.name.toLowerCase() + '\\b').test(s)), one = named || withWho || (G.near && G.near.person ? G.near : null) || people.sort((a, b) => a.o.position.distanceTo(G.me.o.position) - b.o.position.distanceTo(G.me.o.position))[0];
    if (/^(be|become|switch to|i want to be|let me be) /.test(s) && named) return void G.be(named);
    if (await shopWords(s, named)) return;
    const all = MOVES.flatMap(m => m[1]), n = all.find(n => s.includes(n.replace(/ dance$/, ''))) || (/\bdance\b/.test(s) && !/\bstop\b/.test(s) ? G.DANCES[Math.random() * G.DANCES.length | 0] : /\bwave\b/.test(s) ? 'big wave' : /\bbow\b/.test(s) ? 'deep bow' : /\bstretch\b/.test(s) ? 'stretch out' : /\blaugh\b/.test(s) ? 'laughing' : '');
    if (n) { if (named) { named.person.stop(); const go = () => named.person.busy ? setTimeout(go, 60) : named.person.play(n); return go(); } return act(n); }
    if (/^stop( dancing| it)?$/.test(s) && G.me.one) return G.me.stop();
    const thing = /\b(sit|take a seat)\b/.test(s) ? 'sit' : /pick (it |that |the \w+ )?up|\b(grab|lift)\b/.test(s) ? 'pick_up' : ''; if (thing) { const t = G.things.find(t => t.item.actions.includes(thing)); if (t && !G.held) { G.near = t; return G.use(); } } if (/put (it|that|the \w+) down|\bdrop\b/.test(s) && G.held) return G.use();
    const go = /^(?:open|go to|browse(?: to)?|look up|search(?: the web)?(?: for)?) (.+)$/.exec(text.trim().replace(/[.!?]+$/, '').toLowerCase()); if (go && live) return void show(go[1].replace(/^(the )?(browser|computer)$/, 'https://www.google.com/').replace(/^youtube$/, 'https://m.youtube.com/').replace(/ dot /g, '.')); if (/\b(browser|computer)\b/.test(s)) { if (/\b(off|close)\b/.test(s)) return off(); return computer(); }
    const m = host ? host.words(text) : /^(play|put on)\b/.test(s) ? ['play', ''] : /^(pause|stop)( the)? music$|^pause$/.test(s) ? ['pause', ''] : null; if (m) { if (!host && s.split(' ').length > 1 && m[0] === 'play' && !/music|beat|radio/.test(s)) { music(); const i = sheet.querySelector('input'); i.value = text.replace(/^(play|put on)\s+/i, ''); i.dispatchEvent(new Event('input')); return; } return play(...m); }
    if (/\b(come here|come over|follow me)\b/.test(s)) { const p = one.person, w = G.me.o.position.clone().sub(p.o.position).setY(0), d = w.length(); p.stop(); const go = () => { if (p.busy) return setTimeout(go, 60); w.normalize(); if (d > 1) p.goTo(G.me.o.position.clone().addScaledVector(w, -.95), w); p.say('Coming.'); }; return go(); }
    const hit = SMALL.find(([r]) => r.test(s)); let a = hit ? hit[1] ? hit[1][Math.random() * hit[1].length | 0] : 'I’m ' + one.item.name + '.' : ''; if (host) try { a = await host.think(text, one.item.name) || a; } catch { } one.person.say(a || 'I only know small talk, music and moves on this page.');
  }
  $('b1').onclick = () => talk(G.near); $('b2').onclick = moves; $('b3').onclick = music; $('b4').onclick = computer; $('b5').hidden = !host;
  $('b5').onclick = () => open('more', 'More', row(...host.more.map(([n, f]) => B(n, () => { off(); f(); }))));
  return { computer, tapped, using, off, back: () => { if (document.body.classList.contains('using')) { if (page.back) live.back(); else using(false); return true; } if (sheet.open) { sheet.close(); return true; } if (G.behind) { off(); return true; } return false; }, talk, moves, music, hear, close: () => sheet.open ? (sheet.close(), true) : false };
}
