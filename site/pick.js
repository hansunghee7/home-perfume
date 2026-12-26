// 집에서 맡아 본 향을 이 기기에 모아 두고, 모을수록 향수를 좁힌다. 첫 화면과 '내 향' 화면이 함께 쓴다
const D = JSON.parse(document.getElementById('data').textContent);
const KEY = 'home-perfume', $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
const has = (a, b) => a.filter(x => b.includes(x));
const last = w => (w.charCodeAt(w.length - 1) - 0xAC00) % 28 > 0;
const eul = w => w + (last(w) ? '을' : '를'), wa = w => w + (last(w) ? '과' : '와');

// 기록: {good: {제품: 날짜}, bad: {제품: 날짜}, week, top}. 저장이 막힌 브라우저에서는 주소 뒤(#)로만 이어진다
let me = { good: {}, bad: {} };
try { me = { ...me, ...JSON.parse(localStorage[KEY] || '{}') }; } catch {}
const today = () => new Date().toLocaleDateString('sv');
const sent = location.hash.slice(1).split(',').filter(i => D.home[i]);
if (sent.length && !Object.keys(me.good).length) sent.forEach(i => me.good[i] = today());
const save = () => { try { localStorage[KEY] = JSON.stringify(me); } catch {} };
const good = () => Object.keys(me.good).filter(i => D.home[i]), bad = () => Object.keys(me.bad).filter(i => D.home[i]);

/** 좋아한 제품 가운데 가장 많은 수와 향이 겹치는 향수만 남긴다. 별로였던 향이 든 향수는 뺀다(다 빠지면 그대로 둔다). */
function narrow(g, b) {
  const liked = g.flatMap(i => D.home[i].scents), no = b.flatMap(i => D.home[i].scents).filter(s => !liked.includes(s));
  const all = Object.keys(D.perfume).map(id => {
    const f = D.perfume[id], met = g.filter(i => has(D.home[i].scents, f.scents).length);
    const both = [...new Set(has(liked, f.scents))];
    return { id, met, both, no: has(no, f.scents).length, score: both.reduce((n, s) => n + D.rare[s], 0) + (g.some(i => D.home[i].pair === id) ? .5 : 0) };
  });
  const most = Math.max(0, ...all.map(x => x.met.length));
  if (!most) return { most, list: [] };
  const top = all.filter(x => x.met.length === most), ok = top.filter(x => !x.no);
  return { most, cut: ok.length && top.length - ok.length, list: (ok.length ? ok : top).sort((x, y) => y.score - x.score) };
}

/** 다음에 맡아 볼 것: 좋다고 하면 향수가 가장 많이 좁혀지는 제품. 더 좁힐 수 없으면 첫째 향수와 향이 겹치는 제품. */
function next(g, b) {
  const now = narrow(g, b);
  return Object.keys(D.home).filter(i => !g.includes(i) && !b.includes(i))
    .map(i => ({ id: i, r: narrow([...g, i], b) }))
    .filter(x => x.r.most > now.most && x.r.list.length < now.list.length)
    .sort((x, y) => x.r.list.length - y.r.list.length)[0] || sure(g, b, now.list[0]);
}
function sure(g, b, t) {
  return t && Object.keys(D.home).filter(i => !g.includes(i) && !b.includes(i))
    .map(id => ({ id, both: has(D.home[id].scents, D.perfume[t.id].scents) })).filter(x => x.both.length)
    .sort((x, y) => y.both.length - x.both.length)[0];
}

function count(g, r) {
  const n = r.list.length, all = Object.keys(D.perfume).length;
  if (!g.length) return '';
  if (!n) return '이 향과 겹치는 향수는 이번 주 답변에 없어요';
  if (g.length === 1) return `향수 ${all}개 중 <b>${n}개</b>와 향이 겹쳐요`;
  if (r.most === 1) return `함께 겹치는 향수는 아직 없어요. 하나 더 골라 보세요`;
  return `향수 ${all}개 중 <b>${n}개</b>로 좁혀졌어요`;
}

const go = $('#go');
if ($('.rows')) {
  // 첫 화면
  const box = [...document.querySelectorAll('.rows input')], show = $('#show'), line = $('#count'), first = line.innerHTML;
  const draw = () => {
    const g = good();
    box.forEach(x => x.checked = g.includes(x.value));
    line.innerHTML = count(g, narrow(g, bad())) || first;
    go.href = g.length > 1 ? 'mine/index.html#' + g.join() : `p/${g[0] || 'downy'}/index.html`;
  };
  if (good().length) $('#again').hidden = false;
  box.forEach(x => x.addEventListener('change', () => {
    if (x.checked) { me.good[x.value] = today(); delete me.bad[x.value]; if (show) show.src = `img/${x.value}.jpg`; } else delete me.good[x.value];
    save(); draw();
  }));
  go.addEventListener('click', x => {
    if (good().length) return;
    x.preventDefault();
    line.innerHTML = '<b>좋아하는 향을 하나 골라 주세요</b>';
    box[0].focus();
  });
  draw();
  addEventListener('pageshow', draw);
} else {
  // 내 향 화면
  const img = i => `../img/${i}.jpg`, src = q => `<span class="from">${esc(q.model)}의 답변 <a href="${D.gr}/q/${q.slug}">GenRank에서 질문 보기</a></span>`;
  const draw = () => {
    const g = good(), b = bad(), r = narrow(g, b), t = r.list[0];
    const day = s => { const [, m, d] = s.split('-').map(Number); return `${m}월 ${d}일`; };
    $('#log').innerHTML = [...g.map(i => [me.good[i], i, '좋아요']), ...b.map(i => [me.bad[i], i, '별로예요'])].sort((p, q) => q[0] < p[0] ? -1 : 1)
      .map(([d, i, say]) => `<li><span>${day(d)}</span><span>${esc(D.home[i].name)}</span><span>${say}</span><button type="button" data-drop="${i}" aria-label="${esc(D.home[i].name)} 기록 지우기">지우기</button></li>`).join('');
    $('#kept').hidden = !g.length && !b.length;
    $('#empty').hidden = !!t; $('#mine').hidden = $('#reason').hidden = !t;
    if (!t) $('#next').hidden = $('#others').hidden = true;
    if (!t) { go.href = '../index.html'; go.target = ''; go.firstChild.data = '좋아하는 향 고르기 '; $('.paid')?.setAttribute('hidden', ''); return; }
    const f = D.perfume[t.id], n = r.list.length;
    $('#liked').innerHTML = g.map(i => `<li><img src="${img(i)}" alt=""><span>${esc(D.home[i].name)}</span></li>`).join('');
    $('#many').innerHTML = `${count(g, r)}${g.length > 1 && r.most > 1 && r.most < g.length ? `. 고른 ${g.length}가지 중 ${r.most}가지와 겹치는 향수예요` : ''}${r.cut ? `. 별로였던 향이 든 ${r.cut}개는 뺐어요` : ''}`;
    $('#photo').src = img('perfume-' + t.id);
    $('#both').textContent = t.both.map(s => D.chip[s] || s).join(', ');
    $('#name').textContent = f.full;
    go.href = f.url; go.target = '_blank'; go.rel = (f.paid ? 'sponsored ' : '') + 'noopener'; go.firstChild.data = '쿠팡에서 찾아보기 ';
    $('.paid') && ($('.paid').hidden = !f.paid);
    $('#why').innerHTML = t.met.map(i => { const h = D.home[i]; return `<dt>${esc(h.name)}</dt><dd><b>${esc(has(h.scents, f.scents).map(s => D.chip[s] || s).join(', '))}</b>${h.quote ? `“${esc(h.quote.text)}”${src(h.quote)}` : ''}</dd>`; }).join('') + `<dt>${esc(f.name)}</dt><dd>“${esc(f.quote.text)}”${src(f.quote)}</dd>`;

    // 새 주 답변으로 첫째 향수가 바뀌었으면 지난번과 나란히 보여 준다
    const old = me.top && D.perfume[me.top.id];
    const moved = old && me.top.week !== D.week && me.top.id !== t.id && me.top.good === g.join();
    $('#moved').hidden = !moved;
    if (moved) $('#moved').textContent = `새 답변이 들어와 바뀌었어요. 지난번 ${old.full}, 이번 주 ${f.full}`;
    else me.top = { id: t.id, week: D.week, good: g.join() };
    save();

    const x = next(g, b);
    $('#next').hidden = !x;
    if (x) {
      const h = D.home[x.id];
      $('#next').dataset.id = x.id;
      $('#next img').src = img(x.id);
      $('#next h3').textContent = h.name;
      $('#next p').innerHTML = x.r ? `이 향도 좋으면 ${n}개에서 <b>${x.r.list.length}개</b>로 좁혀져요` : `${esc(f.name)}에도 있는 ${esc(x.both.map(s => D.chip[s] || s).join(', '))} 향이에요. 사기 전에 한 번 더 맡아 보세요`;
    }
    $('#others').hidden = n < 2;
    $('#others ul').innerHTML = r.list.slice(1, 7).map(y => { const p = D.perfume[y.id]; return `<li><a href="../perfume/${y.id}/index.html"><img src="${img('perfume-' + y.id)}" alt="" loading="lazy"><small>${esc(p.brand)}</small><b>${esc(p.name)}</b><span>${esc(y.both.map(s => D.chip[s] || s).join(', '))}</span></a></li>`; }).join('');
  };
  document.addEventListener('click', x => {
    const say = x.target.dataset.say, drop = x.target.dataset.drop, i = $('#next').dataset.id;
    if (drop) { delete me.good[drop]; delete me.bad[drop]; }
    else if (say) { me[say][i] = today(); }
    else if (x.target.id === 'ics') return plan(i);
    else return;
    save(); history.replaceState(null, '', '#' + good().join()); draw();
    if (say || !good().length) scrollTo({ top: 0, behavior: say ? 'smooth' : 'auto' });
  });
  /** 다가오는 토요일 일정으로 저장한다. 일정에는 다시 여는 주소가 들어 있다. */
  function plan(i) {
    const d = new Date(), h = D.home[i];
    d.setDate(d.getDate() + ((6 - d.getDay() + 7) % 7 || 7));
    const ymd = x => x.toLocaleDateString('sv').replaceAll('-', ''), end = new Date(d); end.setDate(end.getDate() + 1);
    const text = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//home-perfume//ko', 'BEGIN:VEVENT', `UID:${ymd(d)}-${i}@home-perfume`, `DTSTAMP:${new Date().toISOString().replace(/[-:]|\.\d+/g, '')}`,
      `DTSTART;VALUE=DATE:${ymd(d)}`, `DTEND;VALUE=DATE:${ymd(end)}`, `SUMMARY:${h.name} 향 맡아 보기`, `DESCRIPTION:맡아 보고 좋았는지 남기면 향수가 더 좁혀져요 ${location.href.replaceAll(',', '\\,')}`, `URL:${location.href}`, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([text], { type: 'text/calendar' }));
    a.download = 'home-perfume.ics'; a.click();
  }
  draw();
  addEventListener('hashchange', draw);
}
