// Сборка server.mjs из src/server.mjs и функций магазинов fn/*.ts. Код функций не меняется.
import { createRequire } from 'node:module'; import path from 'node:path'; import fs from 'node:fs'; import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.dirname(HERE), NM = process.env.NODE_MODULES || path.join(ROOT, 'node_modules'); const { build } = createRequire(NM + '/')('esbuild');
const fn = { name: 'fn', setup(b) {
  b.onResolve({ filter: /^fn:/ }, a => ({ path: a.path.slice(3), namespace: 'fn' }));
  b.onLoad({ filter: /.*/, namespace: 'fn' }, a => {
    let t = fs.readFileSync(`${ROOT}/fn/${a.path}.ts`, 'utf8'); const imp = []; t = t.replace(/^import .*;$/gm, x => { imp.push(x); return ''; }).replace(/^export /gm, '').replace(/import\.meta\.main|\(import\.meta as Any\)\.main/g, 'true');
    // Каждая функция получает свои настройки (Deno) и свой fetch.
    return { contents: `${imp.join('\n')}\nexport function start(Deno: any, fetch: any) {\n${t}\n}`, loader: 'ts', resolveDir: ROOT };
  });
  b.onResolve({ filter: /^npm:/ }, a => { const n = a.path.slice(4).replace(/(?<=.)@[^/]*$/, ''); return n === '@supabase/supabase-js' ? { path: HERE + '/tiny-client.mjs' } : b.resolve(n, { resolveDir: path.dirname(NM), kind: 'import-statement' }); });
} };
const r = await build({ entryPoints: [HERE + '/server.mjs'], bundle: true, platform: 'node', format: 'esm', target: 'node20', outfile: ROOT + '/server.mjs', plugins: [fn], nodePaths: [NM], legalComments: 'none', charset: 'utf8',
  banner: { js: "import { createRequire as __cr } from 'node:module'; const require = __cr(import.meta.url);" } });
console.log('готово', fs.statSync(ROOT + '/server.mjs').size, r.warnings.length);
