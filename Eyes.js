(function () {
  // Abbruch 
  if (typeof g === "undefined") throw new Error("Graphics not available");

  // --- CANVAS & GEOMETRY ------------------------------------------------------
  const W = g.getWidth();
  const H = g.getHeight();

  // Augen-Mittelpunkte (links/rechts) und gemeinsame vertikale Mitte
  const EYE_CX_L = W * 0.30;
  const EYE_CX_R = W * 0.70;
  const EYE_CY   = H * 0.50;

  // Augen-Radien (weiße Ellipsen)
  const EYE_RX = W * 0.10;
  const EYE_RY = H * 0.25;

  // Grundgröße der Iris (wird skaliert/gedreht)
  const IRIS_RX_BASE = EYE_RX * 0.25;
  const IRIS_RY_BASE = EYE_RY * 0.25;

  // Timings (zentral statt verstreut)
  const FRAME_MS   = 30;   // Timerauflösung für Animations-Intervalle
  const BLINK_MIN  = 1000; // Mindestwartezeit bis zum nächsten Blinzeln
  const BLINK_RAND = 5000; // Zufallsanteil oben drauf

  // Kurze Hilfen ----------------------------------------------------------------
  const now = () => Date.now();
  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
  const lerp  = (a, b, t) => a + (b - a) * t;

  // --- RUNTIME STATE -----------------------------------------------------------
  // Iris-Offsets relativ zur Mitte jedes Auges
  let irisL = { x: 0, y: 0 };
  let irisR = { x: 0, y: 0 };

  // Darstellungs-/Animationszustand
  let state = {
    scaleX: 1,    // horizontale Skalierung (z.B. Kneifen / Überraschung)
    scaleY: 1,    // vertikale Skalierung
    rot: 0,       // Rotationswinkel der Iris (Grad)
    eOffX: 0,     // gemeinsamer X-Offset (z.B. Wackeln)
    eOffY: 0,     // gemeinsamer Y-Offset (z.B. Hüpfen)
    anim: null,   // aktives Intervall für animate()
    blinkTimer: null,
    resetTimer: null,
    isEmo: false, // gerade läuft eine Emotionssequenz?
  };

  // --- TWEEN/ANIMATION UTILS --------------------------------------------------
  /**
   * Weiche Animation mehrerer Properties in 'to' über 'dur' ms.
   * cb wird einmalig am Ende aufgerufen.
   */
  function animate(to, dur, cb) {
    if (state.anim) clearInterval(state.anim);

    const from = {
      scaleX: state.scaleX,
      scaleY: state.scaleY,
      rot: state.rot,
      eOffX: state.eOffX,
      eOffY: state.eOffY,
    };

    const t0 = now();
    state.anim = setInterval(function () {
      const t = clamp((now() - t0) / dur, 0, 1);
      for (const k in to) state[k] = lerp(from[k], to[k], t);
      render();
      if (t >= 1) {
        clearInterval(state.anim);
        state.anim = null;
        cb && cb();
      }
    }, FRAME_MS);
  }

  // --- BLINKEN -----------------------------------------------------------------
  function scheduleBlink() {
    if (state.blinkTimer) clearTimeout(state.blinkTimer);
    const delay = Math.random() * BLINK_RAND + BLINK_MIN;
    state.blinkTimer = setTimeout(function () {
      // während Emotionen blinzeln wir nicht (wir planen nur neu)
      if (!state.isEmo) blink(scheduleBlink);
      else scheduleBlink();
    }, delay);
  }

  function blink(cb) {
    // kurzer vertikaler „Zuklapp"-Impuls, zurück zur Normalform
    animate({ scaleY: 0.1 }, 100, () => animate({ scaleY: 1 }, 100, cb));
  }

  // --- IRIS-BEWEGUNG ----------------------------------------------------------
  /**
   * Clamped Iris-Offset innerhalb beider (weißer) Augen-Ellipsen.
   * dx/dy = Zielverschiebung relativ zum Augenmittelpunkt
   * ex/ey = Halbachsen der Augen (weiß)
   * rx/ry = Halbachsen der Iris (schwarz)
   */
  function clampIris(dx, dy, ex, ey, rx, ry) {
    const ax = ex - rx;
    const ay = ey - ry;
    if (ax <= 0 || ay <= 0) return { x: 0, y: 0 };
    const val = (dx * dx) / (ax * ax) + (dy * dy) / (ay * ay);
    if (val <= 1) return { x: dx, y: dy };
    const s = 1 / Math.sqrt(val);
    return { x: dx * s, y: dy * s };
  }

  /**
   * Sanftes Folgen der Iriden zum gegebenen Pointer (x,y).
   * Begrenzung so, dass die Iris die Augenfläche nicht verlässt.
   */
  function easeIrisTo(x, y) {
    const dxL = x - EYE_CX_L, dyL = y - EYE_CY;
    const dxR = x - EYE_CX_R, dyR = y - EYE_CY;

    const rx = IRIS_RX_BASE * state.scaleX;
    const ry = IRIS_RY_BASE * state.scaleY;

    const cL = clampIris(dxL, dyL, EYE_RX, EYE_RY, rx, ry);
    const cR = clampIris(dxR, dyR, EYE_RX, EYE_RY, rx, ry);

    // kleiner, schneller Tween (kurz & knackig)
    const STEPS = 6, DT = 16;
    let i = 0;
    const sL = { x: irisL.x, y: irisL.y };
    const sR = { x: irisR.x, y: irisR.y };

    const id = setInterval(function () {
      i++;
      const t = i / STEPS;
      irisL.x = lerp(sL.x, cL.x, t);
      irisL.y = lerp(sL.y, cL.y, t);
      irisR.x = lerp(sR.x, cR.x, t);
      irisR.y = lerp(sR.y, cR.y, t);
      render();
      if (i >= STEPS) clearInterval(id);
    }, DT);
  }

  function resetIrises() {
    const STEPS = 6, DT = 16;
    let i = 0;
    const sL = { x: irisL.x, y: irisL.y };
    const sR = { x: irisR.x, y: irisR.y };
    const id = setInterval(function () {
      i++;
      const t = i / STEPS;
      irisL.x = lerp(sL.x, 0, t);
      irisL.y = lerp(sL.y, 0, t);
      irisR.x = lerp(sR.x, 0, t);
      irisR.y = lerp(sR.y, 0, t);
      render();
      if (i >= STEPS) clearInterval(id);
    }, DT);
  }

  // --- RENDERING ---------------------------------------------------------------
  function drawEye(cx) {
    g.drawEllipse(cx - EYE_RX, EYE_CY - EYE_RY, cx + EYE_RX, EYE_CY + EYE_RY);
  }

  /**
   * Zeichnet & füllt die (ggf. rotierte) Iris.
   * Rotation wird nur bei state.rot != 0 als Polygon gezeichnet
   * (Ellipse + Rotation approximieren).
   */
  function drawIris(cx, ix, iy) {
    const rx = IRIS_RX_BASE * state.scaleX;
    const ry = IRIS_RY_BASE * state.scaleY;

    // Zielposition inkl. globalem Eye-Offset (Wackeln/Hüpfen)
    const x = cx + ix + state.eOffX;
    const y = EYE_CY + iy + state.eOffY;

    // Clamp innerhalb der Augenform
    const c = clampIris(x - cx, y - EYE_CY, EYE_RX, EYE_RY, rx, ry);
    const px = cx + c.x;
    const py = EYE_CY + c.y;

    if (state.rot) {
      // Rotations-Approximierung über Linien-Polygon
      const STEPS = 36;
      const R = (state.rot * Math.PI) / 180;
      const cs = Math.cos(R), sn = Math.sin(R);

      // Wiederverwendung eines Arrays minimiert Allocations
      const flat = [];
      let prevX, prevY;

      for (let i = 0; i < STEPS; i++) {
        const a = (i / STEPS) * 2 * Math.PI;
        const dx = rx * Math.cos(a);
        const dy = ry * Math.sin(a);
        const xr = dx * cs - dy * sn;
        const yr = dx * sn + dy * cs;
        const vx = px + xr;
        const vy = py + yr;
        flat.push(vx, vy);
        if (i) g.drawLine(prevX, prevY, vx, vy);
        prevX = vx;
        prevY = vy;
      }
      g.drawLine(prevX, prevY, flat[0], flat[1]);
      g.fillPoly(flat);
    } else {
      g.fillEllipse(px - rx, py - ry, px + rx, py + ry);
    }
  }

  function render() {
    g.clear();
    g.setColor(0, 0, 0);
    g.fillRect(0, 0, W, H);

    g.setColor(1, 1, 1);
    drawEye(EYE_CX_L);
    drawEye(EYE_CX_R);

    drawIris(EYE_CX_L, irisL.x, irisL.y);
    drawIris(EYE_CX_R, irisR.x, irisR.y);

    if (g.flip) g.flip(); // (Bangle.js) Double-Buffer Swap falls vorhanden
  }

  // --- KLEINE BAUSTEIN-ANIMATIONEN -------------------------------------------
  function bounceY(times, amp, done) {
    let i = 0;
    (function step() {
      if (i++ >= times) {
        animate({ eOffY: 0 }, 80, done);
        return;
      }
      animate({ eOffY: -amp }, 80, () => animate({ eOffY: 0 }, 80, step));
    })();
  }

  function shakeX(times, amp, done) {
    let i = 0;
    (function step() {
      if (i++ >= times) {
        animate({ eOffX: 0 }, 60, done);
        return;
      }
      animate({ eOffX: +amp }, 50, () => animate({ eOffX: -amp }, 50, step));
    })();
  }

  function oscScaleX(repeat, target, half, done) {
    let i = 0;
    (function step() {
      if (i++ >= repeat) {
        animate({ scaleX: 1 }, half, done);
        return;
      }
      animate({ scaleX: target }, half, () => animate({ scaleX: 1 }, half, step));
    })();
  }

  // --- EMOTIONEN (Sequenzen mit start/stop-Wächter) ---------------------------
  function startEmotion(seq) {
    if (state.isEmo) return; // verhindert Überlagerung
    state.isEmo = true;
    seq(function onEnd() {
      state.isEmo = false;
    });
  }

  // Jede Emotion ist eine zusammengesetzte Sequenz aus animate() + Bausteinen
  function joy(cb) {
    animate(
      { scaleY: 0.1, rot: 45 },
      200,
      () => bounceY(3, 10, () => animate({ scaleY: 1, rot: 0 }, 200, cb))
    );
  }

  function sadness(cb) {
    animate(
      { scaleY: 0.1 },
      500,
      () =>
        animate(
          { eOffY: 10 },
          500,
          () =>
            animate(
              { scaleX: 1.5 },
              500,
              () =>
                animate(
                  { scaleX: 1, scaleY: 1 },
                  500,
                  () => animate({ eOffY: 0 }, 500, cb)
                )
            )
        )
    );
  }

  function surprise(cb) {
    animate(
      { scaleX: 1.5, scaleY: 1.5 },
      200,
      () => setTimeout(() => animate({ scaleX: 1, scaleY: 1 }, 300, cb), 500)
    );
  }

  function anger(cb) {
    animate(
      { scaleY: 0.5, rot: -10 },
      200,
      () => shakeX(3, 10, () => animate({ scaleY: 1, rot: 0 }, 200, cb))
    );
  }

  function fear(cb) {
    animate(
      { scaleY: 1.5 },
      200,
      () =>
        animate(
          { eOffY: -10 },
          200,
          () =>
            oscScaleX(5, 0.8, 100, () =>
              animate({ scaleY: 1 }, 200, () => animate({ eOffY: 0 }, 200, cb))
            )
        )
    );
  }

  function disgust(cb) {
    animate(
      { scaleY: 0.3, rot: -5 },
      300,
      () =>
        animate(
          { eOffY: 10 },
          300,
          () =>
            setTimeout(
              () =>
                animate(
                  { scaleY: 1, rot: 0 },
                  300,
                  () => animate({ eOffY: 0 }, 300, cb)
                ),
              500
            )
        )
    );
  }

  function confusion(cb) {
    animate(
      { rot: -20 },
      200,
      () => animate({ rot: 20 }, 200, () => bounceY(3, 10, () => animate({ rot: 0 }, 200, cb)))
    );
  }

  function love(cb) {
    animate(
      { scaleY: 0.5 },
      200,
      () =>
        animate(
          { scaleX: 1.2, scaleY: 0.4 },
          200,
          () => setTimeout(() => animate({ scaleX: 1, scaleY: 1 }, 200, cb), 500)
        )
    );
  }

  function sleepy(cb) {
    animate(
      { scaleY: 0.3 },
      500,
      () =>
        animate(
          { eOffY: 10 },
          500,
          () =>
            setTimeout(
              () =>
                animate(
                  { scaleY: 0.1 },
                  200,
                  () =>
                    animate(
                      { scaleY: 0.3 },
                      200,
                      () => animate({ scaleY: 1 }, 500, () => animate({ eOffY: 0 }, 500, cb))
                    )
                ),
              500
            )
        )
    );
  }

  function excitement(cb) {
    animate(
      { scaleY: 1.2, scaleX: 1.2 },
      200,
      () =>
        bounceY(
          5,
          10,
          () =>
            animate(
              { rot: 360 },
              500,
              () => animate({ scaleY: 1, scaleX: 1 }, 200, () => animate({ rot: 0 }, 100, cb))
            )
        )
    );
  }

  // Emotionen-Dispatch bleibt stabil & leicht erweiterbar
  const EMOTIONS = {
    joy,
    sadness,
    surprise,
    anger,
    fear,
    disgust,
    confusion,
    love,
    sleepy,
    excitement,
  };

  function runEmotion(name) {
    const fn = EMOTIONS[name];
    if (!fn) return;
    startEmotion(fn);
  }

  // --- EINGABE: Pointer/Drag folgt den Iriden --------------------------------
  function pointerMoveTo(x, y) {
    easeIrisTo(x, y);
    if (state.resetTimer) clearTimeout(state.resetTimer);
    state.resetTimer = setTimeout(resetIrises, 800);
  }

  // Bangle-spezifische Drag-Ereignisse unterstützen (falls vorhanden)
  if (global.Bangle && Bangle.on) {
    Bangle.on("drag", (e) => {
      if (e && e.hasOwnProperty("x")) pointerMoveTo(e.x, e.y);
    });
  }

  // --- BUTTON: Emotionen zyklisch durchschalten -------------------------------
  const BTN_ANY = typeof BTN1 !== "undefined" ? BTN1 : BTN;
  const emoList = Object.keys(EMOTIONS);
  let emoIdx = 0;

  setWatch(
    function () {
      runEmotion(emoList[emoIdx]);
      emoIdx = (emoIdx + 1) % emoList.length;
    },
    BTN_ANY,
    { repeat: true, edge: "rising", debounce: 30 }
  );

  // --- BOOTSTRAP ---------------------------------------------------------------
  render();
  scheduleBlink();
})();
