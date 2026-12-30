// Связь с сервером магазина. Без адреса работает демо-режим: та же база внутри браузера.
import { store } from './ui.js';
const C = window.RISE || {};
export const demo = !(C.api || C.url && C.key);
// api: домашний сервер (server/src/home.mjs). url и key: прежний сервер Supabase, до переключения.
const own = !!C.api, base = (C.api || C.url || '').trim().replace(/\/+$/, '');
export const session = { token: store.get('token'), user: store.get('user') };
export const device = store.get('device') || (() => { const d = [...crypto.getRandomValues(new Uint8Array(32))].map(b => b.toString(16).padStart(2, '0')).join(''); store.set('device', d); return d; })();
export function setSession(s) { session.token = s?.token || null; session.user = s?.user || null; store.set('token', session.token); store.set('user', session.user); }
export const isStaff = () => ['seller', 'developer'].includes(session.user?.role);
export const isDev = () => session.user?.role === 'developer';

let db;
async function demoDb() {
  return db ||= (async () => {
    const [{ PGlite }, { pgcrypto }, schema, seed] = await Promise.all([import('../demo/pglite/index.js'), import('../demo/pglite/contrib/pgcrypto.js'),
      fetch('db/01_schema.sql').then(r => r.text()), fetch('db/02_seed.sql').then(r => r.text())]);
    let d; try { d = await PGlite.create({ dataDir: 'idb://rise-demo', relaxedDurability: true, extensions: { pgcrypto } }); } catch { d = await PGlite.create({ extensions: { pgcrypto } }); }
    if (!(await d.query(`select to_regclass('rise.kaspi') r`)).rows[0].r) {
      await d.exec(schema); await d.exec(seed);
      await d.exec(`select rise.set_password('77474331454', 'demo-rise-1'), rise.set_password('77081241853', 'demo-rise-2')`);
    }
    return d;
  })();
}
// Изменения данных создают уведомления. Поэтому после них приложение просит сервер отправить уведомления.
const PUSHES = /^(login|register|order_|review_add|broadcast|chat_(send|call|reply))/;
export async function api(a, p = {}) {
  let r;
  if (demo) r = (await (await demoDb()).query('select public.api($1, $2, $3::jsonb) r', [a, session.token, JSON.stringify(p)])).rows[0].r;
  else {
    let q; try { q = await fetch(base + (own ? '/api' : '/rest/v1/rpc/api'), { method: 'POST', headers: { ...(own ? {} : { apikey: C.key }), 'Content-Type': 'application/json' }, body: JSON.stringify({ a, t: session.token, p }) }); } catch { throw 'net'; }
    if (!q.ok) { console.error(a, q.status, await q.text()); throw 'server'; }
    r = await q.json();
  }
  if (r?.error) { if (r.error === 'auth' && session.token) { setSession(null); dispatchEvent(new Event('rise-logout')); } throw r.error; }
  if (!demo && PUSHES.test(a)) fn('flush').catch(() => {});
  return r;
}
export async function fn(action, p = {}) {
  if (demo) { if (action === 'upload') return { url: `data:${p.type};base64,${p.data}` }; if (action === 'sign') return { url: p.path }; throw 'demo'; }
  let q; try { q = await fetch(base + (own ? '/fn' : '/functions/v1/rise'), { method: 'POST', headers: { ...(own ? {} : { apikey: C.key }), 'Content-Type': 'application/json' }, body: JSON.stringify({ action, token: session.token, ...p }) }); } catch { throw 'net'; }
  const r = await q.json().catch(() => ({ error: 'server' })); if (r.error) throw r.error; if (!q.ok) throw 'server'; return r;
}
export const feedUrl = token => demo ? '' : `${base}/${own ? 'kaspi' : 'functions/v1/rise-kaspi'}/${token}.xml`;
export const upload = (s, priv) => fn('upload', { type: s.type, data: s.data, private: !!priv }).then(r => r.url);
