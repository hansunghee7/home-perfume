// 화면이 뜻대로 안 될 때 알려 준다: 사진 실패, 인터넷 끊김, 느린 이동, 자료가 지난주에 머물 때
{
const bar = document.querySelector('.status');
const say = t => { bar.textContent = t; bar.hidden = !t; };

const lost = img => {
  if (img.dataset.lost) return;
  img.dataset.lost = 1;
  const p = document.createElement('p');
  p.className = 'nophoto';
  p.textContent = '사진을 불러오지 못했어요';
  img.after(p);
  img.hidden = true;
};
document.addEventListener('error', x => x.target.tagName === 'IMG' && lost(x.target), true);
document.querySelectorAll('img').forEach(i => i.complete && !i.naturalWidth && i.loading !== 'lazy' && lost(i));

// 새 답변은 측정 주가 시작된 뒤 열흘 안팎에 들어온다. 그보다 늦으면 지금 보는 자료가 언제 것인지 먼저 알린다
const week = document.body.dataset.week, days = (Date.now() - new Date(week + 'T00:00:00+09:00')) / 864e5;
const [y, m, d] = week.split('-').map(Number);
const old = days > 12 || 'stuck' in document.body.dataset ? `GenRank에서 새 답변을 아직 받지 못했어요. ${y}년 ${m}월 ${d}일 주 자료를 보여 드려요` : '';
const off = '인터넷 연결이 끊겼어요. 연결되면 사진을 다시 불러와요';
const now = () => say(navigator.onLine ? old : off);
addEventListener('offline', now);
addEventListener('online', () => {
  now();
  document.querySelectorAll('img[data-lost]').forEach(i => {  // 연결되면 못 불러온 사진을 다시 받는다
    i.nextElementSibling.remove();
    delete i.dataset.lost;
    i.hidden = false;
    i.src = i.src;
  });
});
now();

let slow;
document.addEventListener('click', x => {
  const a = x.target.closest('a[href]');
  if (!a || a.getAttribute('href')[0] === '#') return;
  if (!navigator.onLine) { x.preventDefault(); say(off); return; }
  if (a.target !== '_blank') slow = setTimeout(() => say('화면을 여는 중이에요. 잠시만 기다려 주세요'), 1000);
});
addEventListener('pageshow', () => { clearTimeout(slow); now(); });
}
