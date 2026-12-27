/* The item the person entered, or nothing. Claude says which brand and model its sources are about and shows the words that prove it.
   This page checks that against what was asked before anything else is looked up, so a similar item can never take its place */
const flat = t => String(t ?? '').normalize('NFKD').toLowerCase().replace(/[^a-z0-9]+/g, '');
/* Words that are a model number: letters and digits together, and not a size, a voltage or the like */
const modelsIn = t => String(t).split(/[\s,()\/|"“”]+/).map(w => w.replace(/^[^a-z0-9]+|[^a-z0-9]+$/gi, '')).filter(w => /[a-z]/i.test(w) && /\d/.test(w) && flat(w).length > 3 && !/^\d+(\.\d+)?-?(x\d+.*|in|inch|inches|ft|feet|mm|cm|m|v|volt|volts|w|watt|watts|a|amp|amps|hp|gal|gallon|gallons|qt|quart|lb|lbs|oz|btu|btus|hz|ghz|mhz|gb|tb|mah|psi|cfm|rpm|p|k|kw|kwh|cu|cc|ga|gauge|person|piece|pieces|pack|pc|pcs|tier|drawer|door|speed|jet|jets|shelf|seat|seater|burner|year|st|nd|rd|th)$/i.test(w)).map(flat);
/* Built on site or grown, so there is no brand to match */
const SITEMADE = /\b(tree|shrub|bush|plant|hedge|flower|grass|lawn|garden bed|deck|patio|fence|pool|path|walkway|pergola|gazebo|porch|retaining wall|fire pit|steps|paver|gravel|mulch|pond|driveway)s?\b/i;
const fits = (a, b) => { a = flat(a); b = flat(b); return !!a && !!b && (a === b || a.length > 4 && b.length > 4 && (a.startsWith(b) || b.startsWith(a))); }; // a color or run code may follow the model
const cleanProof = v => (Array.isArray(v) ? v : []).filter(p => p && typeof p === 'object' && /^https:\/\/\S{4,500}$/.test(p.url)).slice(0, 6).map(p => ({ url: p.url, title: String(p.title ?? '').slice(0, 200), says: String(p.says ?? '').slice(0, 400) }));
/* Other real items that could be meant. The person picks: nothing is looked up until then */
const cleanNear = v => [...new Set((Array.isArray(v) ? v : []).map(n => String(n ?? '').replace(/\s+/g, ' ').trim().slice(0, 90)).filter(Boolean))].slice(0, 4);
/* '' when the answer is about the item that was asked for, or why it is not, in plain words */
function notSame(ask, r, own = false) {
  const no = t => t + '. I stopped there, so nothing else was used up', name = String(ask).replace(/\s+/g, ' ').trim().slice(0, 70), why = String(r?.why ?? '').replace(/\s+/g, ' ').trim().slice(0, 200).replace(/[.\s]+$/, '');
  if (!r || typeof r !== 'object') return no(`I could not read what came back for ${name}`); if (r.found === false || r.exact !== true) return no(r.vague === true ? `“${name}” could be many different items. Pick the exact brand and model` : why || `I could not find the exact ${name}`);
  if (own) return ''; // the person gave its own pictures or papers
  const proof = cleanProof(r.proof); if (!proof.length) return no(`I found no page about the exact ${name}`); const text = flat(proof.map(p => p.title + ' ' + p.says + ' ' + p.url).join(' ')), q = r.asked && typeof r.asked === 'object' ? r.asked : {}, codes = modelsIn(ask), said = flat(ask);
  for (const c of codes) if (!text.includes(c) && !fits(c, r.model)) return no(`What I found is not the exact ${name}`);
  if (r.sitemade === true && SITEMADE.test(ask) && !codes.length) return ''; if (!flat(q.brand) || !flat(q.model)) return no(`“${name}” could be many different items. Pick the exact brand and model`);
  if (!said.includes(flat(q.brand)) && !said.includes(flat(q.model))) return no(`What I found is not the exact ${name}`);
  if (!fits(q.brand, r.brand) && flat(q.brand) !== flat(r.brand)) return no(`I only found one by ${String(r.brand ?? 'another brand').slice(0, 40)}, not the ${name}`); if (!fits(q.model, r.model) && flat(q.model) !== flat(r.model)) return no(`I only found the ${String(r.brand ?? '').slice(0, 40)} ${String(r.model ?? '').slice(0, 50)}, not the ${name}`);
  return text.includes(flat(r.brand)) ? '' : no(`The pages I found do not name the exact ${name}`);
}
/* Said to Claude the same way in every lookup */
const SAMERULE = `THIS EXACT ITEM ONLY. People build from this, so a wrong fact can hurt someone. Never use another brand, model, size or version, a "similar" or "typical" one, or a generic one, for any part of the answer, and never fill a gap with what such products usually have. A manual or parts list counts only when it names this model, or says it covers it. If the name could mean more than one item, or you cannot find this one, stop searching and reply {"found":false,"vague":true if the name does not say which item,"why":"one short plain sentence: what you could not find","near":["up to 4 full names, brand and model, of real items the person may mean"]}.`;
const SAMEFORM = `"exact":true only if every source is about this exact item,"asked":{"brand":"the brand in the name given","model":"the model number or product name in it"},"brand":"brand your sources are about","model":"model your sources are about","proof":[{"url":"https://...","title":"page title","says":"the exact words on that page that name this model"}]`;
/* Parts with a source for this item. The rest is left out, never guessed */
const withSource = (parts, own = false) => (parts || []).filter(p => p.seen === true && (own || p.src));
/* A store's search or category page is not the item's page, and a price from one is not its price */
const itemPage = u => { try { const x = new URL(u), p = x.pathname.toLowerCase(); return x.protocol === 'https:' && p.length > 1 && !/\/(sb\d+|search|s|b|c|cat|category|categories|collections|browse|shop)(\/|$)/.test(p.replace(/\/(collections\/[^/]+\/)?products?\/.+$/, '/item')) && !/(^|&)(q|k|query|keyword|search|searchterm|ntt)=/i.test(x.search.slice(1)); } catch { return false; } };
if (typeof module !== 'undefined') module.exports = { modelsIn, notSame, cleanNear, cleanProof, withSource, itemPage, fits };
