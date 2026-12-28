// Каталог Rise из прайс-листа Kaspi. В файле Kaspi есть SKU, название, бренд, цена и остаток.
// Размер, цвет и материал Rise берёт из названия. Фото и полного описания в файле нет.
import { L, F, html, raw, $, money, toast, modal, pick } from './ui.js';
import { icon } from './icons.js';
import { api } from './api.js';
import { acts, forms, render, run, loadCatalog } from './state.js';
import { parseKaspi } from './kaspi.js';

// Вид мебели: [поиск в названии, название РУС, название ҚАЗ, раздел]. Точный вид стоит раньше общего вида.
const KINDS = [
  [/детский распашной шкаф/i, 'Детский распашной шкаф', 'Балаларға арналған ашылмалы шкаф', 'wardrobes'], [/распашной шкаф/i, 'Распашной шкаф', 'Ашылмалы шкаф', 'wardrobes'],
  [/шкаф зеркальный навесной,? универсальный/i, 'Шкаф зеркальный навесной универсальный', 'Әмбебап аспалы айналы шкаф', 'mirror-cabinets'], [/шкаф зеркальный навесной/i, 'Шкаф зеркальный навесной', 'Аспалы айналы шкаф', 'mirror-cabinets'],
  [/шкаф зеркальный напольный/i, 'Шкаф зеркальный напольный', 'Еденге қоятын айналы шкаф', 'mirror-cabinets'], [/шкаф зеркальный/i, 'Шкаф зеркальный', 'Айналы шкаф', 'mirror-cabinets'],
  [/шкаф для обуви/i, 'Шкаф для обуви', 'Аяқкиім шкафы', 'shoe-storage'], [/тумба для обуви/i, 'Тумба для обуви', 'Аяқкиім тумбасы', 'shoe-storage'], [/обувница/i, 'Обувница', 'Аяқкиім сөресі', 'shoe-storage'],
  [/шкаф для документов/i, 'Шкаф для документов', 'Құжат шкафы', 'wardrobes'], [/шкаф-пенал навесной/i, 'Шкаф-пенал навесной', 'Аспалы шкаф-пенал', 'wardrobes'], [/шкаф-пенал/i, 'Шкаф-пенал', 'Шкаф-пенал', 'wardrobes'],
  [/шкаф навесной/i, 'Шкаф навесной', 'Аспалы шкаф', 'wardrobes'], [/шкаф/i, 'Шкаф', 'Шкаф', 'wardrobes'],
  [/стеллаж напольный/i, 'Стеллаж напольный', 'Еденге қоятын стеллаж', 'shelving'], [/стеллаж/i, 'Стеллаж', 'Стеллаж', 'shelving'],
  [/тв-тумба навесная/i, 'ТВ-тумба навесная', 'Аспалы ТД-тумба', 'tv-stands'], [/тв-тумба напольная/i, 'ТВ-тумба напольная', 'Еденге қоятын ТД-тумба', 'tv-stands'], [/тв-тумба/i, 'ТВ-тумба', 'ТД-тумба', 'tv-stands'],
  [/тумба при ?кроватная/i, 'Тумба прикроватная', 'Төсек жанындағы тумба', 'nightstands'], [/тумба/i, 'Тумба', 'Тумба', 'nightstands'], [/комод/i, 'Комод', 'Комод', 'nightstands'],
  [/стол компьютерный с надстройкой/i, 'Стол компьютерный с надстройкой', 'Қондырмасы бар компьютер үстелі', 'tables'], [/стол компьютерный/i, 'Стол компьютерный', 'Компьютер үстелі', 'tables'], [/стол письменный/i, 'Стол письменный', 'Жазу үстелі', 'tables'],
  [/комплект/i, 'Комплект', 'Жиынтық', 'tables'], [/табурет/i, 'Табурет', 'Табурет', 'tables'], [/(?<![а-яё])стол(?![а-яё])/i, 'Стол', 'Үстел', 'tables'],
  [/диван/i, 'Диван', 'Диван', 'sofas'], [/кресло/i, 'Кресло', 'Кресло', 'sofas'], [/кровать/i, 'Кровать', 'Төсек', 'beds']
];
const COLORS = { белый: 'ақ', черный: 'қара', серый: 'сұр', коричневый: 'қоңыр', бежевый: 'сарғыш', графит: 'графит', антрацит: 'антрацит', капучино: 'капучино', золотой: 'алтын түсті', серебристый: 'күміс түсті', синий: 'көк', голубой: 'көгілдір', зеленый: 'жасыл', красный: 'қызыл', розовый: 'қызғылт', желтый: 'сары', оранжевый: 'қызғылт сары', фиолетовый: 'күлгін', бордовый: 'қошқыл қызыл', кремовый: 'кілегей түсті', венге: 'венге', прозрачный: 'мөлдір' };
const MATERIALS = [['ЛДСП'], ['ЛМДФ'], ['МДФ'], ['ДСП'], ['фанера'], ['массив дерева', 'тұтас ағаш']];
// Kaspi пишет часть брендов латиницей.
const BRANDS = { 'stolica-mebeli': 'Столица мебели', 'vasa-mebel-': 'Ваша Мебель', 'pekarna-mebeli': 'Пекарня Мебели', imperiamebeli: 'Империя мебели', borovici: 'БОРОВИЧИ' };
const color = s => { const c = s.trim().toLowerCase().replace(/ё/g, 'е').replace(/^(темно|светло)[\s-]+/, '$1-'), m = /^(темно|светло)-(.+)$/.exec(c), base = COLORS[m ? m[2] : c]; return base && { ru: c, kk: m ? `${m[1] === 'темно' ? 'қою' : 'ашық'} ${base}` : base }; };
const brandOf = (b, model) => {
  b = (b || '').trim(); if (!b || /^без бренда$/i.test(b)) return ''; if (BRANDS[b.toLowerCase()]) return BRANDS[b.toLowerCase()];
  const at = model.toLowerCase().indexOf(b.toLowerCase()), v = at < 0 ? b : model.slice(at, at + b.length); return v[0].toUpperCase() + v.slice(1);
};

// Строка файла Kaspi -> поля товара Rise.
export function describe(it) {
  const model = it.model.replace(/\s+/g, ' ').trim(), n = '(\\d+(?:[.,]\\d{1,2}(?!\\d))?)', m = new RegExp(`${n}\\s*[xх×*]\\s*${n}(?:\\s*[xх×*]\\s*${n})?\\s*см`, 'i').exec(model);
  const size = m ? m.slice(1, 4).filter(Boolean).map(v => v.replace('.', ',')).join(' × ') : '', colors = (m ? model.slice(m.index + m[0].length) : '').split(',').map(s => color(s.replace(/\d+ *шт\.?/i, ''))).filter(Boolean);
  const kind = KINDS.find(([r]) => r.test(model)), mat = MATERIALS.find(([x]) => new RegExp(`(?<![а-яё])${x}(?![а-яё])`, 'i').test(model));
  let rest = m ? model.slice(0, m.index) : model;
  if (kind) { const all = new RegExp(kind[0].source, 'ig'); rest = rest.replace(all, ' '); if (kind[1] === 'Тумба прикроватная') rest = rest.replace(/тумба/ig, ' '); }
  // Длинный номер в названии повторяет код Kaspi. Покупателю он не нужен.
  rest = rest.replace(/["«»]/g, ' ').replace(/(^|[\s,])\d{6,}\S*/g, '$1').replace(/материал\s+\S+/i, ' ').replace(/(\S) -(\S)/g, '$1-$2').replace(/\s+/g, ' ').replace(/\s+,/g, ',').replace(/^[\s,]+|[\s,]+$/g, '');
  const name = l => ((kind ? kind[l] + ' ' : '') + rest).trim() || model, title_ru = name(1), title_kk = name(2), brand = brandOf(it.brand, model);
  const color_ru = colors.map(c => c.ru).join(', '), color_kk = colors.map(c => c.kk).join(', '), mkk = mat && (mat[1] || mat[0]), specs = [];
  const spec = (k_ru, k_kk, v_ru, v_kk = v_ru) => v_ru && specs.push({ k_ru, k_kk, v_ru, v_kk });
  spec('Размер, см', 'Өлшемі, см', size); spec('Цвет', 'Түсі', color_ru, color_kk); spec('Материал', 'Материал', mat?.[0], mkk); spec('Бренд', 'Бренд', brand);
  const text = (a, l) => a.filter(x => x[1]).map(([k, v]) => k ? `${k}: ${v}.` : `${v}.`).join(' ') + l;
  return { category: kind?.[3] || 'furniture', title_ru, title_kk, size, color_ru, color_kk, brand, specs,
    desc_ru: text([['', title_ru], ['Размер', size && size + ' см'], ['Цвет', color_ru], ['Материал', mat?.[0]]], ' Проверьте размер места до заказа.'),
    desc_kk: text([['', title_kk], ['Өлшемі', size && size + ' см'], ['Түсі', color_kk], ['Материал', mkk]], ' Тапсырыс алдында орынды өлшеңіз.') };
}
// Остаток в файле: число, yes или no. Слово yes не сообщает количество.
export const stockOf = stores => { const a = Object.values(stores).map(v => v.trim().toLowerCase()); return a.includes('yes') ? null : a.reduce((s, v) => s + (/^\d+$/.test(v) ? +v : 0), 0); };

// Сравнение файла и каталога. SKU сравнивается как текст: 045475905 и 45475905 являются разными товарами.
export function plan(items, products, cats) {
  const by = new Map(products.filter(p => p.sku).map(p => [p.sku, p])), ids = new Set(products.map(p => p.id)), now = new Set(items.map(i => i.sku)), add = [], old = [], twins = new Map();
  let sort = Math.max(0, ...products.map(p => p.sort || 0));
  for (const it of items) {
    const p = by.get(it.sku), stock = stockOf(it.stores), k = it.model.toLowerCase().replace(/\s/g, '') + '|' + it.price; twins.set(k, [...(twins.get(k) || []), it.sku]);
    if (p) { old.push({ p, price: it.price, stock }); continue; }
    const d = describe(it), id = it.sku.replace(/[^\w]|_/g, '-'); if (!cats.some(c => c.id === d.category)) d.category = 'furniture';
    add.push({ ...(ids.has(id) ? {} : { id }), ...d, sku: it.sku, price: it.price, stock, photos: [], active: true, made_to_order: false, holiday: false, rating: null, sort: ++sort });
  }
  return { add, old, price: old.filter(x => x.p.price !== x.price), hidden: old.filter(x => !x.p.active), gone: products.filter(p => p.active && !now.has(p.sku)), twins: [...twins.values()].filter(a => a.length > 1) };
}

// ---------- Экран ----------
let P = null;
const list = (t, a, row, open) => a.length ? html`<details ${raw(open ? 'open' : '')}><summary>${t} (${a.length})</summary><ul>${a.map(x => html`<li>${row(x)}</li>`)}</ul></details>` : '';
const box = (name, text) => html`<label class="ck"><input type="checkbox" name="${name}" value="1">${text}</label>`;
export async function syncGoods(items) {
  const a = await api('admin'); P = plan(items, a.products, a.categories); const same = P.old.length - P.price.length, x = p => html`${F(p, 'title')}. <span class="sub">${[p.size, F(p, 'color'), p.sku].filter(Boolean).join('. ')}</span>`;
  modal(L('Каталог из файла Kaspi', 'Kaspi файлынан каталог'), html`<form data-f="kGoods"><p>${L('Товаров в файле: {n}. Без изменения цены: {s}.', 'Файлдағы тауар: {n}. Бағасы өзгермейді: {s}.', { n: items.length, s: same })}</p>
  ${list(L('Новые товары', 'Жаңа тауарлар'), P.add, p => html`${x(p)} <b>${money(p.price)}</b>`)}${list(L('Новая цена', 'Жаңа баға'), P.price, c => html`${x(c.p)} <s>${money(c.p.price)}</s> <b>${money(c.price)}</b>`, true)}
  ${list(L('Одинаковые товары с разными SKU', 'SKU нөмірі әртүрлі бірдей тауарлар'), P.twins, t => t.join(', '))}${list(L('Нет в файле Kaspi', 'Kaspi файлында жоқ'), P.gone, x, true)}${list(L('Скрытые товары из файла', 'Файлдағы жасырын тауарлар'), P.hidden, h => x(h.p))}
  ${P.gone.length ? box('hide', L('Скрыть товары, которых нет в файле', 'Файлда жоқ тауарларды жасыру')) : ''}${P.hidden.length ? box('show', L('Показать скрытые товары из файла', 'Файлдағы жасырын тауарларды көрсету')) : ''}${P.old.length ? box('stock', L('Заменить остатки в Rise остатками из файла', 'Rise қалдықтарын файлдағы қалдықтармен ауыстыру')) : ''}
  <p class="sub">${L('Rise не меняет названия, описания и фото старых товаров. Файл Kaspi не содержит фото. Добавьте фото новых товаров в разделе «Товары».', 'Rise ескі тауарлардың атауын, сипаттамасын және фотосын өзгертпейді. Kaspi файлында фото жоқ. Жаңа тауарлардың фотосын «Тауарлар» бөлімінде қосыңыз.')}</p>
  <div class="btns"><button class="b">${L('Обновить каталог', 'Каталогты жаңарту')}</button></div><p id="kgo" class="sub" role="status"></p></form>`);
}
forms.kGoods = (d, f, b) => run(b, async () => {
  const jobs = [...P.add]; let done = 0;
  for (const { p, price, stock } of P.old) { const q = { ...p, price, ...(d.stock ? { stock } : {}), ...(d.show ? { active: true } : {}) }; if (['price', 'stock', 'active'].some(k => q[k] !== p[k])) jobs.push(q); }
  if (d.hide) jobs.push(...P.gone.map(p => ({ ...p, active: false })));
  // Повторный запуск не создаёт копии: Rise находит сохранённые товары по SKU.
  try { for (const product of jobs) { await api('product_save', { product }); $('#kgo', f).textContent = L('Сохранено: {n} из {m}.', 'Сақталды: {n} / {m}.', { n: ++done, m: jobs.length }); } }
  catch (e) { $('#kgo', f).textContent = L('Сохранено: {n} из {m}. Загрузите файл ещё раз.', 'Сақталды: {n} / {m}. Файлды қайта жүктеңіз.', { n: done, m: jobs.length }); b.hidden = true; if (done) await loadCatalog(); throw e; }
  await loadCatalog(); f.closest('dialog').close(); render(true); toast(L('Каталог обновлён. Изменено товаров: {n}', 'Каталог жаңарды. Өзгерген тауар: {n}', { n: done }));
});
export async function readKaspi(f) {
  const { readXlsx } = await import('./xlsx.js'); let sheets = {}; try { sheets = await readXlsx(f); } catch { /* файл не читается: ниже покажем ошибку */ }
  const { items, errors } = parseKaspi(sheets); if (errors.length) { toast(errors.slice(0, 3).join(' '), true); return null; } return items;
}
acts.kGoods = async el => { const [f] = await pick(false, '.xlsx'); if (f) await run(el, async () => { const items = await readKaspi(f); if (items) await syncGoods(items); }); };
export const goodsButton = () => html`<button class="b ghost" data-a="kGoods">${icon('upload')}${L('Загрузить из файла Kaspi', 'Kaspi файлынан жүктеу')}</button>`;
