/* Progressive enhancement: all content and navigation work without JavaScript. */
(() => {
  'use strict';
  const root = document.documentElement;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
  const toggle = document.querySelector('.motion-toggle');
  const boards = [...document.querySelectorAll('[data-tilt]')];
  const animations = new Map();
  const frames = new Map();
  let paused = false;
  let enabled = false;
  try { paused = localStorage.getItem('karvonboshi-motion') === 'paused'; } catch (_) { /* Private browser mode. */ }

  const resetTilt = (board) => {
    cancelAnimationFrame(frames.get(board));
    frames.delete(board);
    animations.get(board)?.cancel();
    animations.delete(board);
  };
  const syncMotion = () => {
    enabled = !paused && !reducedMotion.matches;
    root.classList.toggle('motion-enabled', enabled);
    root.classList.toggle('motion-paused', !enabled);
    if (!enabled) boards.forEach(resetTilt);
    if (toggle) {
      toggle.hidden = false;
      toggle.disabled = reducedMotion.matches;
      toggle.setAttribute('aria-pressed', String(!enabled));
      toggle.textContent = reducedMotion.matches ? 'Harakat tizim sozlamasida kamaytirilgan' : paused ? 'Animatsiyani yoqish' : 'Animatsiyani o‘chirish';
    }
  };
  toggle?.addEventListener('click', () => {
    paused = !paused;
    try { localStorage.setItem('karvonboshi-motion', paused ? 'paused' : 'enabled'); } catch (_) { /* Preference still works for this page. */ }
    syncMotion();
  });
  reducedMotion.addEventListener('change', syncMotion);
  finePointer.addEventListener('change', () => boards.forEach(resetTilt));
  syncMotion();

  if ('IntersectionObserver' in window) {
    const visibility = new IntersectionObserver((entries) => {
      entries.forEach((entry) => entry.target.classList.toggle('is-visible', entry.isIntersecting));
    }, { threshold: 0.15 });
    document.querySelectorAll('.logistics-scene').forEach((scene) => visibility.observe(scene));
    const reveal = new IntersectionObserver((entries) => {
      entries.forEach(({ target, isIntersecting }) => {
        if (!isIntersecting) return;
        reveal.unobserve(target);
        if (enabled && typeof target.animate === 'function') {
          const animation = target.animate([{ opacity: 0.65, transform: 'translateY(16px)' }, { opacity: 1, transform: 'translateY(0)' }], { duration: 480, easing: 'ease-out' });
          const stop = () => { animation.cancel(); reducedMotion.removeEventListener('change', stop); toggle?.removeEventListener('click', stop); };
          animation.addEventListener('finish', stop, { once: true });
          reducedMotion.addEventListener('change', stop, { once: true });
          toggle?.addEventListener('click', stop, { once: true });
        }
      });
    }, { threshold: 0.1 });
    document.querySelectorAll('.feature-card, .transport-card, .search-strip, .cta-band').forEach((card) => reveal.observe(card));
  }

  document.addEventListener('visibilitychange', () => {
    root.classList.toggle('page-hidden', document.hidden);
    if (document.hidden) boards.forEach(resetTilt);
  });
  boards.forEach((board) => {
    board.addEventListener('pointermove', (event) => {
      if (!enabled || !finePointer.matches || typeof board.animate !== 'function') return;
      cancelAnimationFrame(frames.get(board));
      frames.set(board, requestAnimationFrame(() => {
        if (!enabled || document.hidden) return;
        const rect = board.getBoundingClientRect();
        const x = Math.max(-0.5, Math.min(0.5, (event.clientX - rect.left) / rect.width - 0.5));
        const y = Math.max(-0.5, Math.min(0.5, (event.clientY - rect.top) / rect.height - 0.5));
        const current = getComputedStyle(board).transform;
        animations.get(board)?.cancel();
        animations.set(board, board.animate([{ transform: current === 'none' ? 'perspective(1000px) rotateX(0deg) rotateY(0deg)' : current }, { transform: `perspective(1000px) rotateX(${-y * 7}deg) rotateY(${x * 9}deg)` }], { duration: 220, fill: 'forwards', easing: 'ease-out' }));
      }));
    }, { passive: true });
    board.addEventListener('pointerleave', () => resetTilt(board));
  });

  const menu = document.querySelector('.mobile-menu');
  if (menu) {
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && menu.open) { menu.open = false; menu.querySelector('summary').focus(); }
    });
    document.addEventListener('click', (event) => {
      if (menu.open && !menu.contains(event.target)) menu.open = false;
    });
  }
})();
