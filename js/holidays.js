// Праздничное оформление. Даты: Республика Казахстан.
import { L, raw } from './ui.js';
export const HOLIDAYS = {
  newyear: { from: '12-15', to: '01-10', wall: '#17483f', floor: '#0e2f29', ink: '#fff7e6', dots: ['#e8b23a', '#d8413a', '#f4eee6', '#4aa3d8'], name: () => L('Новый год', 'Жаңа жыл'), hi: () => L('С Новым годом!', 'Жаңа жылыңызбен!') },
  nauryz: { from: '03-14', to: '03-25', wall: '#8fc5a4', floor: '#4f8f68', ink: '#12301f', dots: ['#e2574c', '#f2c14e', '#ffffff', '#2f7d52'], name: () => L('Наурыз', 'Наурыз'), hi: () => L('С праздником Наурыз!', 'Наурыз мейрамы құтты болсын!') },
  may7: { from: '05-05', to: '05-07', wall: '#4d6b4a', floor: '#2f4530', ink: '#fdf9ec', dots: ['#e8b23a', '#d8413a', '#fdf9ec', '#9db68a'], name: () => L('День защитника Отечества, 7 Мая', 'Отан қорғаушылар күні, 7 Мамыр'), hi: () => L('С Днём защитника Отечества!', 'Отан қорғаушылар күнімен!') },
  may9: { from: '05-08', to: '05-10', wall: '#9b2f2b', floor: '#661c1a', ink: '#fff6ea', dots: ['#f2c14e', '#fff6ea', '#e2574c', '#f2c14e'], name: () => L('День Победы, 9 Мая', 'Жеңіс күні, 9 Мамыр'), hi: () => L('С Днём Победы!', 'Жеңіс күні құтты болсын!') },
  republic: { from: '10-20', to: '10-26', wall: '#1d9fb8', floor: '#0f7185', ink: '#fffbe8', dots: ['#fbd24e', '#ffffff', '#fbd24e', '#bfeaf2'], name: () => L('День Республики', 'Республика күні'), hi: () => L('С Днём Республики!', 'Республика күні құтты болсын!') },
  independence: { from: '12-10', to: '12-17', wall: '#17849c', floor: '#0c5a6c', ink: '#fffbe8', dots: ['#fbd24e', '#ffffff', '#7fd3e2', '#fbd24e'], name: () => L('День Независимости', 'Тәуелсіздік күні'), hi: () => L('С Днём Независимости!', 'Тәуелсіздік күні құтты болсын!') }
};
export function current(theme) {
  const h = theme?.holiday || 'auto'; if (h !== 'auto') return HOLIDAYS[h] ? h : '';
  const d = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Almaty', month: '2-digit', day: '2-digit' }).format(new Date()).slice(-5);
  // День Независимости важнее, чем Новый год, пока периоды совпадают.
  return ['independence', 'may7', 'may9', 'republic', 'nauryz', 'newyear'].find(k => { const { from, to } = HOLIDAYS[k]; return from <= to ? d >= from && d <= to : d >= from || d <= to; }) || '';
}
const sun = (x, y, r, c) => `<g fill="${c}"><circle cx="${x}" cy="${y}" r="${r}"/>${Array.from({ length: 24 }, (_, i) => `<path d="M${x - 2.5} ${y - r - 5}h5l-2.5-${r * .42}z" transform="rotate(${i * 15} ${x} ${y})"/>`).join('')}</g>`;
const star = (x, y, r, c) => `<path fill="${c}" d="M${Array.from({ length: 10 }, (_, i) => { const a = Math.PI * (i / 5 - .5), q = i % 2 ? r * .4 : r; return `${(x + q * Math.cos(a)).toFixed(1)} ${(y + q * Math.sin(a)).toFixed(1)}`; }).join('L')}z"/>`;
const tulip = (x, h, c) => `<path d="M${x} 330V${330 - h}" stroke="#2f7d52" stroke-width="5"/><path d="M${x} 318c-16-4-20-18-20-30 12 4 20 14 20 30zm0-10c14-4 18-16 18-26-10 4-18 12-18 26z" fill="#2f7d52"/><path d="M${x - 15} ${330 - h - 26}c3 6 5 6 7 10 2-6 5-10 8-14 3 4 6 8 8 14 2-4 4-4 7-10 4 20-2 34-15 34s-19-14-15-34z" fill="${c}"/>`;
const carn = (x, h) => `<path d="M${x} 330V${330 - h}" stroke="#4d7a4a" stroke-width="5"/><path d="M${x} 316c-10-8-12-20-10-32M${x} 306c10-8 12-18 10-28" stroke="#4d7a4a" stroke-width="4" fill="none"/><path d="M${x - 18} ${330 - h - 12}l6-10 5 5 7-9 7 9 5-5 6 10-9 18h-18z" fill="#f05a4f"/>`;
const extra = {
  newyear: `<path d="M300 330h16v-22h-16z" fill="#7a4f27"/><path d="M308 96l62 84h-28l46 66h-34l40 64H222l40-64h-34l46-66h-28z" fill="#2f7d52"/>${star(308, 90, 18, '#f2c14e')}<g fill="#e8b23a"><circle cx="292" cy="170" r="7"/><circle cx="330" cy="220" r="7"/><circle cx="272" cy="280" r="7"/></g><g fill="#d8413a"><circle cx="318" cy="160" r="7"/><circle cx="286" cy="226" r="7"/><circle cx="342" cy="284" r="7"/></g><path d="M392 282h54v48h-54z" fill="#d8413a"/><path d="M414 282h10v48h-10zM392 300h54v9h-54z" fill="#f4eee6"/>`,
  nauryz: sun(320, 82, 30, '#f2c14e') + tulip(286, 70, '#e2574c') + tulip(318, 104, '#f2c14e') + tulip(350, 78, '#e2574c') + tulip(664, 90, '#e2574c') + tulip(682, 60, '#f2c14e'),
  may7: star(320, 92, 40, '#e8b23a') + `<path d="M282 190h76v58c0 34-24 50-38 58-14-8-38-24-38-58z" fill="#fdf9ec"/><path d="M294 202h52v45c0 24-15 37-26 44-11-7-26-20-26-44z" fill="#4d6b4a"/>` + star(320, 238, 20, '#e8b23a'),
  may9: star(320, 92, 40, '#f2c14e') + carn(292, 96) + carn(320, 130) + carn(348, 104),
  republic: sun(322, 98, 34, '#fbd24e') + `<g fill="none" stroke="#fbd24e" stroke-width="5"><path d="M286 330c0-40 16-40 16-70s-22-30-22-10 22 14 22-6M358 330c0-40-16-40-16-70s22-30 22-10-22 14-22-6"/></g>`,
  independence: sun(322, 98, 34, '#fbd24e') + `<path d="M282 330V200M282 206h86v52h-86" stroke="#f4eee6" stroke-width="5" fill="#35bcd3"/><circle cx="325" cy="230" r="10" fill="#fbd24e"/><path d="M304 240c10 10 32 10 42 0-8 14-34 14-42 0z" fill="#fbd24e"/>`
};
// Главная иллюстрация: стеллаж, зеркальный шкаф и тумба. Праздник добавляет свои детали.
export const hero = h => raw(`<svg class="hero-art" viewBox="0 0 700 330" aria-hidden="true">
<g fill="#0002"><path d="M262 20h26v310h-26zM640 190h22v118h-22zM586 28h16v124h-16z"/></g><path d="M60 12h204v318H60z" fill="#2c3034"/><path d="M70 22h184v298H70z" fill="#43494e"/>
<g fill="#2c3034"><path d="M70 90h184v9H70zM70 164h184v9H70zM70 238h184v9H70zM152 22h9v68h-9zM118 99h9v65h-9zM194 99h9v65h-9zM152 173h9v65h-9zM118 247h9v73h-9zM194 247h9v73h-9z"/></g>
<g><path d="M80 42h12v48H80zM112 36h9v54h-9z" fill="#f4eee6"/><path d="M94 34h16v56H94z" fill="var(--accent)"/><path d="M136 116h14v48h-14zM166 108h10v56h-10z" fill="#f4eee6"/><path d="M151 110h13v54h-13z" fill="#a8482f"/><path d="M80 188h15v50H80zM110 184h10v54h-10z" fill="#e6bd8a"/><path d="M97 180h11v58H97z" fill="#f4eee6"/><path d="M208 266h13v54h-13z" fill="var(--accent)"/><path d="M223 272h12v48h-12z" fill="#f4eee6"/></g>
<path d="M188 90c-9 0-13-10-10-24h38c3 14-1 24-10 24z" fill="#f4eee6"/><path d="M196 66c-3-16-14-22-20-24 4 12 8 20 20 24zm2 0c0-20 4-28 10-36 4 14 0 26-10 36zm2 0c6-10 14-14 22-14-4 9-12 14-22 14z" fill="#3f6b45"/><path d="M172 238c0-22 8-34 26-34s26 12 26 34z" fill="#a8482f"/>
<path d="M392 28h196v124H392z" fill="#fff"/><path d="M400 36h118v108H400z" fill="#bcd3dc"/><path d="M400 144l70-108h28l-70 108z" fill="#e4eff3"/><path d="M526 36h54v108h-54z" fill="#dfe1e2"/><path d="M526 68h54v6h-54zM526 106h54v6h-54z" fill="#fff"/><path d="M536 48h9v20h-9z" fill="var(--accent)"/><path d="M549 53h11v15h-11z" fill="#a8482f"/><path d="M538 90h26v16h-26z" fill="#e6bd8a"/>
<path d="M400 190h242v112H400z" fill="#f7f5f2"/><path d="M400 190h242v10H400z" fill="#d8d5d0"/><path d="M480 200h3v102h-3zM560 200h3v102h-3z" fill="#c6c2bc"/><g fill="#b98a2f"><path d="M468 216h5v38h-5zM490 216h5v38h-5zM570 216h5v38h-5zM410 302h10l-5 28h-6zM622 302h10l1 28h-6zM516 302h8v28h-8z"/></g><path d="M596 190c-8-18-6-34 4-42 10 8 12 24 4 42z" fill="#2c3034"/>${extra[h] || ''}</svg>`);
// Гирлянда под шапкой.
export const garland = h => { if (!HOLIDAYS[h]) return ''; const c = HOLIDAYS[h].dots;
  const one = (x, i) => h === 'newyear' ? `<rect x="${x - 2}" y="${i % 2 ? 11 : 8}" width="4" height="4" fill="#2c3034"/><ellipse cx="${x}" cy="${i % 2 ? 19 : 16}" rx="4" ry="6" fill="${c[i]}"/>`
    : h === 'nauryz' ? `<path d="M${x} ${i % 2 ? 9 : 6}c8 2 8 12 0 16-8-4-8-14 0-16z" fill="${c[i]}"/>` : h === 'may7' || h === 'may9' ? star(x, i % 2 ? 16 : 13, 8, c[i]) : `<path d="M${x - 9} ${i % 2 ? 8 : 5}h18l-9 16z" fill="${c[i]}"/>`;
  return raw(`<svg class="garland" width="100%" height="28" aria-hidden="true"><defs><pattern id="gar" width="160" height="28" patternUnits="userSpaceOnUse"><path d="M0 4q40 12 80 0t80 0" fill="none" stroke="#2c3034" stroke-width="1.5"/>${[20, 60, 100, 140].map(one).join('')}</pattern></defs><rect width="100%" height="28" fill="url(#gar)"/></svg>`); };
let timer;
export function particles(h, on) {
  clearInterval(timer); document.querySelector('#snow')?.remove();
  if (!on || !HOLIDAYS[h] || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const box = document.createElement('div'); box.id = 'snow'; box.setAttribute('aria-hidden', 'true'); document.body.append(box);
  const add = () => { if (document.hidden || box.childElementCount > 14) return; const e = document.createElement('i'), s = 5 + Math.random() * 7; e.className = 'fl-' + h; e.style.cssText = `left:${Math.random() * 100}%;width:${s}px;height:${s}px;background:${h === 'newyear' ? '#cfe3ee' : HOLIDAYS[h].dots[Math.random() * 4 | 0]};animation-duration:${9 + Math.random() * 8}s`; e.onanimationend = () => e.remove(); box.append(e); };
  timer = setInterval(add, 900);
}
