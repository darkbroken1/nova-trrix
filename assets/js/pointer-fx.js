/* Novatrix — ambient pointer effect: twinkling stars + a glowing orb that follows the mouse or touch.
   Decorative canvas only (no text); skipped when the visitor prefers reduced motion. */
(function () {
  'use strict';

  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var test = document.createElement('canvas');
  if (reduceMotion || !test.getContext || !test.getContext('2d')) return;

  var canvas = document.createElement('canvas');
  canvas.className = 'fx-canvas';
  canvas.setAttribute('aria-hidden', 'true');
  document.body.insertBefore(canvas, document.body.firstChild);
  var ctx = canvas.getContext('2d');
  if (!ctx) { canvas.parentNode.removeChild(canvas); return; }

  /* Phones / tablets (no hover) and weaker or data-saving devices get a lighter version:
     fewer stars, ~30 fps, and the orb only shows while a finger is on the screen. */
  var touchOnly = !!(window.matchMedia && window.matchMedia('(hover: none)').matches);
  var conn = navigator.connection || {};
  var lowPower = touchOnly || conn.saveData === true || (navigator.hardwareConcurrency > 0 && navigator.hardwareConcurrency <= 4);
  var FRAME_MS = lowPower ? 33 : 0;
  var MAX_STARS = lowPower ? 70 : 120;
  /* How visible the orb is when nobody is pointing: dim on desktop so it doesn't sit on top of headlines,
     hidden on touch screens. */
  var IDLE_STRENGTH = touchOnly ? 0 : 0.42;
  var running = false;

  var W = 0, H = 0, dpr = 1;
  var stars = [];
  var COLORS = [[255, 255, 255], [230, 222, 255], [196, 181, 253], [167, 139, 250]];
  var pointer = { x: 0, y: 0, tx: 0, ty: 0, active: false, strength: 0, pulse: 0 };
  var shooting = null;
  var nextShoot = 0;
  var touchTimer = 0;
  var last = 0;

  function rand(a, b) { return a + Math.random() * (b - a); }
  function rgba(c, a) { return 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',' + a.toFixed(3) + ')'; }

  function makeStars() {
    stars = [];
    var count = Math.max(36, Math.min(MAX_STARS, Math.round((W * H) / 15000)));
    for (var i = 0; i < count; i++) {
      var depth = rand(0.25, 1);
      stars.push({
        x: Math.random(),
        y: Math.random(),
        depth: depth,
        r: rand(0.6, 1.7) * (0.6 + depth * 0.7),
        base: rand(0.22, 0.78),
        speed: rand(0.45, 1.7),
        phase: rand(0, Math.PI * 2),
        color: COLORS[(Math.random() * COLORS.length) | 0],
        bright: Math.random() < 0.16
      });
    }
  }

  /* Where the orb drifts when no mouse / finger is on the page. */
  function idleTarget(t) {
    return {
      x: W * (0.5 + 0.27 * Math.cos(t * 0.00019)),
      y: H * (0.32 + 0.14 * Math.sin(t * 0.00027 + 1.2))
    };
  }

  function resize() {
    var oldW = W, oldH = H;
    W = window.innerWidth;
    H = window.innerHeight;
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    // A phone's address bar showing / hiding only changes the height a little: keep the same stars then.
    if (!stars.length || W !== oldW || Math.abs(H - oldH) > 160) makeStars();
    if (!pointer.active) {
      var p = idleTarget(window.performance ? performance.now() : 0);
      pointer.x = pointer.tx = p.x;
      pointer.y = pointer.ty = p.y;
    } else {
      pointer.tx = Math.max(0, Math.min(W, pointer.tx));
      pointer.ty = Math.max(0, Math.min(H, pointer.ty));
    }
  }

  function drawStars(t) {
    var px = W ? (pointer.x / W - 0.5) : 0;
    var py = H ? (pointer.y / H - 0.5) : 0;
    var linkR = 190;
    var links = [];
    var i, st, sx, sy, tw, a, dx, dy, d, near, rr;

    for (i = 0; i < stars.length; i++) {
      st = stars[i];
      sx = st.x * W + px * st.depth * 26;
      sy = st.y * H + py * st.depth * 20;
      tw = 0.62 + 0.38 * Math.sin(t * 0.001 * st.speed + st.phase);
      a = st.base * tw;
      dx = sx - pointer.x; dy = sy - pointer.y;
      d = Math.sqrt(dx * dx + dy * dy);
      near = Math.max(0, 1 - d / linkR);
      if (near > 0.04 && pointer.strength > 0.05) {
        a = Math.min(1, a + near * 0.7 * pointer.strength);
        links.push([sx, sy, near]);
      }
      rr = st.r * (1 + near * 0.8);
      ctx.fillStyle = rgba(st.color, Math.min(1, a));
      ctx.beginPath();
      ctx.arc(sx, sy, rr, 0, Math.PI * 2);
      ctx.fill();
      if (st.bright || near > 0.2) {
        ctx.fillStyle = rgba(st.color, Math.min(0.4, a * 0.3 + near * 0.25));
        ctx.beginPath();
        ctx.arc(sx, sy, rr * 2.6, 0, Math.PI * 2);
        ctx.fill();
      }
      if (st.bright) {
        var sl = rr * 4.2;
        ctx.strokeStyle = rgba(st.color, Math.min(0.7, a * 0.55));
        ctx.lineWidth = 0.8;
        ctx.beginPath();
        ctx.moveTo(sx - sl, sy); ctx.lineTo(sx + sl, sy);
        ctx.moveTo(sx, sy - sl); ctx.lineTo(sx, sy + sl);
        ctx.stroke();
      }
    }

    /* Thin constellation lines from the orb to nearby stars. */
    for (i = 0; i < links.length; i++) {
      var L = links[i];
      ctx.strokeStyle = 'rgba(196,181,253,' + (L[2] * L[2] * 0.34 * pointer.strength).toFixed(3) + ')';
      ctx.lineWidth = 0.8;
      ctx.beginPath();
      ctx.moveTo(pointer.x, pointer.y);
      ctx.lineTo(L[0], L[1]);
      ctx.stroke();
    }
  }

  function drawOrb(t) {
    var ox = pointer.x, oy = pointer.y;
    var s = pointer.strength;
    if (s < 0.01) return;
    var r = 34 + 4.5 * Math.sin(t * 0.0018) + pointer.pulse * 9;

    // wide halo
    var haloR = 250;
    var g = ctx.createRadialGradient(ox, oy, 0, ox, oy, haloR);
    g.addColorStop(0, 'rgba(139,92,246,' + (0.20 * s).toFixed(3) + ')');
    g.addColorStop(0.45, 'rgba(91,33,182,' + (0.08 * s).toFixed(3) + ')');
    g.addColorStop(1, 'rgba(91,33,182,0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(ox, oy, haloR, 0, Math.PI * 2);
    ctx.fill();

    // soft inner core
    var core = ctx.createRadialGradient(ox, oy, 0, ox, oy, r * 0.85);
    core.addColorStop(0, 'rgba(255,255,255,' + (0.22 * s).toFixed(3) + ')');
    core.addColorStop(0.45, 'rgba(167,139,250,' + (0.14 * s).toFixed(3) + ')');
    core.addColorStop(1, 'rgba(167,139,250,0)');
    ctx.fillStyle = core;
    ctx.beginPath();
    ctx.arc(ox, oy, r * 0.85, 0, Math.PI * 2);
    ctx.fill();

    ctx.save();
    // faint outer ring
    ctx.lineWidth = 1;
    ctx.strokeStyle = 'rgba(196,181,253,' + (0.16 * s).toFixed(3) + ')';
    ctx.beginPath();
    ctx.arc(ox, oy, r + 12, 0, Math.PI * 2);
    ctx.stroke();

    // main glowing ring
    ctx.lineWidth = 1.7;
    ctx.strokeStyle = 'rgba(214,201,255,' + (0.62 * s).toFixed(3) + ')';
    ctx.shadowColor = 'rgba(139,92,246,' + (0.9 * s).toFixed(3) + ')';
    ctx.shadowBlur = 18;
    ctx.beginPath();
    ctx.arc(ox, oy, r, 0, Math.PI * 2);
    ctx.stroke();

    // bright rotating arc
    var start = (t * 0.0007) % (Math.PI * 2);
    ctx.lineWidth = 2.4;
    ctx.strokeStyle = 'rgba(255,255,255,' + (0.85 * s).toFixed(3) + ')';
    ctx.beginPath();
    ctx.arc(ox, oy, r, start, start + 1.05);
    ctx.stroke();
    ctx.restore();

    // centre dot
    ctx.fillStyle = 'rgba(255,255,255,' + (0.9 * s).toFixed(3) + ')';
    ctx.beginPath();
    ctx.arc(ox, oy, 2.3 + pointer.pulse * 1.6, 0, Math.PI * 2);
    ctx.fill();
  }

  function drawShooting(t, dt) {
    if (!shooting && t > nextShoot) {
      nextShoot = t + rand(6000, 11000);
      var dir = Math.random() < 0.5 ? 1 : -1;
      shooting = {
        x: W * rand(0.15, 0.85), y: H * rand(0.03, 0.28),
        vx: dir * rand(0.22, 0.36), vy: rand(0.14, 0.22),
        life: 0, max: rand(650, 950)
      };
    }
    if (!shooting) return;
    shooting.life += dt;
    var p = shooting.life / shooting.max;
    if (p >= 1) { shooting = null; return; }
    var hx = shooting.x + shooting.vx * shooting.life;
    var hy = shooting.y + shooting.vy * shooting.life;
    var tailX = hx - shooting.vx * 240;
    var tailY = hy - shooting.vy * 240;
    var alpha = Math.sin(p * Math.PI) * 0.75;
    var g = ctx.createLinearGradient(hx, hy, tailX, tailY);
    g.addColorStop(0, 'rgba(255,255,255,' + alpha.toFixed(3) + ')');
    g.addColorStop(0.35, 'rgba(196,181,253,' + (alpha * 0.45).toFixed(3) + ')');
    g.addColorStop(1, 'rgba(139,92,246,0)');
    ctx.strokeStyle = g;
    ctx.lineWidth = 1.6;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(hx, hy);
    ctx.lineTo(tailX, tailY);
    ctx.stroke();
  }

  function frame(ts) {
    if (!running) return;
    requestAnimationFrame(frame);
    if (FRAME_MS && last && ts - last < FRAME_MS - 2) return; // ~30 fps on lighter devices
    var dt = last ? Math.min(48, ts - last) : 16;
    last = ts;

    if (!pointer.active) {
      var idle = idleTarget(ts);
      pointer.tx = idle.x;
      pointer.ty = idle.y;
    }
    pointer.x += (pointer.tx - pointer.x) * (1 - Math.exp(-dt / 140));
    pointer.y += (pointer.ty - pointer.y) * (1 - Math.exp(-dt / 140));
    pointer.strength += ((pointer.active ? 1 : IDLE_STRENGTH) - pointer.strength) * (1 - Math.exp(-dt / 260));
    pointer.pulse *= Math.exp(-dt / 190);

    ctx.clearRect(0, 0, W, H);
    drawStars(ts);
    drawOrb(ts);
    drawShooting(ts, dt);
  }

  function start() {
    if (running) return;
    running = true;
    last = 0;
    requestAnimationFrame(frame);
  }
  function stop() { running = false; }
  // Nothing to draw while the tab is in the background.
  document.addEventListener('visibilitychange', function () { if (document.hidden) stop(); else start(); });

  function setPointer(x, y) {
    pointer.tx = x;
    pointer.ty = y;
    pointer.active = true;
  }

  window.addEventListener('pointermove', function (e) {
    setPointer(e.clientX, e.clientY);
    if (e.pointerType === 'touch') clearTimeout(touchTimer);
  }, { passive: true });
  window.addEventListener('pointerdown', function (e) {
    setPointer(e.clientX, e.clientY);
    pointer.pulse = 1;
    if (e.pointerType === 'touch') clearTimeout(touchTimer);
  }, { passive: true });
  window.addEventListener('pointerup', function (e) {
    if (e.pointerType === 'touch') {
      clearTimeout(touchTimer);
      touchTimer = setTimeout(function () { pointer.active = false; }, 2400);
    }
  }, { passive: true });
  window.addEventListener('pointercancel', function () { pointer.active = false; }, { passive: true });
  document.addEventListener('mouseleave', function () { pointer.active = false; });
  window.addEventListener('blur', function () { pointer.active = false; });

  var resizeTimer = 0;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(resize, 120);
  });

  resize();
  nextShoot = (window.performance ? performance.now() : 0) + rand(4000, 7000);
  if (!document.hidden) start();
})();
