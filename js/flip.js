// Karteikarten: Karte per Tippen umdrehen, nach dem Umdrehen per Wischen bewerten.
// Die Entscheidungslogik ist DOM-frei, damit sie sich ohne Browser testen lässt (tests/flip.test.js).

export const TAP_SLOP = 10; // px: kleinere Bewegungen zählen noch als Tippen
const MIN_SWIPE = 70; // px: so weit muss mindestens seitlich gewischt werden

/** Ab wie vielen Pixeln seitlich ein Wischen als Bewertung zählt: ein Viertel der Kartenbreite, mindestens 70 px. */
export const swipeThreshold = (width) => Math.max(MIN_SWIPE, Math.round(width * 0.25));

/**
 * Was eine beendete Geste bedeutet.
 * 'good' = nach rechts gewischt, 'bad' = nach links, 'tap' = kaum bewegt,
 * 'none' = zu kurz oder eher senkrecht (dann schnappt die Karte zurück).
 */
export function classifyGesture(dx, dy, width) {
  if (Math.hypot(dx, dy) < TAP_SLOP) return 'tap';
  if (Math.abs(dx) >= swipeThreshold(width) && Math.abs(dx) > Math.abs(dy) * 1.5) return dx > 0 ? 'good' : 'bad';
  return 'none';
}

/** Wie weit die Karte Richtung Bewertung gezogen ist: -1 (nicht gewusst) bis 1 (gewusst). */
export const dragAmount = (dx, width) => Math.max(-1, Math.min(1, dx / swipeThreshold(width)));

const reducedMotion = () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

/**
 * Hängt Tippen und Wischen an den Kartenrahmen `el`.
 * - onTap(): Tippen oder Klick auf die Karte (dreht sie um)
 * - onSwipe(dir): nach einem weiten Wischen nach rechts ('good') oder links ('bad'), nur wenn canSwipe()
 * Elemente mit data-act (z. B. die Lupe auf Bildern) behalten ihren eigenen Klick.
 * Tastatur (Enter, Leertaste, Pfeile) regelt app.js für die ganze Seite.
 */
export function attachFlipCard(el, { canSwipe, onTap, onSwipe }) {
  let start = null; // { x, y, id } der laufenden Berührung
  let dragged = false; // nach einem Wischen kommt kein Umdrehen-Klick

  const setDrag = (dx) => {
    el.style.transform = dx ? `translateX(${dx}px) rotate(${(dx / 18).toFixed(2)}deg)` : '';
    el.style.setProperty('--swipe', dx ? dragAmount(dx, el.offsetWidth || 1).toFixed(3) : '0');
  };

  el.addEventListener('pointerdown', (e) => {
    if (e.button !== 0 || e.target.closest('[data-act]')) return;
    start = { x: e.clientX, y: e.clientY, id: e.pointerId };
    dragged = false;
  });

  el.addEventListener('pointermove', (e) => {
    if (!start || e.pointerId !== start.id) return;
    const dx = e.clientX - start.x;
    if (!dragged && (Math.abs(dx) < TAP_SLOP || !canSwipe())) return;
    if (!dragged) {
      dragged = true;
      el.classList.add('dragging');
      el.setPointerCapture?.(e.pointerId);
    }
    setDrag(dx);
  });

  const end = (e) => {
    if (!start || e.pointerId !== start.id) return;
    const dx = e.clientX - start.x;
    const dy = e.clientY - start.y;
    start = null;
    if (!dragged) return;
    const result = e.type === 'pointerup' ? classifyGesture(dx, dy, el.offsetWidth || 1) : 'none';
    if ((result === 'good' || result === 'bad') && canSwipe()) {
      onSwipe(result);
    } else {
      el.classList.remove('dragging');
      setDrag(0);
    }
  };
  el.addEventListener('pointerup', end);
  el.addEventListener('pointercancel', end);

  el.addEventListener('click', (e) => {
    if (e.target.closest('[data-act]')) return;
    if (dragged) { dragged = false; return; }
    onTap();
  });
}

/**
 * Lässt die Karte nach der Bewertung wegfliegen (rechts = gewusst, links = nicht gewusst,
 * nach unten = unsicher) und ruft danach `done` auf. Ohne Animation, wenn das Gerät
 * „Bewegung reduzieren“ eingestellt hat.
 */
export function flyAway(el, dir, done) {
  if (!el || reducedMotion()) { done(); return; }
  const w = window.innerWidth;
  el.classList.remove('dragging');
  el.classList.add('leaving');
  el.style.transform = dir === 'mid'
    ? 'translateY(35vh) scale(.92)'
    : `translateX(${dir === 'good' ? w : -w}px) rotate(${dir === 'good' ? 18 : -18}deg)`;
  setTimeout(done, 230);
}
