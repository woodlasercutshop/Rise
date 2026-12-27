// Праздничное оформление. Даты: Республика Казахстан.
import { L, raw } from './ui.js';
export const HOLIDAYS = {
  newyear: { from: '12-15', to: '01-10', wall: '#17483f', floor: '#0e2f29', ink: '#fff7e6', dots: ['#e8b23a', '#d8413a', '#f4eee6', '#4aa3d8'], name: () => L('Новый год', 'Жаңа жыл'), hi: () => L('С Новым годом!', 'Жаңа жылыңызбен!') },
  nauryz: { from: '03-14', to: '03-25', wall: '#8fc5a4', floor: '#4f8f68', ink: '#12301f', dots: ['#e2574c', '#f2c14e', '#ffffff', '#2f7d52'], name: () => L('Наурыз', 'Наурыз'), hi: () => L('С праздником Наурыз!', 'Наурыз мейрамы құтты болсын!') },
  may7: { from: '05-05', to: '05-07', wall: '#4d6b4a', floor: '#2f4530', ink: '#fdf9ec', dots: ['#e8b23a', '#d8413a', '#fdf9ec', '#9db68a'], name: () => L('День защитника Отечества, 7 Мая', 'Отан қорғаушылар күні, 7 Мамыр'), hi: () => L('С Днём защитника Отечества!', 'Отан қорғаушылар күнімен!') },
  may9: { from: '05-08', to: '05-10', wall: '#86241f', floor: '#661c1a', ink: '#fff6ea', dots: ['#f2c14e', '#fff6ea', '#e2574c', '#f2c14e'], name: () => L('День Победы, 9 Мая', 'Жеңіс күні, 9 Мамыр'), hi: () => L('С Днём Победы!', 'Жеңіс күні құтты болсын!') },
  republic: { from: '10-20', to: '10-26', wall: '#14748a', floor: '#0f7185', ink: '#fffbe8', dots: ['#fbd24e', '#ffffff', '#fbd24e', '#bfeaf2'], name: () => L('День Республики', 'Республика күні'), hi: () => L('С Днём Республики!', 'Республика күні құтты болсын!') },
  independence: { from: '12-10', to: '12-17', wall: '#0f5f75', floor: '#0c5a6c', ink: '#fffbe8', dots: ['#fbd24e', '#ffffff', '#7fd3e2', '#fbd24e'], name: () => L('День Независимости', 'Тәуелсіздік күні'), hi: () => L('С Днём Независимости!', 'Тәуелсіздік күні құтты болсын!') }
};
export function current(theme) {
  const h = theme?.holiday || 'auto'; if (h !== 'auto') return HOLIDAYS[h] ? h : '';
  const d = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Almaty', month: '2-digit', day: '2-digit' }).format(new Date()).slice(-5);
  // День Независимости важнее, чем Новый год, пока периоды совпадают.
  return ['independence', 'may7', 'may9', 'republic', 'nauryz', 'newyear'].find(k => { const { from, to } = HOLIDAYS[k]; return from <= to ? d >= from && d <= to : d >= from || d <= to; }) || '';
}
const star = (x, y, r, c) => `<path fill="${c}" d="M${Array.from({ length: 10 }, (_, i) => { const a = Math.PI * (i / 5 - .5), q = i % 2 ? r * .4 : r; return `${(x + q * Math.cos(a)).toFixed(1)} ${(y + q * Math.sin(a)).toFixed(1)}`; }).join('L')}z"/>`;
// Главный баннер: готовые кадры 3D-сцены. Сцена хранится в tools/hero-scene.py.
const shot = (h, v) => `images/hero/${HOLIDAYS[h] ? h : 'base'}-${v}.webp`;
export const heroArt = (h, small) => raw(`<picture class="hero-bg">${small ? '' : `<source media="(min-width:1000px)" srcset="${shot(h, 'wide')}">`}<img src="${shot(h, small ? 'wide' : 'tall')}" alt="" fetchpriority="high"></picture>`);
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
