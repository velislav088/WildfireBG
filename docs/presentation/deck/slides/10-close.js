// SPDX-License-Identifier: GPL-3.0-or-later
// Slide 10, the close (T-091): the opening fire burns out to a scar; then thanks, the project in four
// numbers, the QR code to the repository and the licence.
Deck.slide({
  id: 'close',
  builds: 2,
  mount(el, ctx) {
    const { lib, data, meta, copy } = ctx;
    const t = copy.text;
    el.insertAdjacentHTML(
      'beforeend',
      `<div class="k-glass close-panel" data-beat="1">
         <p class="k-eyebrow c-kick"></p>
         <h1 class="hero"></h1>
         <div class="close-nums">
           ${[1, 2, 3, 4].map((i) => `<div><b class="number cn${i}"></b><span class="caption cl${i}"></span></div>`).join('')}
         </div>
         <div class="qr-row">
           <div class="qr" aria-hidden="true"></div>
           <div>
             <p class="lead url"></p>
             <p class="caption licence"></p>
           </div>
         </div>
       </div>`,
    );
    const q = (s) => el.querySelector(s);
    q('.hero').textContent = copy.title;
    q('.c-kick').textContent = t.kicker;
    q('.url').textContent = t.url;
    q('.licence').textContent = t.licence;
    for (const i of [1, 2, 3, 4]) {
      q(`.cn${i}`).textContent = t[`n${i}`];
      q(`.cl${i}`).textContent = t[`l${i}`];
    }
    const qr = document.getElementById('asset:qr-github');
    if (qr) q('.qr').append(qr.content.cloneNode(true));

    const arrival = data['member_0.i16'];
    const framed = lib.mapview.fit(lib.mapview.bounds(arrival), { x: 72, y: 72, w: 900, h: 936 }, 40);
    const mv = lib.mapview.create(el, framed);
    const fire = lib.mapview.fire(arrival);
    const mark = lib.mapview.marker(meta.ignition);
    mv.layers = [fire.layer, mark.layer];

    function frame() {
      fire.t = fire.end;
      mark.alpha = 0;
      mv.terrainAlpha = 1;
      mv.draw();
    }

    return {
      show(build, { instant }) {
        Deck.beats(el, build);
        if (instant || build > 0) return frame();
        fire.t = fire.end * 0.5;
        mark.alpha = 1;
        mv.draw();
        lib.anim.timeline([
          () => fire.run(mv, 110),
          () => lib.anim.tween({ ms: 600, onUpdate: (k) => { mark.alpha = 1 - k; mv.draw(); } }),
        ]);
      },
      leave() {},
      onTheme() {
        mv.draw();
      },
    };
  },
});
