/* reel.js - ready-made 3D motion, captions and screen parts for reel videos (plain JavaScript, no libraries, no network).
 *
 * Every move is a pure function of the time t in seconds, so reel.py can film any frame in any order. No CSS transitions, CSS animations or timers.
 *
 * QUICK START (page.html, next to reel-data.js from "reel.py voice reel.json")
 *   <style> :root{ --bg1:#0b0d1f; --bg2:#120f2d; --text:#fff; --hi:#facc15; --hi-text:#111; --edge:#8b5cf6 } </style>
 *   <div id="stage">
 *     <div class="scene" id="s1"><div class="hero" id="h1"></div></div>
 *     <div class="scene" id="s2"><div class="hero phone"><p class="label">Website</p><div class="field" id="f2"></div><div class="btn" id="b2">Generate</div></div></div>
 *     <div class="scene" id="s3"><div class="hero carousel" id="c3"><div class="card" data-prop="bolt">Your Idea</div><div class="card" data-prop="star">AI Prompt</div><div class="card" data-prop="plane">Publish</div></div></div>
 *   </div>
 *   <script src="reel-data.js"></script><script src="tools/reel.js"></script>
 *   <script> Reel.start({ brand: "My Brand", footer: "mysite.com", look: "glass", scenes: [
 *     { el: "#s1", title: "PROMPT \u2192 REEL", big: "play", flyers: ["note", "star"] },
 *     { el: "#s2", title: "ENTER \u2192 WEBSITE", flyers: ["bolt", "folder"], cross: "clapper", draw(u) {
 *         Reel.type("#f2", u, 0.4, "mysite.com"); Reel.cursor(this.hero, u, [["#f2", 0.3], ["#b2", 1.7, "click"]]); Reel.swap("#b2", u, 1.9, "Generated \u2713"); } },
 *     { el: "#s3", title: "IDEA \u2192 PUBLISH", draw(u, t, p, secs) { Reel.carousel("#c3", Reel.step(u, 3, secs / 3)); } } ] }); </script>
 *
 * DONE FOR YOU in every scene: the hero flies in from depth, floats and flies out, and the next one arrives before it leaves (no blank screen); one large 3D object flies
 *   past at every scene change; more flying 3D objects around the frame, never inside it; grid floor, particles, reflections, parallax; brand or logo, title pill, footer and progress line in the safe area;
 *   word-by-word captions from reel-data.js; a whoosh at every change, a click, chime or pop from cursor(), swap() and confetti().
 *
 * Reel.start options: brand (text) or logo (image path); footer; look: "glass" | "flat" | "clay" | "comic"; captions: false to hide; keywords: ["words that get the selection box"];
 *   container: false to remove the large frame around everything (it is on in every look); font; grid: false; scenes: el, title ("FIRST \u2192 REST", the first part is highlighted), big (a large 3D prop as the hero), flyers [prop names], cross (prop name), draw.
 * draw(u, t, p, secs): u = seconds since the scene started, t = video time, p = 0..1 through the scene, secs = its length. "this" is the scene (this.hero, this.node).
 * Classes: hero, phone (realistic bezel, notch and status bar are added), panel, show (tall showcase frame), carousel + card, field, btn, label, big-text, badge, pill-small, row, wave, mini (progress), dots. Extra parts of a scene: data-fly="0.3" (seconds later).
 *   A scene centres its parts between the title pill and the captions; add your own CSS to change anything. Give sizes as calc(40 * var(--u)): 40 px at 1080, scaled for every video size.
 * Helpers: type(el,u,at,text)  swap(el,u,at,text)  cursor(hero,u,[[target,at,"click"]])  pop(el,u,at)  flip(el,u,at)  carousel(el,active)  step(u,count,secsEach)
 *   showcase(hero,u,{badge,tag,title,prop,actions,p}) fills a "hero show" frame with a finished reel in miniature
 *   counter(el,u,at,to,secs)  sweep(el,u,at)  waveform(el,t)  progress(el,p)  zoom(el,u,at)  confetti(u,at)  flyIn(el,u,{at,dir})  flyOut(el,u,{at,dir})  float(el,t,i)
 *   turn(el,t,degrees)  prop(name,size,colour)  k(u,from,to)  ease(k)  smooth(k)  spring(u,{mass,stiffness,damping})  sound(u,"click"|"chime"|"pop"|"tick"|"whoosh")
 * Done by itself: a phone alone in its scene fills the space; button text that is too long gets smaller; a scene that is too high or wide is made smaller; a .btn without cursor() gets a cursor click.
 * Sizes for prop() and data-size: up to 2 = part of the frame width (0.42), above 2 = px.
 * Props: play, bolt, star, note, plane, clapper, check, heart, mic, folder, cloud, gift.
 *
 * Licence: MIT. Copyright (c) 2026 Reel Video setup.
 */
(function (root) {
  "use strict";
  var HOME = ((document.currentScript || {}).src || "").replace(/[^\/]*$/, "") + "../fonts/@fontsource/";     // tools/reel.js -> fonts next to tools
  // the local fonts of the setup (never a web font service); a font or weight that is not there is skipped
  function loadFont(name) {
    [600, 700, 800].forEach(function (w) { var l = document.createElement("link"); l.rel = "stylesheet"; l.href = HOME + name.toLowerCase().replace(/ /g, "-") + "/" + w + ".css"; document.head.appendChild(l); });
  }
  if (HOME.indexOf("http") !== 0) ["Inter", "Noto Sans Devanagari"].forEach(loadFont);
  var R = {}, W = 1080, H = 1920, M = 1080, tall = true, cfg = null, layer = {}, flyers = [], crossers = [], dust = [];
  var light = false, sounds = {}, now = 0, base = 0, confettiBits = [], words = [], phrases = [], capBox = null, scNow = null, dry = true;
  var LEAD = 0.34, OUT = 0.42, GO = 0.3;          // the next hero starts LEAD seconds before the cut; the old one needs OUT seconds to leave

  /* ---------------------------------------------------------------- maths */
  var clamp = R.clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; };
  R.k = function (u, from, to) { return clamp((u - from) / (to - from), 0, 1); };
  // the overshoot curve cubic-bezier(0.22, 1.28, 0.36, 1) as a function
  var ease = R.ease = function (k) {
    if (k <= 0) return 0; if (k >= 1) return 1;
    var a = 0, b = 1, s = k, i, x;
    for (i = 0; i < 24; i++) { x = 3 * (1 - s) * (1 - s) * s * 0.22 + 3 * (1 - s) * s * s * 0.36 + s * s * s; if (x < k) a = s; else b = s; s = (a + b) / 2; }
    return 3 * (1 - s) * (1 - s) * s * 1.28 + 3 * (1 - s) * s * s + s * s * s;
  };
  R.easeIn = function (k) { k = clamp(k, 0, 1); return k * k * (2.2 * k - 1.2); };   // a small wind-up, then away
  R.smooth = function (k) { k = clamp(k, 0, 1); return k * k * (3 - 2 * k); };
  R.rand = function (n) { var x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  R.spring = function (u, o) {
    o = o || {}; if (u <= 0) return 0;
    var m = o.mass || 0.9, k = o.stiffness || 190, c = o.damping || 22, w = Math.sqrt(k / m), z = c / (2 * Math.sqrt(k * m)), d;
    if (z >= 1) return 1 - Math.exp(-w * u) * (1 + w * u);
    d = w * Math.sqrt(1 - z * z);
    return 1 - Math.exp(-z * w * u) * (Math.cos(d * u) + z * w / d * Math.sin(d * u));
  };
  R.step = function (u, count, each, from) {      // 0, 1, 2 ... with a quick turn between the steps
    var x = clamp((u - (from || 0)) / each, 0, count - 1), i = Math.floor(x), f = x - i;
    return Math.min(count - 1, i + ease(clamp((f - 0.62) / 0.38, 0, 1)));
  };

  /* ---------------------------------------------------------------- moving elements */
  var $ = R.$ = function (q, from) { return typeof q === "string" ? (from || document).querySelector(q) : q; };
  // All moves of one frame are added up here and written once, so flyIn + float + pop can be used on the same element.
  var moves = new Map();
  function m(el) {
    el = $(el); var v = moves.get(el);
    if (!v) moves.set(el, v = { x: 0, y: 0, z: 0, rx: 0, ry: 0, rz: 0, s: 1, show: true });
    return v;
  }
  R.move = function (el, d) { var v = m(el), q; for (q in d) { if (q === "s") v.s *= d.s; else if (q === "show") v.show = v.show && d.show; else v[q] += d[q]; } };
  function write() {
    moves.forEach(function (v, el) {
      el.style.visibility = v.show ? "inherit" : "hidden";
      el.style.transform = "perspective(1100px) translate3d(" + v.x.toFixed(2) + "px," + v.y.toFixed(2) + "px," + v.z.toFixed(2) + "px) rotateX(" + v.rx.toFixed(2) + "deg) rotateY(" +
        v.ry.toFixed(2) + "deg) rotateZ(" + v.rz.toFixed(2) + "deg) scale(" + v.s.toFixed(4) + ")";
    });
    moves.clear();
  }
  R.flyIn = function (el, u, o) {
    o = o || {}; var at = o.at || 0, k = clamp((u - at) / (o.secs || 0.62), 0, 1), e = ease(k), q = 1 - e, dir = o.dir || 1;
    R.move(el, { show: u >= at, x: q * dir * (o.x === undefined ? W * 0.85 : o.x), y: q * (o.y || 0) - Math.sin(Math.PI * k) * M * 0.05, z: q * -240, ry: q * -14 * dir, rx: q * 8 });
    return e;
  };
  R.flyOut = function (el, u, o) {
    o = o || {}; var k = clamp((u - (o.at || 0)) / (o.secs || OUT), 0, 1), e = R.easeIn(k), dir = o.dir || -1;
    R.move(el, { show: k < 1, x: e * dir * W * 1.05, y: -Math.sin(Math.PI * k) * M * 0.03, z: e * -240, ry: e * -14 * dir, rx: e * 8, s: 1 - 0.04 * k });
    return e;
  };
  R.pop = function (el, u, at) { var e = R.spring(u - (at || 0), { mass: 0.6, stiffness: 280, damping: 18 }); R.move(el, { show: u > (at || 0), s: Math.max(0.01, e) }); return e; };
  R.float = function (el, t, i, amount) {
    i = i || 0; var a = (amount === undefined ? 8 : amount) * M / 1080;
    R.move(el, { y: Math.sin(t * 1.7 + i * 1.3) * a, rz: Math.sin(t * 1.1 + i * 2.1) * 0.7, ry: Math.sin(t * 0.9 + i * 1.7) * 2, rx: Math.cos(t * 0.8 + i) * 1.2 });
  };
  R.flip = function (el, u, at, secs) {           // el holds .front and .back
    // it passes the edge-on angles in one step, so the card never shrinks to a thin line (that would be a blank frame)
    el = $(el); var k = R.smooth((u - at) / (secs || 0.6)), front = k < 0.5, a = front ? k * 2 * 64 : (k - 1) * 2 * 64, f = $(".front", el), b = $(".back", el);
    f.style.visibility = front ? "inherit" : "hidden"; b.style.visibility = front ? "hidden" : "inherit";
    R.move(el, { ry: a, s: 1 + 0.1 * Math.sin(Math.PI * k) });
  };
  R.type = function (el, u, at, text, perSec) {
    var n = 0, x = (u - at) * (perSec || 16), i; for (i = 0; i < text.length; i++) if (x > i + R.rand(i) * 0.7) n = i + 1;
    $(el).textContent = text.slice(0, n) + (Math.floor(u * 2.4) % 2 === 0 || (n > 0 && n < text.length) ? "|" : "\u00a0");
    return n === text.length;
  };
  R.waveform = function (el, t, level) {
    el = $(el); var i, n = el.children.length || 0, b, v;
    if (!n) { for (i = 0; i < 25; i++) { b = document.createElement("i"); el.appendChild(b); } n = 25; }
    for (i = 0; i < n; i++) {
      v = 0.18 + 0.82 * Math.abs(Math.sin(t * (5 + R.rand(i) * 5) + i * 1.9)) * (0.35 + 0.65 * Math.sin(Math.PI * (i + 0.5) / n)) * (level === undefined ? 1 : level);
      el.children[i].style.transform = "scaleY(" + v.toFixed(3) + ")";
    }
  };
  // a finished reel in miniature for a tall showcase frame: pill badge, hook headline, two stacked cards behind a floating 3D prop, side icons, waveform, live progress
  R.showcase = function (el, u, o) {
    el = $(el); o = o || {}; var q = M / 1080, i, sz = (tall ? 170 : 150) * q;
    if (!el._mini) {
      el._mini = true;
      el.innerHTML = '<div class="pill-small r-mbadge"></div><div class="r-tile"><div class="r-mhead"><span class="mark"></span> <b></b></div>' +
        '<div class="r-mstack"><div class="r-mcard"><i></i><i></i><i></i></div><div class="r-mcard hi"><i></i><i></i><i></i></div><div class="r-mini-prop" style="position:relative;z-index:3;width:' + sz + "px;height:" + sz + 'px"></div></div>' +
        '<div class="r-mside"><span></span><span></span><span></span></div><div class="wave"></div></div><div class="mini"></div>';
      $(".r-mbadge", el).textContent = o.badge || "01 \u00b7 MOTION"; $(".mark", el).textContent = o.tag || "NEW"; $(".r-mhead b", el).textContent = o.title || "Your Reel";
      el._prop = R.prop(o.prop || "play", sz); el._prop.style.position = "relative"; $(".r-mini-prop", el).appendChild(el._prop);
      for (i = 0; i < 3; i++) { var a = R.prop((o.actions || ["heart", "note", "star"])[i] || "star", 34 * q, "var(--text)"); a.style.position = "relative"; el.querySelectorAll(".r-mside span")[i].appendChild(a); }
    }
    var c = el.querySelectorAll(".r-mcard"), e1 = R.spring(u - 0.1), e2 = R.spring(u - 0.22);      // the two cards fan out, then sway
    c[0].style.transform = "translate(" + (-18 * e1).toFixed(2) + "%," + (-7 * e1).toFixed(2) + "%) rotate(" + (-8 * e1 + Math.sin(u * 1.3) * 1.2).toFixed(2) + "deg)";
    c[1].style.transform = "translate(" + (18 * e2).toFixed(2) + "%," + (8 * e2).toFixed(2) + "%) rotate(" + (7 * e2 + Math.sin(u * 1.5 + 1) * 1.2).toFixed(2) + "deg)";
    $(".r-mini-prop", el).style.transform = "translateY(" + (Math.sin(u * 3.2) * 6 * q).toFixed(2) + "px) rotate(" + (Math.sin(u * 2.1) * 4).toFixed(2) + "deg)";
    R.turn(el._prop, u, 18); R.waveform($(".wave", el), u);
    R.progress($(".mini", el), o.p !== undefined ? o.p : clamp(u / (o.secs || 4), 0, 1));
  };
  // a curved carousel: the children sit on an arc in depth; "active" can be between two cards while it turns
  R.carousel = function (el, active, o) {
    el = $(el); o = o || {}; var cards = el.querySelectorAll(o.cards || ".card"), dots = o.dots ? $(o.dots).children : $(".dots", el) ? $(".dots", el).children : [], i, d, a, c, w = cards[0].offsetWidth, r = w * (o.radius || 1.75);
    for (i = 0; i < cards.length; i++) {
      c = cards[i]; d = i - active; a = clamp(d * 0.52, -1.4, 1.4);
      c.style.visibility = Math.abs(d) < 2.3 ? "inherit" : "hidden"; c.style.zIndex = 100 - Math.round(Math.abs(d) * 10);
      c.style.transform = "perspective(1100px) translate3d(" + (Math.sin(a) * r).toFixed(2) + "px,0," + ((Math.cos(a) - 1) * r * 0.9).toFixed(2) + "px) rotateY(" + (-clamp(d, -1.2, 1.2) * 28).toFixed(2) + "deg)";
      c.style.filter = "brightness(" + (1 - (light ? 0.1 : 0.42) * clamp(Math.abs(d), 0, 1)).toFixed(3) + ")";
      c.style.setProperty("--words", (1 - clamp((Math.abs(d) - 0.55) * 1.6, 0, 0.85)).toFixed(3));   // words of the side cards fade before the edge
    }
    for (i = 0; i < dots.length; i++) dots[i].style.background = i <= Math.round(active) ? "var(--hi)" : "color-mix(in srgb, var(--edge) 35%, transparent)";
  };

  /* ---------------------------------------------------------------- glossy 3D props (drawn in code, with real thickness) */
  var SHAPES = {   // [outline, detail on the front]
    play: ["M22 4H78Q96 4 96 22V78Q96 96 78 96H22Q4 96 4 78V22Q4 4 22 4Z", "M38 28Q38 22 44 25L74 46Q79 50 74 54L44 75Q38 78 38 72Z"],
    bolt: ["M60 3L16 56Q14 60 19 60H44L36 97L85 41Q88 37 82 37H56L66 5Z", ""],
    star: ["M50 3C54 34 66 46 97 50C66 54 54 66 50 97C46 66 34 54 3 50C34 46 46 34 50 3Z", ""],
    note: ["M36 12L88 3V70A16 13 0 1 1 74 57V27L50 31V80A16 13 0 1 1 36 67Z", ""],
    plane: ["M4 48L95 6Q98 5 97 9L74 92Q72 97 68 93L46 72L32 86Q28 89 28 83V60L4 53Q0 50 4 48Z", "M34 60L86 16L46 66Z"],
    clapper: ["M10 38L8 26L82 6L86 18L30 34H92Q96 34 96 38V86Q96 94 88 94H18Q10 94 10 86Z", "M22 24L34 21L40 30L28 33ZM48 17L60 14L66 23L54 26ZM42 52L68 64L42 77Z"],
    check: ["M50 3L90 17V48Q90 80 50 97Q10 80 10 48V17Z", "M28 50L37 41L46 51L65 31L74 40L46 69Z"],
    heart: ["M50 94C10 62 3 46 5 30C8 8 38 2 50 24C62 2 92 8 95 30C97 46 90 62 50 94Z", ""],
    mic: ["M50 3Q68 3 68 22V46Q68 64 50 64Q32 64 32 46V22Q32 3 50 3ZM16 44H26Q28 70 50 71Q72 70 74 44H84Q82 74 56 80V88H70V97H30V88H44V80Q18 74 16 44Z", ""],
    cloud: ["M26 82Q4 82 4 62Q4 44 22 42Q24 18 48 18Q66 18 73 35Q96 36 96 58Q96 82 74 82Z", ""],
    gift: ["M8 30H28Q18 10 34 8Q46 8 50 26Q54 8 66 8Q82 10 72 30H92V52H88V94H12V52H8Z", "M43 30H57V94H43ZM8 48H92V53H8Z"],
    folder: ["M4 22Q4 14 12 14H36L46 26H88Q96 26 96 34V80Q96 88 88 88H12Q4 88 4 80Z", "M4 40H96V46H4Z"]
  };
  var ALIAS = { rocket: "plane", send: "plane", spark: "star", sparkle: "star", magic: "star", lightning: "bolt", flash: "bolt", music: "note", video: "clapper", film: "clapper", movie: "clapper", camera: "clapper", tick: "check", shield: "check", done: "check", like: "heart", love: "heart", microphone: "mic", voice: "mic", file: "folder", files: "folder", download: "folder", present: "gift", button: "play", reel: "play" };
  var serial = 0;
  R.prop = function (name, size, colour) {
    name = String(name || "").toLowerCase().trim(); size = parseFloat(size) || 0.42; if (size <= 2) size *= M;      // a size up to 2 is a part of the frame width
    var s = SHAPES[name] || SHAPES[ALIAS[name]] || SHAPES.star, id = "rp" + (++serial), n = 9, i, th = size * 0.13, el = document.createElement("div"), h = "", c = colour || "var(--hi)";
    el.className = "reel-prop"; el.style.cssText = "position:absolute;width:" + size + "px;height:" + size + "px;transform-style:preserve-3d;";
    for (i = 0; i < n; i++) {
      var front = i === n - 1, back = i === 0;
      h += '<svg viewBox="0 0 100 100" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible;transform:translateZ(' + ((i / (n - 1) - 0.5) * th).toFixed(2) + 'px)">' +
        (front ? '<defs><linearGradient id="' + id + '" x1="0" y1="0" x2="0.7" y2="1"><stop offset="0" style="stop-color:color-mix(in srgb,' + c + ' 62%,white)"/><stop offset="0.45" style="stop-color:' + c +
          '"/><stop offset="1" style="stop-color:color-mix(in srgb,' + c + ' 78%,black)"/></linearGradient><clipPath id="' + id + 'c"><path d="' + s[0] + '"/></clipPath></defs>' : "") +
        '<path d="' + s[0] + '" style="fill:' + (front ? "url(#" + id + ")" : "color-mix(in srgb," + c + " " + (back ? 58 : 46) + "%,black)") + '"/>' +
        (front ? (s[1] ? '<path d="' + s[1] + '" style="fill:color-mix(in srgb,' + c + ' 14%,black)"/>' : "") +
          '<g clip-path="url(#' + id + 'c)"><path d="M-5 -5H105V20Q50 52 -5 34Z" fill="#fff" opacity=".24"/></g><path d="' + s[0] + '" fill="none" stroke="#fff" stroke-opacity=".4" stroke-width="1.4"/>' : "") + "</svg>";
    }
    el.innerHTML = h; return el;
  };
  function place(el, x, y, z, rx, ry, rz, s) {
    el.style.visibility = "visible";
    el.style.transform = "translate(" + (x - el.offsetWidth / 2).toFixed(2) + "px," + (y - el.offsetHeight / 2).toFixed(2) + "px) perspective(1100px) translateZ(" + z.toFixed(1) + "px) rotateX(" + rx.toFixed(2) +
      "deg) rotateY(" + ry.toFixed(2) + "deg) rotateZ(" + rz.toFixed(2) + "deg) scale(" + (s || 1).toFixed(4) + ")";
  }

  /* ---------------------------------------------------------------- small actions inside the cards */
  R.sound = function (u, kind) { sounds[(base + u).toFixed(2) + kind] = [Math.round((base + u) * 1000) / 1000, kind]; };
  R.turn = function (el, t, a) { $(el).style.transform = "perspective(1100px) rotateY(" + (Math.sin(t * 1.5) * (a || 22)).toFixed(2) + "deg) rotateX(" + (Math.cos(t * 1.2) * (a || 22) * 0.4).toFixed(2) + "deg)"; };
  R.progress = function (el, p) { el = $(el); if (!el.firstChild) el.appendChild(document.createElement("i")); el.firstChild.style.transform = "scaleX(" + clamp(p, 0, 1).toFixed(4) + ")"; };
  R.zoom = function (el, u, at, amount, secs) { var k = (u - at) / (secs || 1.1); R.move(el, { s: 1 + (amount || 0.08) * (k > 0 && k < 1 ? Math.sin(Math.PI * Math.pow(k, 0.6)) : 0) }); };
  R.sweep = function (el, u, at) {
    el = $(el); var b = el._sweep; if (!b) { b = el._sweep = document.createElement("s"); b.className = "r-sweep"; el.appendChild(b); }
    var k = (u - at) / 0.7; b.style.opacity = k > 0 && k < 1 ? 1 : 0; b.style.backgroundPosition = (150 - 200 * clamp(k, 0, 1)).toFixed(1) + "% 0";
  };
  R.swap = function (el, u, at, text) {           // the text changes with a small pop, a light sweep and a chime
    el = $(el); if (el._was === undefined) { el._was = el.textContent; el.textContent = ""; el.appendChild(el._txt = document.createElement("span")); }
    if (scNow && scNow.swapAt === undefined) scNow.swapAt = at; var on = u >= at, v = on ? text : el._was; if (el._txt.textContent !== v) el._txt.textContent = v;
    el.style.scale = on ? (0.9 + 0.1 * R.spring(u - at, { mass: 0.6, stiffness: 280, damping: 12 })).toFixed(4) : "1"; R.sweep(el, u, at + 0.05); R.sound(at, "chime");
  };
  R.counter = function (el, u, at, to, secs) {
    el = $(el); secs = secs || 1; var k = clamp((u - at) / secs, 0, 1), e = 1 - Math.pow(1 - k, 4), i; el.textContent = Math.round(to * e).toLocaleString("en-US");
    for (i = 0; i < 6; i++) R.sound(at + secs * (1 - Math.pow(1 - i / 6, 0.45)), "tick");
  };
  function inside(el, box) { var x = el.offsetWidth / 2, y = el.offsetHeight / 2; while (el && el !== box) { x += el.offsetLeft; y += el.offsetTop; el = el.offsetParent; } return [x, y]; }
  R.cursor = function (hero, u, stops) {          // a curved path from stop to stop; "click" presses the target
    hero = $(hero); if (scNow) scNow.cursorUsed = true; var c = hero._cur, sz = M * 0.066, i, a, b, k, x, y, pt;
    if (!c) {
      c = hero._cur = document.createElement("div"); c.style.cssText = "position:absolute;left:0;top:0;z-index:9;width:" + sz + "px;height:" + sz + "px";
      c.innerHTML = '<svg viewBox="0 0 24 24" style="width:100%;height:100%;filter:drop-shadow(0 6px 8px rgba(0,0,0,.45))"><path d="M4 2l15 11-7 1 4 7-3 1.5-4-7-5 5z" fill="#fff" stroke="#111" stroke-width="1.3" stroke-linejoin="round"/></svg>';
      hero._ring = document.createElement("div"); hero._ring.style.cssText = "position:absolute;left:0;top:0;z-index:8;width:" + sz * 2.2 + "px;height:" + sz * 2.2 + "px;border:" + sz * 0.08 + "px solid var(--hi);border-radius:50%;opacity:0";
      hero.appendChild(hero._ring); hero.appendChild(c);
    }
    pt = stops.map(function (s) { return inside($(s[0]), hero); }); x = hero.offsetWidth * 1.05; y = hero.offsetHeight * 0.75; a = [x, y];
    for (i = 0; i < stops.length; i++) {
      b = pt[i]; k = R.smooth((u - stops[i][1] + 0.65) / 0.65);
      if (k > 0) { x = a[0] + (b[0] - a[0]) * k - Math.sin(Math.PI * k) * M * 0.05; y = a[1] + (b[1] - a[1]) * k - Math.sin(Math.PI * k) * M * 0.07; }
      a = b;
    }
    var dip = 1; hero._ring.style.opacity = 0;
    stops.forEach(function (s, q) {
      if (s[2] !== "click") return; var d = u - s[1], r = clamp(d / 0.45, 0, 1); R.sound(s[1], "click");
      if (d > -0.08 && d < 0.14) dip = 1 - 0.18 * Math.sin(Math.PI * (d + 0.08) / 0.22);
      if (r > 0 && r < 1) { hero._ring.style.opacity = 1 - r; hero._ring.style.transform = "translate(" + (pt[q][0] - sz * 1.1) + "px," + (pt[q][1] - sz * 1.1) + "px) scale(" + (0.3 + 1.1 * r) + ")"; }
      if (d > -0.08 && d < 0.14) $(s[0]).style.scale = (1 - 0.05 * Math.sin(Math.PI * (d + 0.08) / 0.22)).toFixed(4); else if (!$(s[0])._txt) $(s[0]).style.scale = "1";
      R.zoom(hero, u, s[1] - 0.25, 0.05);
    });
    c.style.visibility = stops.length && u < stops[0][1] - 0.65 ? "hidden" : "inherit";      // it appears when it starts to move
    c.style.transform = "translate(" + x.toFixed(1) + "px," + y.toFixed(1) + "px) scale(" + dip.toFixed(3) + ")";
  };
  R.confetti = function (u, at) {
    R.sound(at, "pop"); var i, b, k = u - (at || 0), a, v;
    if (!confettiBits.length) for (i = 0; i < 90; i++) { b = document.createElement("i"); b.style.cssText = "position:absolute;left:0;top:0;width:" + M * (0.011 + 0.01 * R.rand(i)) + "px;height:" + M * (0.02 + 0.012 * R.rand(i + 3)) + "px;border-radius:3px;background:" + ["var(--hi)", "var(--edge)", "var(--text)"][i % 3]; layer.inner.appendChild(b); confettiBits.push(b); }
    confettiBits._on = now;
    for (i = 0; i < 90; i++) {
      b = confettiBits[i]; if (k <= 0) { b.style.visibility = "hidden"; continue; } b.style.visibility = "visible"; a = -Math.PI * (0.08 + 0.84 * R.rand(i + 9)); v = M * (0.9 + 1.1 * R.rand(i + 21));
      var drag = (1 - Math.exp(-1.6 * k)) / 1.6;
      b.style.transform = "translate(" + (W / 2 + Math.cos(a) * v * drag).toFixed(1) + "px," + (H * (tall ? 0.5 : 0.55) + Math.sin(a) * v * 1.15 * drag + M * 0.28 * k * k).toFixed(1) + "px) rotate(" + (k * 260 * (R.rand(i) - 0.5) * 3).toFixed(0) + "deg) scaleX(" + Math.cos(k * 7 + i).toFixed(3) + ")";
    }
  };

  /* ---------------------------------------------------------------- word-by-word captions */
  function makePhrases() {
    var cur = null; words.forEach(function (w) {
      var len = cur ? cur.words.reduce(function (a, x) { return a + x.word.length + 1; }, 0) : 0, stop = cur && /[.!?\u0964,;:]$/.test(cur.words[cur.words.length - 1].word) && cur.words.length > 1;
      if (!cur || cur.scene !== w.scene || cur.words.length >= 4 || len + w.word.length > (tall ? 20 : 34) || stop) phrases.push(cur = { scene: w.scene, words: [] });
      cur.words.push(w);
    });
    phrases.forEach(function (p, i) {              // no single word left over at the end of a line
      var pv = phrases[i - 1]; if (pv && pv.scene === p.scene && p.words.length === 1 && pv.words.length > 2) p.words.unshift(pv.words.pop());
    });
    phrases.forEach(function (p, i) {
      var nx = phrases[i + 1], sc = cfg.scenes[p.scene - 1]; p.from = p.words[0].start; p.to = nx && nx.scene === p.scene ? nx.words[0].start : (sc ? sc.end : p.from + 5);
      p.el = document.createElement("div"); p.el.className = "r-line";
      p.words.forEach(function (w) {
        var b = document.createElement("b"); b.textContent = w.word; w.el = b; p.el.appendChild(b);
        w.key = (cfg.keywords || []).some(function (q) { return w.word.replace(/[.,!?;:\u0964"']/g, "") === q; }); if (w.key) { b.className = "key"; b.innerHTML += "<u></u><u></u><u></u><u></u>"; }
      });
      capBox.appendChild(p.el);
    });
  }
  function captions(t) {
    phrases.forEach(function (p, i) {
      var on = t >= p.from - 0.05 && t < p.to - (phrases[i + 1] && phrases[i + 1].scene === p.scene ? 0.05 : 0); p.el.style.visibility = on ? "visible" : "hidden"; if (!on) return;
      p.el.style.transform = "translateX(-50%) scale(" + (0.92 + 0.08 * R.spring(t - p.from + 0.05, { mass: 0.6, stiffness: 280, damping: 18 })).toFixed(4) + ")";
      p.words.forEach(function (w, q) { var nx = p.words[q + 1]; w.el.classList.toggle("on", t >= w.start && t < (nx ? nx.start : w.end)); });
    });
  }

  /* ---------------------------------------------------------------- the layers behind the cards */
  function div(css, into) { var d = document.createElement("div"); d.style.cssText = "position:absolute;" + css; into.appendChild(d); return d; }
  function build(stage) {
    var css = document.createElement("style");
    var q = M / 1080, px = function (n) { return (n * q).toFixed(1) + "px"; }, L = cfg.look || "glass";
    // the middle zone: between the title pill and the captions, inside the safe area
    var zone = tall ? px(150 + 1920 * 0.16 + 60) + " " + px(140) + " " + px(1920 - 1235) + " " + px(60) : px(205) + " " + px(110) + " " + px(205) + " " + px(110);
    if (tall && W === H) zone = "20% 8% 24% 8%";
    var surface = { glass: "background:linear-gradient(160deg,color-mix(in srgb,var(--card) 88%,var(--text) 9%),var(--card));border:" + px(3) + " solid var(--edge);border-radius:" + px(44) + ";box-shadow:0 0 " + px(44) + " " + px(-8) + " var(--edge),0 " + px(28) + " " + px(70) + " rgba(0,0,0,.32)",
      flat: "background:var(--card);border:" + px(1.5) + " solid color-mix(in srgb,var(--edge) 60%,transparent);border-radius:" + px(28) + ";box-shadow:0 " + px(4) + " " + px(12) + " rgba(15,23,42,.05),0 " + px(24) + " " + px(60) + " rgba(15,23,42,.14)",
      clay: "background:var(--card);border:0;border-radius:" + px(60) + ";box-shadow:inset " + px(10) + " " + px(12) + " " + px(22) + " rgba(255,255,255,.35),inset " + px(-12) + " " + px(-16) + " " + px(28) + " rgba(0,0,0,.16),0 " + px(34) + " " + px(60) + " color-mix(in srgb,var(--edge) 34%,rgba(0,0,0,.25))",
      comic: "background:var(--card);border:" + px(8) + " solid #111;border-radius:" + px(18) + ";box-shadow:" + px(14) + " " + px(14) + " 0 #111" }[L] || "";
    // the container: one large frame that holds the brand, title pill, scene, captions and footer
    var box = cfg.container === false ? null : tall ? (W === H ? [40, 24, 1040, 1056] : [36, 288, 964, 1456]) : [200 , 16, W / q - 200, 1064];
    if (!tall && W / q < 1700) { if (box) { box[0] = 60; box[2] = W / q - 60; } }
    layer.box = box;
    var frame3d = !box ? "" : ".r-box{position:absolute;z-index:5;left:" + px(box[0]) + ";top:" + px(box[1]) + ";width:" + px(box[2] - box[0]) + ";height:" + px(box[3] - box[1]) + ";border-radius:" + px(L === "comic" ? 26 : 56) + ";" + ({
      glass: "background:linear-gradient(170deg,color-mix(in srgb,var(--edge) 15%,color-mix(in srgb,var(--bg1) 78%,transparent)),color-mix(in srgb,var(--bg1) 70%,transparent));border:" + px(3) + " solid color-mix(in srgb,var(--edge) 80%,transparent);box-shadow:0 0 " + px(60) + " " + px(-10) + " var(--edge),inset 0 0 " + px(70) + " " + px(-20) + " var(--edge),0 " + px(40) + " " + px(90) + " rgba(0,0,0,.35)",
      flat: "background:color-mix(in srgb,var(--card) 34%,color-mix(in srgb,var(--bg1) 80%,transparent));border:" + px(2) + " solid color-mix(in srgb,var(--edge) 65%,transparent);box-shadow:0 " + px(30) + " " + px(80) + " rgba(15,23,42,.18)",
      clay: "background:color-mix(in srgb,var(--card) 45%,var(--bg2));box-shadow:inset " + px(12) + " " + px(14) + " " + px(26) + " rgba(255,255,255,.38),inset " + px(-14) + " " + px(-18) + " " + px(32) + " rgba(0,0,0,.13),0 " + px(40) + " " + px(80) + " color-mix(in srgb,var(--edge) 34%,rgba(0,0,0,.25))",
      comic: "background:color-mix(in srgb,var(--bg1) 72%,var(--bg2));border:" + px(9) + " solid #111;box-shadow:" + px(16) + " " + px(16) + " 0 #111" }[L] || "") + "}" +
      ".scene,.r-in{clip-path:inset(" + px(box[1] + 6) + " " + px(W / q - box[2] + 6) + " " + px(H / q - box[3] + 6) + " " + px(box[0] + 6) + " round " + px(L === "comic" ? 18 : 50) + ")}.r-box s{position:absolute;inset:0;border-radius:inherit;overflow:hidden;background:linear-gradient(112deg,transparent 42%,color-mix(in srgb,var(--text) 20%,transparent) 50%,transparent 58%) 150% 0/260% 100% no-repeat}";
    css.textContent = ":root{--u:" + q.toFixed(4) + "px;--bg1:#0b0d1f;--bg2:#120f2d;--text:#fff;--hi:#facc15;--hi-text:#111;--edge:#8b5cf6;--card:color-mix(in srgb,var(--edge) 24%,var(--bg1));--grid:color-mix(in srgb,var(--edge) 36%,transparent);--dust:var(--text)}" +
      "*{box-sizing:border-box}html,body{margin:0;overflow:hidden;background:var(--bg2)}#stage,.reel-stage{position:relative;overflow:hidden;color:var(--text);font-family:" + (cfg.font ? "'" + cfg.font + "'," : "") + "Inter,'Noto Sans Devanagari',Mukta,sans-serif;font-weight:800;background:linear-gradient(180deg,var(--bg1),color-mix(in srgb,var(--bg1) 45%,var(--bg2)) 55%,var(--bg2))}" +
      ".scene{position:absolute;inset:0;visibility:hidden;display:flex;flex-direction:" + (tall ? "column" : "row") + ";align-items:center;justify-content:center;gap:" + px(tall ? 34 : 90) + ";padding:" + zone + "}" +
      ".scene>.hero{position:relative;flex:none;-webkit-box-reflect:below " + px(12) + " linear-gradient(to bottom,transparent 76%,rgba(0,0,0,.17))}.scene>.hero.r-low{-webkit-box-reflect:below " + px(12) + " linear-gradient(to bottom,transparent 90%,rgba(0,0,0,.15))}.scene>.hero.plain{-webkit-box-reflect:initial}.top{position:absolute;inset:0;z-index:60;pointer-events:none}" +
      ".phone,.panel,.show,.card{" + surface + "}.phone{width:" + px(tall ? 560 : 500) + ";padding:" + px(74) + " " + px(36) + " " + px(38) + ";border-width:" + px(8) + ";border-radius:" + px(70) + "}.phone:before{content:'';position:absolute;top:" + px(22) + ";left:50%;margin-left:" + px(-70) + ";width:" + px(140) + ";height:" + px(26) + ";border-radius:" + px(20) + ";background:var(--bg1)}" +
      // a real phone: room for the status bar, and (glass and flat looks) a dark bezel with a thin metallic rim
      ".phone{padding-top:" + px(96) + "}.phone.r-full{min-height:" + px(tall ? (W === H ? 560 : 700) : 640) + ";align-content:center}.btn{max-width:100%}" + (L === "glass" || L === "flat" ? ".phone{border-color:#14141c;box-shadow:0 0 0 " + px(3) + " #a9adbd,0 0 0 " + px(4.5) + " rgba(255,255,255,.22),0 0 " + px(44) + " " + px(-4) + " var(--edge),0 " + px(28) + " " + px(70) + " rgba(0,0,0,.4)}" : "") + ".phone:before{background:#0a0a10}" +
      ".r-status{position:absolute;top:" + px(20) + ";left:" + px(36) + ";right:" + px(36) + ";height:" + px(32) + ";display:flex;align-items:center;justify-content:space-between;font-size:" + px(24) + ";font-weight:700;opacity:.88;pointer-events:none}" +
      ".r-bat{display:inline-flex;align-items:flex-end;gap:" + px(3) + "}.r-bat b{width:" + px(5) + ";background:currentColor;border-radius:" + px(2) + "}.r-bat i{display:inline-block;width:" + px(34) + ";height:" + px(17) + ";margin-left:" + px(5) + ";border:" + px(2) + " solid currentColor;border-radius:" + px(5) + ";padding:" + px(2) + "}.r-bat i:after{content:'';display:block;width:78%;height:100%;background:currentColor;border-radius:" + px(2) + "}" +
      ".r-mbadge{align-self:flex-start;font-size:" + px(30) + ";padding:" + px(6) + " " + px(22) + "}.r-tile{width:100%;flex:1;min-height:0;margin:" + px(16) + " 0;border-radius:" + px(26) + ";background:radial-gradient(circle at 50% 42%,color-mix(in srgb,var(--edge) 40%,transparent),transparent 72%)," + "color-mix(in srgb,var(--bg2) 90%,var(--edge) 6%);border:" + px(2) + " solid color-mix(in srgb,var(--edge) 55%,transparent);display:flex;flex-direction:column;align-items:center;justify-content:space-between;padding:" + px(20) + " " + px(16) + ";text-align:center;position:relative;overflow:hidden}" +
      ".r-mhead{font-size:" + px(38) + ";line-height:1.28;z-index:4}.r-mhead .mark{border-radius:" + px(10) + ";padding:" + px(1) + " " + px(12) + ";-webkit-box-decoration-break:clone}.r-mhead b{font-weight:800}.r-mstack{position:relative;width:100%;flex:1;min-height:0;display:flex;align-items:center;justify-content:center;margin:" + px(8) + " 0}" +
      ".r-mcard{position:absolute;width:" + (tall ? "58%" : px(250)) + ";height:66%;border-radius:" + px(18) + ";background:color-mix(in srgb,var(--card) 78%,var(--edge) 22%);border:" + px(2) + " solid var(--edge);opacity:.62;padding:" + px(16) + ";text-align:left}.r-mcard.hi{background:color-mix(in srgb,var(--card) 84%,var(--hi) 16%);border-color:color-mix(in srgb,var(--hi) 70%,transparent)}.r-mcard i{display:block;height:" + px(9) + ";border-radius:" + px(6) + ";background:currentColor;opacity:.38;margin-bottom:" + px(9) + ";width:86%}.r-mcard i:nth-child(2){width:62%}.r-mcard i:nth-child(3){width:40%}" +
      ".r-mside{position:absolute;right:" + px(14) + ";bottom:" + px(74) + ";display:flex;flex-direction:column;gap:" + px(16) + ";opacity:.5;z-index:4}.r-mside span{display:block;width:" + px(34) + ";height:" + px(34) + "}.r-tile .wave{height:" + px(44) + ";width:78%;gap:" + px(5) + ";z-index:4}.r-tile .wave i{width:" + px(6) + "}" +
      ".panel{width:" + px(tall ? 860 : 700) + ";padding:" + px(44) + "}.show{width:" + (tall ? px(420) : px(800)) + ";height:" + (tall ? px(690) : px(580)) + ";padding:" + px(32) + ";display:flex;flex-direction:column;align-items:center;justify-content:space-between;border-width:" + px(5) + ";box-shadow:0 0 " + px(90) + " " + px(-4) + " var(--hi),0 0 " + px(40) + " var(--edge)}" +
      ".phone .field{font-size:" + px(41) + ";padding-left:" + px(22) + ";padding-right:" + px(12) + "}.label{font-size:" + px(38) + ";font-weight:700;margin:0 0 " + px(12) + " " + px(6) + ";opacity:.85}.field{background:color-mix(in srgb,var(--bg2) 82%,var(--text) 4%);border:" + px(2) + " solid color-mix(in srgb,var(--edge) 55%,transparent);border-radius:" + px(24) + ";min-height:" + px(104) + ";font-size:" + px(44) + ";line-height:1.25;padding:" + px(24) + " " + px(28) + ";font-weight:600;margin-bottom:" + px(30) + ";overflow:hidden}" +
      ".btn{position:relative;overflow:hidden;background:var(--hi);color:var(--hi-text);border-radius:" + px(L === "comic" ? 16 : 60) + ";font-size:" + px(52) + ";text-align:center;padding:" + px(24) + " " + px(40) + ";white-space:nowrap" + (L === "comic" ? ";border:" + px(7) + " solid #111;box-shadow:" + px(9) + " " + px(9) + " 0 #111" : L === "clay" ? ";box-shadow:inset " + px(8) + " " + px(8) + " " + px(16) + " rgba(255,255,255,.4),inset " + px(-8) + " " + px(-10) + " " + px(18) + " rgba(0,0,0,.18)" : "") + "}" +
      ".big-text{font-size:" + px(78) + ";line-height:1.08;letter-spacing:-.02em;text-align:center}.big-text em,.mark{font-style:normal;background:var(--hi);color:var(--hi-text);border-radius:" + px(14) + ";padding:0 " + px(16) + "}.badge,.pill-small{display:inline-block;border:" + px(2.5) + " solid var(--hi);border-radius:" + px(40) + ";font-size:" + px(36) + ";padding:" + px(8) + " " + px(28) + "}.row{display:flex;gap:" + px(18) + ";flex-wrap:wrap;margin-bottom:" + px(28) + "}" +
      ".wave{height:" + px(110) + ";display:flex;gap:" + px(7) + ";justify-content:center;align-items:center}.wave i{width:" + px(9) + ";height:100%;border-radius:" + px(6) + ";background:var(--hi)}.mini{width:100%;height:" + px(12) + ";border-radius:" + px(8) + ";overflow:hidden;background:color-mix(in srgb,var(--edge) 45%,transparent)}.mini i{display:block;height:100%;border-radius:inherit;background:var(--hi);transform-origin:0 0}" +
      ".carousel{width:" + px(tall ? 880 : 900) + ";height:" + px(tall ? 560 : 440) + "}.carousel .card{position:absolute;left:50%;top:0;width:" + px(340) + ";margin-left:" + px(-170) + ";height:" + px(tall ? 470 : 380) + ";padding:" + px(20) + ";display:flex;flex-direction:column;align-items:center;justify-content:space-evenly;text-align:center;font-size:" + px(46) + ";line-height:1.12}.card>span{opacity:var(--words,1)}.dots{position:absolute;left:0;right:0;bottom:" + px(12) + ";display:flex;gap:" + px(14) + ";justify-content:center}.dots i{width:" + px(40) + ";height:" + px(13) + ";border-radius:" + px(9) + "}" +
      ".r-sweep{position:absolute;inset:0;opacity:0;background:linear-gradient(110deg,transparent 40%,rgba(255,255,255,.75) 50%,transparent 60%) 150% 0/250% 100% no-repeat;pointer-events:none}" +
      ".r-bar{position:absolute;left:0;top:0;width:100%;height:" + px(10) + ";background:var(--hi);transform-origin:0 0}.r-mid{position:absolute;left:" + (tall && W !== H ? px(60) : "0") + ";right:" + (tall && W !== H ? px(140) : "0") + ";text-align:center;display:flex;justify-content:center}" +
      ".r-brand{top:" + px(tall ? 316 : 30) + ";font-size:" + px(tall ? 40 : 34) + ";font-weight:700;height:" + px(tall ? 56 : 44) + ";align-items:center}.r-brand img{height:100%}.r-foot{top:" + px(tall ? 1384 : 1032) + ";font-size:" + px(36) + ";font-weight:600;opacity:.82}" +
      ".r-titles{top:" + px(tall ? 382 : 84) + "}.r-title{position:absolute;white-space:nowrap;display:flex;align-items:center;gap:" + px(16) + ";font-size:" + px(tall ? 60 : 56) + ";letter-spacing:-.02em;background:color-mix(in srgb,var(--bg1) 92%,transparent);border:" + px(2) + " solid var(--edge);border-radius:" + px(60) + ";padding:" + px(13) + " " + px(36) + " " + px(13) + " " + px(15) + "}.r-title b{background:var(--hi);color:var(--hi-text);border-radius:" + px(44) + ";padding:" + px(3) + " " + px(26) + "}" +
      ".r-cap{position:absolute;left:" + (tall && W !== H ? px(500) : "50%") + ";top:" + px(tall ? 1262 : 900) + ";height:" + px(90) + ";font-size:" + px(62) + "}.r-line{position:absolute;left:0;white-space:nowrap;display:flex;gap:" + px(8) + ";text-shadow:0 " + px(3) + " " + px(12) + " color-mix(in srgb,var(--bg2) 85%,transparent)}.r-line b{position:relative;padding:" + px(2) + " " + px(12) + ";border-radius:" + px(12) + "}.r-line b.on{background:var(--hi);color:var(--hi-text);text-shadow:none}" +
      ".r-line b.key{outline:" + px(2) + " solid var(--hi);outline-offset:" + px(3) + ";border-radius:0}.r-line u{position:absolute;width:" + px(9) + ";height:" + px(9) + ";background:#fff;border:1px solid #333}.r-line u:nth-of-type(1){left:" + px(-9) + ";top:" + px(-9) + "}.r-line u:nth-of-type(2){right:" + px(-9) + ";top:" + px(-9) + "}.r-line u:nth-of-type(3){left:" + px(-9) + ";bottom:" + px(-9) + "}.r-line u:nth-of-type(4){right:" + px(-9) + ";bottom:" + px(-9) + "}" + frame3d + (box && tall ? ".panel{width:" + px(790) + "}.scene>*{max-width:" + px(810) + "}.scene>.carousel{width:" + px(810) + "}.carousel .card{width:" + px(296) + ";margin-left:" + px(-148) + ";font-size:" + px(41) + "}" : box ? ".scene>*{max-width:" + px(box[2] - box[0] - 120) + "}.scene>.btn{max-width:" + px(860) + "}" : "") + (box && !tall ? ".r-foot{top:" + px(1006) + "}.r-cap{top:" + px(890) + "}" : "");
    document.head.insertBefore(css, document.head.firstChild);
    var back = layer.back = div("inset:0;z-index:0", stage);
    layer.glow = div("left:50%;top:" + (tall ? 42 : 48) + "%;width:" + M * 1.2 + "px;height:" + M * 1.2 + "px;margin:-" + M * 0.6 + "px;border-radius:50%;background:radial-gradient(circle,color-mix(in srgb,var(--edge) 34%,transparent),transparent 66%)", back);
    var floor = div("left:-60%;right:-60%;top:" + (tall ? 61 : 66) + "%;height:" + H * 0.9 + "px;transform-origin:50% 0;transform:perspective(" + M * 0.75 + "px) rotateX(66deg);-webkit-mask-image:linear-gradient(to bottom,transparent 2%,#000 30%)", back), g = M * 0.115;
    layer.grid = floor; floor.style.backgroundImage = "linear-gradient(var(--grid) 2px,transparent 2px),linear-gradient(90deg,var(--grid) 2px,transparent 2px)"; floor.style.backgroundSize = g + "px " + g + "px"; layer.cell = g;
    for (var i = 0; i < 46; i++) { var s = 2 + R.rand(i + 5) * 4; dust.push(div("left:0;top:0;width:" + s + "px;height:" + s + "px;border-radius:50%;background:var(--dust)", back)); }
    if (cfg.grid === false) floor.style.display = "none";
    layer.fly = div("inset:0;z-index:2", stage);
    if (box && W === H) layer.fly.style.display = "none";      // a square video has no room outside the frame
    if (box) {      // flying objects never show inside the large frame: their layers have a hole in its shape, so they pass around or behind it
      var x1 = box[0] * q - 2, y1 = box[1] * q - 2, x2 = box[2] * q + 2, y2 = box[3] * q + 2, rr = (L === "comic" ? 26 : 56) * q, arc = "A" + rr + " " + rr + " 0 0 1 ";
      layer.hole = 'path(evenodd,"M0 0H' + W + "V" + H + "H0ZM" + (x1 + rr) + " " + y1 + "H" + (x2 - rr) + arc + x2 + " " + (y1 + rr) + "V" + (y2 - rr) + arc + (x2 - rr) + " " + y2 + "H" + (x1 + rr) + arc + x1 + " " + (y2 - rr) + "V" + (y1 + rr) + arc + (x1 + rr) + " " + y1 + 'Z")';
      layer.fly.style.clipPath = layer.hole;
    }
    if (box) { layer.frame = document.createElement("div"); layer.frame.className = "r-box"; layer.frame.innerHTML = "<s></s>"; stage.appendChild(layer.frame); }
    layer.inner = box ? div("inset:0;z-index:6;pointer-events:none", stage) : layer.fly; if (box) layer.inner.className = "r-in";     // confetti, inside the frame
    layer.cross = box ? layer.fly : div("inset:0;z-index:50;pointer-events:none", stage);
    var top = document.createElement("div"), h = ""; top.className = "top"; stage.appendChild(top);
    h += '<div class="r-bar"></div>'; if (cfg.brand || cfg.logo) h += '<div class="r-mid r-brand"></div>'; h += '<div class="r-mid r-titles"></div>'; if (cfg.footer) h += '<div class="r-mid r-foot"></div>'; h += '<div class="r-cap"></div>';
    top.innerHTML = h; layer.bar = $(".r-bar", top); layer.titles = $(".r-titles", top); capBox = $(".r-cap", top);
    if (cfg.logo) { var im = new Image(); im.src = cfg.logo; $(".r-brand", top).appendChild(im); } else if (cfg.brand) $(".r-brand", top).textContent = cfg.brand;
    if (cfg.footer) $(".r-foot", top).textContent = cfg.footer;
  }

  /* ---------------------------------------------------------------- start */
  R.start = function (o) {
    var D = root.REEL || {}; cfg = o; W = o.width || D.width || 1080; H = o.height || D.height || 1920; cfg.secs = o.secs || D.secs;
    o.scenes.forEach(function (sc, n) { if (sc.start === undefined && D.scenes && D.scenes[n]) { sc.start = D.scenes[n].start; sc.end = D.scenes[n].end; } if (sc.start === undefined) throw new Error("scene " + (n + 1) + " has no time: load reel-data.js or give start and end"); });
    if (D.scenes && D.scenes.length !== o.scenes.length) throw new Error("reel.json has " + D.scenes.length + " scenes, the page has " + o.scenes.length);
    M = Math.min(W, H); tall = H >= W; R.W = W; R.H = H; if (o.font && o.font !== "Inter" && HOME.indexOf("http") !== 0) loadFont(o.font);
    var stage = $(o.stage || "#stage"), i, j; stage.style.width = W + "px"; stage.style.height = H + "px"; build(stage);
    var names = Object.keys(SHAPES), cols = ["var(--hi)", "var(--edge)"];
    o.scenes.forEach(function (sc, n) {
      sc.node = $(sc.el); sc.hero = $(sc.hero || ".hero", sc.node); if (!sc.node) throw new Error("no element " + sc.el); sc.titleNode = null;
      if (sc.title && sc.title.charAt(0) === "#") sc.titleNode = $(sc.title);
      else if (sc.title) { var tt = sc.titleNode = document.createElement("div"), cut = sc.title.search(/\s*[\u2192\u00b7:|]/), b = document.createElement("b"); tt.className = "r-title"; b.textContent = cut > 0 ? sc.title.slice(0, cut) : sc.title; tt.appendChild(b); if (cut > 0) tt.appendChild(document.createTextNode(sc.title.slice(cut).trim())); layer.titles.appendChild(tt); if (cut <= 0) tt.style.paddingRight = tt.style.paddingLeft; }
      if (sc.big) {                    // the large object never goes missing: a scene without a hero gets one
        if (!sc.hero) { sc.hero = document.createElement("div"); sc.hero.className = "hero"; sc.node.insertBefore(sc.hero, sc.node.firstChild); }
        var bp = sc.bigNode = R.prop(sc.big, M * (tall ? 0.42 : 0.4)); bp.style.position = "relative"; bp.style.margin = "0 auto"; sc.hero.insertBefore(bp, sc.hero.firstChild);
        if (tall && sc.node.children.length > 1) sc.hero.classList.add("plain");       // no reflection behind the words below it
      }
      [].forEach.call(sc.node.querySelectorAll("[data-prop]"), function (c) { var sp = document.createElement("span"); while (c.firstChild) sp.appendChild(c.firstChild); c.appendChild(sp); var ds = parseFloat(c.dataset.size) || (c === sc.hero && !sp.textContent.trim() ? 0.42 : 0.17), pr = R.prop(c.dataset.prop, ds > 2 ? ds * M / 1080 : M * ds); pr.style.position = "relative"; pr.style.transform = "perspective(900px) rotateY(-18deg) rotateX(8deg)"; c.insertBefore(pr, sp); });
      [].forEach.call(sc.node.querySelectorAll(".phone"), function (ph) {          // status bar of a real phone
        if ($(".r-status", ph)) return; var st = document.createElement("div"); st.className = "r-status";
        st.innerHTML = '<span>9:41</span><span class="r-bat"><b style="height:35%"></b><b style="height:55%"></b><b style="height:78%"></b><i></i></span>'.replace(/height:(\d+)%/g, function (x, n) { return "height:" + (17 * M / 1080 * n / 78).toFixed(1) + "px"; });
        ph.insertBefore(st, ph.firstChild);
        var alone = ph; while (alone !== sc.node && alone.parentNode.children.length === 1) alone = alone.parentNode;
        if (alone === sc.node) { ph.classList.add("r-full"); if (sc.hero) sc.hero.classList.add("r-low"); }                       // a phone that is alone in its scene fills the space
      });
      [].forEach.call(sc.node.querySelectorAll(".carousel"), function (c) { if (!$(".dots", c)) { var dd = document.createElement("div"); dd.className = "dots"; for (var q = c.querySelectorAll(".card").length; q--;) dd.appendChild(document.createElement("i")); c.appendChild(dd); } });
      sc.extra = [].slice.call(sc.node.querySelectorAll("[data-fly]"));
      var list = sc.flyers && sc.flyers.length ? sc.flyers : [names[n % names.length], names[(n + 3) % names.length]];
      for (i = 0; i < 5; i++) {        // 5 objects per scene: 3 near the edges, 2 far away behind the card
        var far = i > 2; if (far && layer.box) continue;      // with the large frame, all objects fly outside it
        var size = M * (far ? 0.1 : 0.15 + 0.05 * R.rand(n * 9 + i)), p = R.prop(list[i % list.length], size, cols[(i + n) % 2]);
        if (far) p.style.filter = "blur(" + M * 0.0045 + "px) brightness(.72)";
        p.style.visibility = "hidden"; (far ? layer.inner : layer.fly).appendChild(p); flyers.push({ el: p, sc: sc, n: n, i: i, far: far, seed: n * 17 + i * 5 + 3 });
      }
      if (n) { var c = R.prop(sc.cross || list[0], M * (!layer.box ? 0.4 : tall ? 0.3 : 0.17), cols[n % 2]); c.style.visibility = "hidden"; layer.cross.appendChild(c); crossers.push({ el: c, at: sc.start, dir: n % 2 ? 1 : -1 }); }
    });
    var rgb = getComputedStyle(layer.back.parentNode).color.match(/[\d.]+/g); light = rgb && (+rgb[0] + +rgb[1] + +rgb[2]) < 380 && !/^color/.test(getComputedStyle(layer.back.parentNode).color);   // dark text = light theme
    words = o.captions === false ? [] : (o.words || D.words || []); makePhrases();
    o.scenes.forEach(function (sc, n) { if (n) { base = 0; R.sound(sc.start, "whoosh"); } });
    root.render = frame; var end = o.secs || o.scenes[o.scenes.length - 1].end;
    o.scenes.forEach(function (sc) { sc.texts = [].slice.call(sc.node.querySelectorAll(".btn,.phone .label")); });
    dryRun(end); if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { dryRun(end); });      // measured again with the real fonts
  };

  // long button and label texts get a smaller size instead of being cut
  function fitText(sc) {
    sc.texts.forEach(function (el) {
      if (el._fit === el.textContent + el.clientWidth) return; var size, i, low = 36 * M / 1080; if (el._size === undefined) el._size = el.style.fontSize; el.style.fontSize = el._size; el.style.whiteSpace = "";
      var over = [].filter.call(el.children, function (c) { return c.style.position === "absolute" || c.className === "r-sweep"; }), shown = over.map(function (c) { return c.style.display; }); over.forEach(function (c) { c.style.display = "none"; });      // the cursor and the light are not text
      size = parseFloat(getComputedStyle(el).fontSize); for (i = 0; i < 14 && size > low && el.scrollWidth > el.clientWidth + 1; i++) el.style.fontSize = (size = Math.max(low, size * 0.94)).toFixed(2) + "px";
      if (el.scrollWidth > el.clientWidth + 1) el.style.whiteSpace = "normal";      // never smaller than 36: then it takes two lines
      over.forEach(function (c, q) { c.style.display = shown[q]; }); el._fit = el.textContent + el.clientWidth;
    });
  }
  // parts that are higher or wider than the space between title and captions are made smaller together (measured in the dry run, so the size never jumps)
  function fitScene(sc) {
    var cs = getComputedStyle(sc.node), row = cs.flexDirection.indexOf("row") === 0, w = W - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight), h = H - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom), gap = parseFloat(row ? cs.columnGap : cs.rowGap) || 0, a = -gap, b = 0;
    sc.parts = [].filter.call(sc.node.children, function (e) { var p = getComputedStyle(e); return e.offsetHeight && p.position !== "absolute" && p.position !== "fixed"; });
    sc.parts.forEach(function (e) { a += gap + (row ? e.offsetWidth : e.offsetHeight); b = Math.max(b, row ? e.offsetHeight : e.offsetWidth); });
    sc.fit = Math.max(0.5, Math.min(sc.fit || 1, (row ? w : h) * 0.97 / a, (row ? h * 0.97 : w) / b));
    sc.mid = [parseFloat(cs.paddingLeft) + w / 2, parseFloat(cs.paddingTop) + h / 2];
  }
  function dryRun(end) {
    var x; dry = true; sounds = {}; cfg.scenes.forEach(function (sc) { sc.fit = 1; sc.texts.forEach(function (e) { e._fit = null; }); });
    for (x = 0; x < end; x += 0.25) frame(x);                              // finds page errors early, measures the scenes and collects the sounds
    cfg.scenes.forEach(function (sc) {      // a button nobody presses gets the cursor
      var b = sc.hero && !sc.cursorUsed && $(".btn", sc.hero), d = sc.end - sc.start; if (b && b !== sc.hero) sc.autoCursor = [[b, sc.swapAt !== undefined ? Math.max(0.7, sc.swapAt - 0.15) : Math.max(0.7, d * 0.45), "click"]];
    });
    if (cfg.scenes.some(function (sc) { return sc.autoCursor; })) for (x = 0; x < end; x += 0.25) frame(x);
    dry = false; root.REEL_SOUNDS = Object.keys(sounds).map(function (k) { return sounds[k]; }).sort(function (a, b) { return a[0] - b[0]; });
    frame(0);
  }

  function frame(t) {
    var n = cfg.scenes.length, end = cfg.secs || cfg.scenes[n - 1].end, cy = H * (tall ? 0.44 : 0.5); now = t;
    // parallax: grid slowest, dust and objects in the middle, cards fastest; each cut gives the back layers a small push
    var push = 0; cfg.scenes.forEach(function (sc, i) { if (i) push += R.smooth((t - sc.start + 0.35) / 0.9) * (i % 2 ? -1 : 1); });
    layer.grid.style.backgroundPosition = (push * M * 0.05).toFixed(2) + "px " + (t * M * 0.05 % layer.cell).toFixed(2) + "px";
    layer.glow.style.transform = "translate(" + (push * M * 0.03).toFixed(2) + "px,0) scale(" + (1 + 0.05 * Math.sin(t * 1.2)).toFixed(4) + ")";
    dust.forEach(function (d, i) {
      var sp = 8 + 22 * R.rand(i + 40), x = ((R.rand(i) * W + push * M * 0.09 + Math.sin(t * 0.5 + i) * 14) % W + W) % W, y = ((R.rand(i + 90) * H - t * sp) % H + H) % H;
      d.style.transform = "translate(" + x.toFixed(1) + "px," + y.toFixed(1) + "px)"; d.style.opacity = (0.25 + 0.6 * Math.abs(Math.sin(t * (0.8 + R.rand(i + 7)) + i))).toFixed(3);
    });
    flyers.forEach(function (f) {
      var a = f.n ? f.sc.start - 0.5 : -1.6, b = f.n === n - 1 ? end + 1.4 : f.sc.end + 0.55, k = (t - a) / (b - a), dir = f.i % 3 ? 1 : -1, x, y, r = R.rand(f.seed);
      if (k <= 0 || k >= 1) { f.el.style.visibility = "hidden"; return; }
      var e = 0.5 + 0.5 * (1.7 * (k - 0.5) + 2.4 * Math.pow(k - 0.5, 3) * 2) / 1.15;       // quick at the edges, slow in the middle
      if (tall || f.far) {      // tall: the strips above and below the content; far objects pass behind the card
        x = dir > 0 ? -0.18 * W + e * 1.36 * W : 1.18 * W - e * 1.36 * W;
        y = f.far ? cy + (f.i === 3 ? -1 : 1) * H * (0.1 + 0.05 * r) : H * (f.i === 0 ? 0.075 + 0.02 * r : f.i === 1 ? 0.855 + 0.03 * r : 0.935);
        if (!tall && !f.far) y = 0;
        if (f.i === 2) x -= W * 0.34;                         // the second one follows the first, never on top of it
        y += Math.sin(k * Math.PI * 2 + f.seed) * H * 0.018;
      } else {                  // wide: the left and right sides
        x = W * (f.i === 1 ? 0.95 : 0.05) + Math.sin(k * 5 + f.seed) * W * 0.015; if (f.i === 2) x = W * (layer.box ? 0.95 : 0.86);
        y = (dir > 0 ? -0.2 * H + e * 1.4 * H : 1.2 * H - e * 1.4 * H) - (f.i === 2 ? H * 0.42 : 0);
      }
      place(f.el, x + push * M * (f.far ? 0.05 : 0.14), y + Math.sin(t * 1.6 + f.seed) * 9, f.far ? -160 : -240 * Math.pow(Math.abs(2 * k - 1), 3), Math.sin(t * 0.9 + f.seed) * 22, Math.sin(t * 1.1 + f.seed * 2) * 42 * dir, Math.sin(t * 0.7 + f.seed) * 12);
    });
    if (layer.frame) {                      // a light passes over the frame at every scene change
      var li = 0; cfg.scenes.forEach(function (sc, i) { var a = (t - sc.start + (i ? 0.1 : -0.3)) / 0.9; if (a > 0 && a < 1) li = a; });
      layer.frame.firstChild.style.backgroundPosition = (150 - 200 * li).toFixed(1) + "% 0";
    }
    crossers.forEach(function (c) {
      var k = (t - c.at + 0.42) / 0.84; if (k <= 0 || k >= 1) { c.el.style.visibility = "hidden"; return; }
      if (layer.box) {        // outside the frame: along the bottom (tall) or up one side (wide)
        if (tall) place(c.el, W * (0.5 + c.dir * (k - 0.5) * 1.75), layer.box[3] * M / 1080 + (H - layer.box[3] * M / 1080) * 0.47 - Math.sin(k * Math.PI) * M * 0.03, -200 * Math.pow(Math.abs(2 * k - 1), 2), 14 * Math.cos(k * 5), c.dir * (-70 + 150 * k), c.dir * (-16 + 30 * k));
        else place(c.el, c.dir > 0 ? W * 0.052 : W * 0.948, H * (1.15 - 1.3 * k), -120 * Math.pow(Math.abs(2 * k - 1), 2), c.dir * (-40 + 80 * k), c.dir * (-50 + 110 * k), c.dir * (-16 + 30 * k));
        return;
      }
      place(c.el, W * (0.5 + c.dir * (k - 0.5) * 1.75), cy - Math.sin(k * Math.PI) * M * 0.09 + M * 0.06, 90 - 330 * Math.pow(Math.abs(2 * k - 1), 2), 14 * Math.cos(k * 5), c.dir * (-70 + 150 * k), c.dir * (-16 + 30 * k));
    });
    cfg.scenes.forEach(function (sc, i) {
      var u = t - sc.start, first = i === 0, last = i === n - 1, dir = i % 2 ? 1 : -1, on = (first || u >= -LEAD) && (last || t < sc.end + OUT);
      sc.node.style.visibility = on ? "visible" : "hidden"; sc.node.style.zIndex = 10 + i;
      if (sc.titleNode) { var now = (first || u >= 0) && (last || t < sc.end); sc.titleNode.style.visibility = now ? "visible" : "hidden"; if (now) R.move(sc.titleNode, { s: first ? 1 : 0.72 + 0.28 * R.spring(u + 0.05, { mass: 0.6, stiffness: 280, damping: 18 }) }); }
      if (!on) { [sc.hero].concat(sc.extra).forEach(function (el) { if (el) R.move(el, { show: false }); }); return; }
      base = sc.start; scNow = sc; if (sc.bigNode) { if (!sc.hero.contains(sc.bigNode)) sc.hero.insertBefore(sc.bigNode, sc.hero.firstChild); R.turn(sc.bigNode, t, 24); }
      if (sc.draw) sc.draw(u, t, clamp(u / (sc.end - sc.start), 0, 1), sc.end - sc.start);
      if (sc.autoCursor) R.cursor(sc.hero, u, sc.autoCursor);
      scNow = null; fitText(sc); if (dry) fitScene(sc);
      if (sc.fit < 0.995) sc.parts.forEach(function (e) { R.move(e, { s: sc.fit, x: (e.offsetLeft + e.offsetWidth / 2 - sc.mid[0]) * (sc.fit - 1), y: (e.offsetTop + e.offsetHeight / 2 - sc.mid[1]) * (sc.fit - 1) }); });
      [sc.hero].concat(sc.extra).forEach(function (el, q) {
        if (!el) return;
        var late = q ? parseFloat(el.dataset.fly) || 0 : 0;
        if (first && !q) R.move(el, { s: 0.9 + 0.1 * R.spring(u + 0.12), ry: -10 * (1 - ease(clamp(u / 0.6 + 0.15, 0, 1))) });   // the first frame already shows the hero
        else R.flyIn(el, u, { at: first ? late - 0.1 : late - LEAD, dir: dir, x: q ? W * 0.95 : undefined });
        R.float(el, t, i + q, q ? 7 : 8);
        if (!last && t > sc.end - GO) R.flyOut(el, t, { at: sc.end - GO + q * 0.03, dir: i % 2 ? 1 : -1 });
      });
    });
    if (confettiBits.length && confettiBits._on !== t) confettiBits.forEach(function (b) { b.style.visibility = "hidden"; });
    layer.bar.style.transform = "scaleX(" + clamp(t / end, 0, 1).toFixed(4) + ")"; captions(t); write();
  }
  root.Reel = R;
})(window);
