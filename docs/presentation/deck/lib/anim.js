// SPDX-License-Identifier: GPL-3.0-or-later
// Tweens, waits, loops and timelines for the motion deck (T-091). Everything that runs is counted,
// so the runtime can cancel it all on navigation and the walk can tell when a slide has settled.
// A tween or wait resolves true when it finishes and false when it is cancelled. Under reduced
// motion a tween jumps to its end value and a wait ends at once.
(function (root) {
  'use strict';

  const running = new Set();
  let generation = 0; // cancelAll moves it on; a timeline started before stops at its next step
  const raf =
    typeof root.requestAnimationFrame === 'function'
      ? (cb) => root.requestAnimationFrame(cb)
      : (cb) => setTimeout(() => cb(performance.now()), 16);

  const reduced = () => !!(root.Deck && root.Deck.reduced);

  const ease = {
    linear: (t) => t,
    out: (t) => 1 - Math.pow(1 - t, 3),
    inOut: (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
  };

  // fn(elapsedMs) runs every frame until it returns false or the loop is stopped.
  function loop(fn) {
    const item = { stopped: false, stop() { this.stopped = true; running.delete(this); } };
    running.add(item);
    let start = null;
    const tick = (now) => {
      if (item.stopped) return;
      if (start === null) start = now;
      if (fn(now - start) === false) return item.stop();
      raf(tick);
    };
    raf(tick);
    return item;
  }

  function tween({ from = 0, to = 1, ms = 600, ease: e = ease.out, onUpdate = () => {} }) {
    if (reduced() || ms <= 0) {
      onUpdate(to);
      return Promise.resolve(true);
    }
    return new Promise((resolve) => {
      const item = loop((t) => {
        const k = Math.min(1, t / ms);
        onUpdate(from + (to - from) * e(k));
        if (k >= 1) {
          resolve(true);
          return false;
        }
        return true;
      });
      const stop = item.stop.bind(item);
      item.stop = () => {
        stop();
        resolve(false);
      };
    });
  }

  function wait(ms) {
    return tween({ from: 0, to: 1, ms, ease: ease.linear });
  }

  // Runs steps in order; each returns a promise of true (go on) or false (stop).
  function timeline(steps) {
    let cancelled = false;
    const born = generation;
    const stale = () => cancelled || generation !== born;
    const done = (async () => {
      for (const step of steps) {
        if (stale()) return false;
        const ok = await step();
        if (ok === false || stale()) return false;
      }
      return true;
    })();
    return { done, cancel() { cancelled = true; } };
  }

  function cancelAll() {
    generation++;
    for (const item of Array.from(running)) item.stop();
  }

  function active() {
    return running.size;
  }

  const anim = { ease, loop, tween, wait, timeline, cancelAll, active };
  root.Deck = root.Deck || {};
  root.Deck.lib = root.Deck.lib || {};
  root.Deck.lib.anim = anim;
  if (typeof module !== 'undefined') module.exports = anim;
})(globalThis);
