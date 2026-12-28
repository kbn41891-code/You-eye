// Small helpers shared by the hub and the rooms.
export const json = (body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store', 'access-control-allow-origin': '*' } });

export const rid = (bytes = 9) =>
  btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(bytes)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=/g, '');

export const hash = async s =>
  [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, '0')).join('');

/** Plain text of a limited length, with control characters removed. Anything that isn't a string becomes ''. */
export const text = (v, max) => (typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]+/g, ' ').trim().slice(0, max) : '');
export const word = v => (typeof v === 'string' && /^[a-z0-9 _:.-]{1,40}$/i.test(v) ? v : '');
export const num = (v, lo, hi, or) => (Number.isFinite(v) ? Math.min(hi, Math.max(lo, v)) : or);
export const pick = (v, list, or) => (list.includes(v) ? v : or);

/** Only these parts of an avatar are ever accepted, stored or passed on. There is no field for private instructions. */
export function avatar(a = {}) {
  a = a && typeof a === 'object' ? a : {};
  const out = { name: text(a.name, 24), kind: pick(a.kind, ['face', 'body'], 'face'), id: word(a.id), voice: word(a.voice), sex: pick(a.sex, ['f', 'm'], 'f'), intro: text(a.intro, 160) };
  const look = a.look && typeof a.look === 'object' ? JSON.stringify(a.look) : '';
  if (look && look.length <= 1500) out.look = JSON.parse(look);
  return out;
}

export function song(m) {
  if (!m || typeof m !== 'object') return null;
  const title = text(m.title, 160);
  return title ? { title, artist: text(m.artist, 120), album: text(m.album, 120), playing: !!m.playing } : null;
}

export const PRIVACY = { avatar: ['nobody', 'friends', 'room', 'everyone'], music: ['nobody', 'friends', 'room'], talk: ['nobody', 'friends', 'everyone'], find: ['no', 'yes'] };
export const PRIVACY_DEFAULT = { avatar: 'room', music: 'friends', talk: 'everyone', find: 'yes' };
export const privacy = (v, was = PRIVACY_DEFAULT) =>
  Object.fromEntries(Object.entries(PRIVACY).map(([k, list]) => [k, pick(v && v[k], list, was[k])]));

/** May `viewer` see something whose owner chose `rule`? A room shows to friends and to whoever shares the room. */
export const allows = (rule, isFriend, sameRoom) =>
  rule === 'everyone' || (rule === 'room' && (isFriend || sameRoom)) || (rule === 'friends' && isFriend);

/** A steady allowance: `burst` at once, refilled at `perSec`. */
export class Bucket {
  constructor(burst, perSec) { this.max = this.left = burst; this.rate = perSec; this.at = Date.now(); }
  take(n = 1) {
    const now = Date.now();
    this.left = Math.min(this.max, this.left + ((now - this.at) / 1000) * this.rate); this.at = now;
    if (this.left < n) return false;
    this.left -= n; return true;
  }
}
