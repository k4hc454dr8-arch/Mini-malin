// Serveur du code famille de Mini Malin (Cloudflare Workers + D1). Aucun prénom ni code n'est écrit dans les journaux.
const JOUR = 864e5, HEURE = 36e5, MO = 1024 * 1024;
const ALPHA = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'; // 31 signes, sans I L O 0 1
const MAX = { demande: 260000, donnees: 120000, enfants: 12, rates: 30, codesParConnexion: 10, codesParBloc: 30, codesParJour: 300, codesSecours: 1000, envoisParJour: 14000, envoisSecours: 18000, envoisReserve: 50, envoisConnexion: 2000, envoisBloc: 4000, envoisFamille: 2000, envoisMinute: 60, basePourCreer: 300 * MO, basePourGrossir: 420 * MO };
const ENTETES = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS', 'Access-Control-Allow-Headers': 'content-type', 'Access-Control-Max-Age': '86400', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' };
const rep = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { ...ENTETES, 'Content-Type': 'application/json' } });
const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('');
const enc = new TextEncoder(), sha = async t => hex(await crypto.subtle.digest('SHA-256', enc.encode(t)));
const hacher = c => sha('mini-malin:' + String(c ?? '').toUpperCase().replace(/[^A-Z0-9]/g, ''));
const jourDe = t => new Date(t).toISOString().slice(0, 10);

// Lit la demande sans jamais garder plus que la taille permise
async function lire(req) {
  if (+req.headers.get('content-length') > MAX.demande || !req.body) return null;
  const r = req.body.getReader(), l = []; let n = 0;
  for (;;) { const { done, value } = await r.read(); if (done) break; n += value.length; if (n > MAX.demande) { await r.cancel(); return null; } l.push(value); }
  const b = new Uint8Array(n); let i = 0; for (const x of l) { b.set(x, i); i += x.length; }
  try { const o = JSON.parse(new TextDecoder().decode(b)); return o && typeof o === 'object' && !Array.isArray(o) ? o : null; } catch { return null; }
}
// Une connexion est reconnue par une empreinte brouillée avec un secret qui change chaque jour, puis disparaît
const groupes6 = ip => { const [a, b] = ip.toLowerCase().split('::'), g = a ? a.split(':') : [], d = b ? b.split(':') : []; return (b === undefined ? g : [...g, ...Array(Math.max(0, 8 - g.length - d.length)).fill('0'), ...d]).map(x => x.replace(/^0+(?=.)/, '')); };
async function connexion(req, sel) {
  const ip = req.headers.get('cf-connecting-ip') || '?', v6 = ip.includes(':') && !/^::ffff:[\d.]+$/i.test(ip), g = v6 ? groupes6(ip) : null;
  return { qui: await sha(sel + (v6 ? g.slice(0, 4).join(':') + '/64' : ip)), bloc: v6 ? await sha(sel + g.slice(0, 3).join(':') + '/48') : null };
}
async function aujourdhui(db, t) {
  const j = jourDe(t), lis = () => db.prepare('SELECT sel, ecrits FROM jours WHERE jour = ?').bind(j).all(); let r = await lis();
  if (!r.results.length) { await db.prepare('INSERT OR IGNORE INTO jours (jour, sel) VALUES (?, ?)').bind(j, hex(crypto.getRandomValues(new Uint8Array(16)))).run(); r = await lis(); }
  return { j, ...r.results[0], taille: r.meta.size_after || 0 };
}
const valide = (d, s) => !!d && typeof d === 'object' && !Array.isArray(d) && Array.isArray(d.kids) && d.kids.length <= MAX.enfants && (d.gone === undefined || Array.isArray(d.gone)) && enc.encode(s).length <= MAX.donnees;
const nouveauCode = () => { let c = ''; while (c.length < 12) for (const v of crypto.getRandomValues(new Uint8Array(16))) if (v < 248 && c.length < 12) c += ALPHA[v % 31]; return c; };

async function menage(db, t) {
  await db.batch([
    db.prepare('DELETE FROM familles WHERE maj < ? OR (rev = 1 AND maj < ?)').bind(t - 365 * JOUR, t - 7 * JOUR), // un an sans envoi, ou code créé mais jamais utilisé
    db.prepare('DELETE FROM essais WHERE quand < ?').bind(t - JOUR), db.prepare('DELETE FROM jours WHERE jour < ?').bind(jourDe(t - JOUR)), db.prepare('DELETE FROM envois WHERE jour < ?').bind(jourDe(t - JOUR))]);
}

async function creer(db, c, o, t, J) {
  const s = JSON.stringify(o.p_data); if (!valide(o.p_data, s)) return { erreur: 'donnees' };
  if (J.taille > MAX.basePourCreer) return { erreur: 'plein' };
  // une seule instruction : des demandes simultanées ne passent pas sous les limites
  const e = await db.prepare(`INSERT INTO essais (qui, quoi, bloc, quand) SELECT ?1, 'creer', ?2, ?3
    WHERE (SELECT count(*) FROM essais WHERE quoi = 'creer' AND qui = ?1 AND quand > ?4) < ?5
      AND (?2 IS NULL OR (SELECT count(*) FROM essais WHERE quoi = 'creer' AND bloc = ?2 AND quand > ?4) < ?6)
      AND ((SELECT codes FROM jours WHERE jour = ?7) < ?8 OR ((SELECT codes FROM jours WHERE jour = ?7) < ?9 AND NOT EXISTS (SELECT 1 FROM essais WHERE quoi = 'creer' AND qui = ?1 AND quand > ?4)))`)
    .bind(c.qui, c.bloc, t, t - JOUR, MAX.codesParConnexion, MAX.codesParBloc, J.j, MAX.codesParJour, MAX.codesSecours).run();
  if (!e.meta.changes) return { erreur: 'trop' };
  const code = nouveauCode();
  await db.batch([db.prepare('INSERT INTO familles (code_hash, data, octets, maj) VALUES (?, ?, ?, ?)').bind(await hacher(code), s, enc.encode(s).length, t), db.prepare('UPDATE jours SET codes = codes + 1 WHERE jour = ?').bind(J.j)]);
  return { code, rev: 1 };
}
const inconnu = async (db, c, t) => { await db.prepare("INSERT INTO essais (qui, quoi, bloc, quand) VALUES (?, 'rate', NULL, ?)").bind(c.qui, t).run(); return { erreur: 'inconnu' }; };
const famille = (db, h) => db.prepare('SELECT * FROM familles WHERE code_hash = ?').bind(h).first();

async function lecture(db, c, o, t) {
  const f = await famille(db, await hacher(o.p_code)); if (!f) return inconnu(db, c, t);
  return f.rev === o.p_rev ? { rev: f.rev } : { rev: f.rev, data: JSON.parse(f.data) };
}
async function ecriture(db, c, o, t, J) {
  const s = JSON.stringify(o.p_data); if (!valide(o.p_data, s)) return { erreur: 'donnees' };
  const h = await hacher(o.p_code), n = enc.encode(s).length, m = Math.floor(t / 6e4); let f = await famille(db, h);
  if (!f) return inconnu(db, c, t);
  if (f.rev !== o.p_rev) return { rev: f.rev, data: JSON.parse(f.data), conflit: true };
  // une seule connexion ne peut pas épuiser les envois de tout le monde, et une réserve reste pour celles qui ont peu envoyé
  const deja = Object.fromEntries((await db.prepare('SELECT qui, n FROM envois WHERE qui IN (?, ?)').bind(c.qui, c.bloc || c.qui).all()).results.map(x => [x.qui, x.n])), moi = deja[c.qui] || 0, bloc = c.bloc ? deja[c.bloc] || 0 : 0;
  if (moi >= MAX.envoisConnexion || bloc >= MAX.envoisBloc || J.ecrits >= (moi < MAX.envoisReserve ? MAX.envoisSecours : MAX.envoisParJour) || (f.jour === J.j && f.ecrits >= MAX.envoisFamille) || (f.minute === m && f.n_min >= MAX.envoisMinute)) return { erreur: 'trop' };
  if (J.taille > MAX.basePourGrossir && n > f.octets) return { erreur: 'plein' };
  const [{ meta }] = await db.batch([
    db.prepare(`UPDATE familles SET data = ?1, octets = ?2, rev = rev + 1, maj = ?3, ecrits = CASE WHEN jour = ?4 THEN ecrits + 1 ELSE 1 END, jour = ?4, n_min = CASE WHEN minute = ?5 THEN n_min + 1 ELSE 1 END, minute = ?5
      WHERE code_hash = ?6 AND rev = ?7`).bind(s, n, t, J.j, m, h, o.p_rev),
    db.prepare('UPDATE jours SET ecrits = ecrits + 1 WHERE jour = ?').bind(J.j),
    ...[c.qui, c.bloc].filter(Boolean).map(q => db.prepare('INSERT INTO envois (qui, jour, n) VALUES (?, ?, 1) ON CONFLICT (qui) DO UPDATE SET n = n + 1').bind(q, J.j))]);
  if (meta.changes) return { rev: o.p_rev + 1 };
  f = await famille(db, h); // un autre téléphone est passé juste avant
  return !f ? { erreur: 'inconnu' } : { rev: f.rev, data: JSON.parse(f.data), conflit: true };
}
async function suppression(db, c, o, t) {
  const r = await db.prepare('DELETE FROM familles WHERE code_hash = ?').bind(await hacher(o.p_code)).run();
  return r.meta.changes ? { ok: true } : inconnu(db, c, t);
}

const ROUTES = { '/creer': creer, '/lire': lecture, '/ecrire': ecriture, '/supprimer': suppression };
export default {
  async fetch(req, env) {
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: ENTETES });
    if (req.method === 'GET' && new URL(req.url).pathname === '/heure') return rep({ t: Date.now() }); // l'heure, pour la limite de temps : rien n'est lu ni gardé
    const f = ROUTES[new URL(req.url).pathname]; if (!f || req.method !== 'POST') return rep({ erreur: 'adresse' }, 404);
    try {
      const o = await lire(req); if (!o) return rep({ erreur: 'donnees' });
      if (f !== creer && (typeof o.p_code !== 'string' || o.p_code.length > 40)) return rep({ erreur: 'inconnu' });
      o.p_rev = Number.isSafeInteger(o.p_rev) ? o.p_rev : 0;
      const t = Date.now(), J = await aujourdhui(env.DB, t), c = await connexion(req, J.sel);
      if (f !== creer && (await env.DB.prepare("SELECT count(*) AS n FROM essais WHERE quoi = 'rate' AND qui = ? AND quand > ?").bind(c.qui, t - HEURE).first()).n >= MAX.rates) return rep({ erreur: 'trop' });
      return rep(await f(env.DB, c, o, t, J));
    } catch (e) { console.error(JSON.stringify({ ou: new URL(req.url).pathname, quoi: String(e && e.message).slice(0, 200) })); return rep({ erreur: 'panne' }, 503); }
  },
  async scheduled(_e, env) { await menage(env.DB, Date.now()); },
};
