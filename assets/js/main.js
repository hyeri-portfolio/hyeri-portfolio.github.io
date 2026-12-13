/* Hyeri Kim — portfolio. Small, dependency-free enhancements. */
(() => {
  const doc = document;
  const root = doc.documentElement;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = matchMedia("(hover: hover) and (pointer: fine)").matches;
  const splash = root.classList.contains("splash");
  const scrollTimeline = CSS.supports && CSS.supports("animation-timeline: view()");
  const SPLASH_GROW = 2700; // ms after the splash starts, keep in sync with style.css
  // The splash clock starts once the tab is visible (HEAD_SCRIPT in build.py sets data-s0).
  const onSplash = (fn) =>
    root.dataset.s0
      ? fn(+root.dataset.s0)
      : doc.addEventListener("splash:start", () => fn(+root.dataset.s0), { once: true });
  const splashTime = () => (root.dataset.s0 ? performance.now() - root.dataset.s0 : 0);

  /* ---- Splash: the small logo follows the cursor until it grows into place */
  if (splash && finePointer) {
    const logo = doc.querySelector(".logo");
    const [bx, by, w, h] = (logo.dataset.box || "0,0,0,0").split(",").map(Number);
    let cx = parseFloat(logo.style.getPropertyValue("--sx")) || 0;
    let cy = parseFloat(logo.style.getPropertyValue("--sy")) || 0;
    let tx = cx;
    let ty = cy;
    let raf = 0;
    const follow = () => {
      raf = 0;
      if (splashTime() > SPLASH_GROW) return;
      cx += (tx - cx) * 0.12;
      cy += (ty - cy) * 0.12;
      logo.style.setProperty("--sx", cx + "px");
      logo.style.setProperty("--sy", cy + "px");
      if (Math.abs(tx - cx) + Math.abs(ty - cy) > 0.2) raf = requestAnimationFrame(follow);
    };
    const onMove = (e) => {
      if (splashTime() > SPLASH_GROW) return removeEventListener("pointermove", onMove);
      tx = e.clientX - w / 2 - bx;
      ty = e.clientY - h / 2 - by;
      if (!raf) raf = requestAnimationFrame(follow);
    };
    addEventListener("pointermove", onMove, { passive: true });
  }

  /* ---- Subtitle: scramble-type effect ------------------------------------ */
  const sub = doc.querySelector(".hero__sub");
  if (sub && !reduce) {
    const lines = [...sub.querySelectorAll("[data-line]")];
    const finals = lines.map((l) => l.textContent);
    const glyphs = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#%&*+=/<>";
    const blank = (s) => s.replace(/[^\s]/g, " ");
    lines.forEach((l, i) => (l.textContent = blank(finals[i])));
    let start = splash ? Infinity : Math.max(performance.now(), 1000);
    if (splash) onSplash((s0) => (start = s0 + 3100));
    const dur = 900;
    const tick = (now) => {
      if (now < start) return requestAnimationFrame(tick);
      sub.classList.add("is-typing");
      const t = Math.min(1, (now - start) / dur);
      lines.forEach((l, i) => {
        const f = finals[i];
        const shown = Math.floor(t * f.length * 1.15);
        let out = "";
        for (let k = 0; k < f.length; k++) {
          const c = f[k];
          if (c === " " || k < shown - 3) out += c;
          else if (k < shown) out += glyphs[(Math.random() * glyphs.length) | 0];
          else out += " ";
        }
        l.textContent = t === 1 ? f : out;
      });
      if (t < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  /* ---- Reveal on scroll ---------------------------------------------------- */
  const startReveal = () => {
    const targets = [...doc.querySelectorAll("[data-reveal]")];
    if (!scrollTimeline) targets.push(...doc.querySelectorAll(".words"));
    const vh = innerHeight;
    // anything already on screen stays put; only content below the fold animates in
    targets.forEach((el) => {
      if (el.getBoundingClientRect().top < vh * 0.92) el.classList.add("is-in");
    });
    root.classList.add("io");
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) {
            e.target.classList.add("is-in");
            io.unobserve(e.target);
          }
        }
      },
      { rootMargin: "0px 0px -12% 0px" }
    );
    targets.forEach((el) => el.classList.contains("is-in") || io.observe(el));
  };
  if (!reduce && "IntersectionObserver" in window) {
    if (splash) onSplash((s0) => setTimeout(startReveal, Math.max(0, s0 + 3100 - performance.now())));
    else startReveal();
  }

  /* ---- Videos: load and play only while visible ------------------------- */
  const vids = doc.querySelectorAll("video[data-src]");
  if (vids.length && "IntersectionObserver" in window) {
    const vio = new IntersectionObserver(
      (entries) => {
        for (const { target: v, isIntersecting } of entries) {
          if (isIntersecting) {
            if (!v.src) v.src = v.dataset.src;
            if (!reduce) v.play().catch(() => {});
          } else if (!v.paused) v.pause();
        }
      },
      { rootMargin: "200px 0px" }
    );
    vids.forEach((v) => vio.observe(v));
  }

  /* ---- Project page: hover preview for "other projects" ----------------- */
  const preview = doc.querySelector(".others__preview");
  if (preview) {
    const imgs = [...preview.children];
    const set = (i) => imgs.forEach((im, k) => im.classList.toggle("is-active", k === i));
    doc.querySelectorAll(".others li a").forEach((a, i) => {
      a.addEventListener("mouseenter", () => set(i));
      a.addEventListener("focus", () => set(i));
    });
    doc.querySelector(".others ul")?.addEventListener("mouseleave", () => set(-1));
  }

  /* ---- Custom cursor: a small dot that inverts what is under it ---------- */
  if (finePointer) {
    const dot = doc.createElement("div");
    dot.className = "cursor";
    dot.setAttribute("aria-hidden", "true");
    doc.body.appendChild(dot);
    let x = -100, y = -100, tx = x, ty = y, raf = 0;
    const step = () => {
      x += (tx - x) * 0.35;
      y += (ty - y) * 0.35;
      dot.style.transform = `translate3d(${x}px,${y}px,0)`;
      raf = Math.abs(tx - x) + Math.abs(ty - y) > 0.1 ? requestAnimationFrame(step) : 0;
    };
    addEventListener(
      "pointermove",
      (e) => {
        if (e.pointerType !== "mouse") return;
        if (!dot.classList.contains("is-on")) {
          x = tx = e.clientX;
          y = ty = e.clientY;
          dot.classList.add("is-on");
        }
        tx = e.clientX;
        ty = e.clientY;
        if (!raf) raf = requestAnimationFrame(step);
      },
      { passive: true }
    );
    doc.addEventListener("mouseout", (e) => e.relatedTarget || dot.classList.remove("is-on"));
  }

  /* ---- Colour controller: try another accent colour live ---------------- */
  if (root.dataset.tune) tune();

  function tune() {
    const KEY = "hk-accent";
    const OPEN = "hk-tune-open";
    const norm = (v) => {
      v = String(v || "").trim().replace(/^#?/, "#");
      if (/^#[0-9a-f]{3}$/i.test(v)) v = "#" + [...v.slice(1)].map((c) => c + c).join("");
      return /^#[0-9a-f]{6}$/i.test(v) ? v.toUpperCase() : null;
    };
    const def = norm(root.dataset.tune) || "#FF2E31";
    const presets = [def, "#FF6A13", "#F2B705", "#18A84B", "#2E5BFF", "#7B3FF2", "#FF4FA3", "#0A0A0A"]
      .filter((c, i, a) => a.indexOf(c) === i)
      .slice(0, 8);
    const ownColour = doc.querySelector(".page[style]"); // a project page with its own colour
    const theme = doc.querySelector('meta[name="theme-color"]');
    const icon = doc.querySelector('link[rel="icon"]');
    const iconHref = icon && icon.href;
    let iconSvg = null, iconTimer = 0;
    let current = norm(root.style.getPropertyValue("--accent")) || def;

    const box = doc.createElement("div");
    box.className = "tune";
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", "Accent colour");
    box.innerHTML =
      `<div class="tune__panel" id="tune-panel">` +
      `<div class="tune__head"><span>Accent colour</span><button type="button" class="tune__reset">Reset</button></div>` +
      `<div class="tune__swatches">${presets
        .map((c) => `<button type="button" class="tune__sw" style="--c:${c}" data-c="${c}" aria-label="${c}"></button>`)
        .join("")}</div>` +
      `<div class="tune__row"><label class="tune__pick" title="Pick any colour"><input type="color" aria-label="Pick any colour"></label>` +
      `<input class="tune__hex" type="text" inputmode="text" maxlength="7" spellcheck="false" autocomplete="off" aria-label="Hex colour">` +
      `<button type="button" class="tune__copy">Copy</button></div></div>` +
      `<button type="button" class="tune__toggle" aria-controls="tune-panel"><i></i><span></span></button>`;
    doc.body.appendChild(box);

    const $ = (sel) => box.querySelector(sel);
    const picker = $('input[type="color"]');
    const hex = $(".tune__hex");
    const label = $(".tune__toggle span");
    const toggle = $(".tune__toggle");
    const swatches = [...box.querySelectorAll(".tune__sw")];

    const setIcon = (c) => {
      if (!icon) return;
      clearTimeout(iconTimer);
      iconTimer = setTimeout(async () => {
        if (c === def) return (icon.href = iconHref);
        try {
          iconSvg = iconSvg || (await fetch(iconHref).then((r) => r.text()));
          icon.href = "data:image/svg+xml," + encodeURIComponent(iconSvg.replace(/#[0-9a-f]{6}/i, c));
        } catch {}
      }, 150);
    };

    const apply = (c, { save = true, typing = false } = {}) => {
      current = c;
      root.style.setProperty("--accent", c);
      if (theme && !ownColour) theme.content = c;
      label.textContent = c;
      picker.value = c.toLowerCase();
      if (!typing) hex.value = c;
      swatches.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.c === c)));
      setIcon(c);
      if (save) {
        try {
          c === def ? localStorage.removeItem(KEY) : localStorage.setItem(KEY, c);
        } catch {}
      }
    };

    const open = (on) => {
      box.classList.toggle("is-open", on);
      toggle.setAttribute("aria-expanded", String(on));
      toggle.setAttribute("aria-label", on ? "Hide colour controls" : "Show colour controls");
      try { localStorage.setItem(OPEN, on ? "1" : "0"); } catch {}
    };

    let stored = null;
    try { stored = localStorage.getItem(OPEN); } catch {}
    open(stored ? stored === "1" : innerWidth >= 810);
    apply(current, { save: false });

    toggle.addEventListener("click", () => open(!box.classList.contains("is-open")));
    swatches.forEach((b) => b.addEventListener("click", () => apply(b.dataset.c)));
    picker.addEventListener("input", () => apply(norm(picker.value)));
    hex.addEventListener("input", () => {
      const c = norm(hex.value);
      if (c) apply(c, { typing: true });
    });
    hex.addEventListener("blur", () => (hex.value = current));
    hex.addEventListener("keydown", (e) => e.key === "Enter" && hex.blur());
    $(".tune__reset").addEventListener("click", () => apply(def));
    const copy = $(".tune__copy");
    copy.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(current);
        copy.textContent = "Copied";
      } catch {
        hex.select();
      }
      setTimeout(() => (copy.textContent = "Copy"), 1200);
    });
  }

  /* ---- WebGL: images flare outward as they reach the bottom of the screen */
  const nodes = [...doc.querySelectorAll("[data-gl]")];
  if (nodes.length && !reduce) {
    const canvas = doc.createElement("canvas");
    canvas.className = "gl";
    canvas.setAttribute("aria-hidden", "true");
    const gl = canvas.getContext("webgl", { alpha: true, premultipliedAlpha: true, antialias: false });
    if (gl) flare(gl, canvas, nodes);
  }

  function flare(gl, canvas, nodes) {
    const VS = `
      attribute vec2 aPos;
      uniform vec4 uRect;
      uniform vec2 uView;
      uniform vec3 uFx;
      varying vec2 vUv;
      void main() {
        vec2 p = uRect.xy + aPos * uRect.zw;
        float t = clamp((p.y - (uView.y - uFx.x)) / uFx.x, 0.0, 1.0);
        float f = t * t * (1.0 + t) * 0.5;
        float cx = uRect.x + uRect.z * 0.5;
        p.x += ((p.x - cx) * uFx.y + (p.x - uView.x * 0.5) * uFx.z) * f;
        vUv = aPos;
        gl_Position = vec4(p.x / uView.x * 2.0 - 1.0, 1.0 - p.y / uView.y * 2.0, 0.0, 1.0);
      }`;
    const FS = `
      #ifdef GL_FRAGMENT_PRECISION_HIGH
      precision highp float;
      #else
      precision mediump float;
      #endif
      uniform sampler2D uTex;
      uniform vec2 uSize;
      uniform vec2 uImg;
      uniform float uRadius;
      uniform float uAlpha;
      uniform vec2 uFocus;
      varying vec2 vUv;
      void main() {
        float rs = uSize.x / uSize.y;
        float ri = uImg.x / uImg.y;
        vec2 sc = rs > ri ? vec2(1.0, ri / rs) : vec2(rs / ri, 1.0);
        vec4 c = texture2D(uTex, vUv * sc + (1.0 - sc) * uFocus);
        vec2 q = abs(vUv * uSize - uSize * 0.5) - (uSize * 0.5 - uRadius);
        float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - uRadius;
        gl_FragColor = c * clamp(0.5 - d, 0.0, 1.0) * uAlpha;
      }`;
    const shader = (type, src) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      return s;
    };
    const prog = gl.createProgram();
    gl.attachShader(prog, shader(gl.VERTEX_SHADER, VS));
    gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return;
    gl.useProgram(prog);

    // a tall strip: the warp only depends on screen y, so two vertices per row are enough
    const ROWS = 48;
    const verts = new Float32Array((ROWS + 1) * 4);
    for (let i = 0; i <= ROWS; i++) verts.set([0, i / ROWS, 1, i / ROWS], i * 4);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, verts, gl.STATIC_DRAW);
    const aPos = gl.getAttribLocation(prog, "aPos");
    gl.enableVertexAttribArray(aPos);
    gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);
    const U = (n) => gl.getUniformLocation(prog, n);
    const u = { rect: U("uRect"), view: U("uView"), fx: U("uFx"), size: U("uSize"), img: U("uImg"), radius: U("uRadius"), alpha: U("uAlpha"), focus: U("uFocus") };
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);

    let vw = 0, vh = 0, dpr = 1, raf = 0, idle = 0, last = "", vel = 0, lastY = scrollY;

    const items = nodes
      .map((el) => ({ el, img: el.querySelector("img"), host: el.closest("[data-reveal], .is-intro") || el,
                      tex: null, w: 0, h: 0, fx: 0.5, fy: 0.5 }))
      .filter((it) => it.img);

    // Textures live only near the viewport and are sized to how big the image is drawn,
    // so a page with dozens of images stays light on GPU memory.
    const upload = (it, r) => {
      const img = it.img;
      if (it.tex || !img.complete || !img.naturalWidth) return false;
      let src = img, w = img.naturalWidth, h = img.naturalHeight;
      const isSvg = /\.svg(\?|#|$)/i.test(img.currentSrc || img.src);
      const max = 2048;
      const target = Math.min(max, Math.max(256, Math.ceil(r.width * dpr * 1.15)));
      if (isSvg || w > target * 1.25 || h > max) {
        const k = Math.min(target / w, max / h, isSvg ? Infinity : 1);
        const c = doc.createElement("canvas");
        c.width = Math.max(1, Math.round(w * k));
        c.height = Math.max(1, Math.round(h * k));
        c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
        src = c; w = c.width; h = c.height;
      }
      const pos = getComputedStyle(img).objectPosition.split(" ").map((v) => (parseFloat(v) || 50) / 100);
      it.fx = pos[0] ?? 0.5;
      it.fy = pos[1] ?? 0.5;
      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
      Object.assign(it, { tex, w, h });
      last = "";
      // hide the DOM image only after the canvas has drawn it once
      requestAnimationFrame(() => requestAnimationFrame(() => it.tex && it.el.classList.add("gl-ready")));
      return true;
    };

    const drop = (it) => {
      gl.deleteTexture(it.tex);
      it.tex = null;
      it.el.classList.remove("gl-ready");
    };

    const resize = () => {
      dpr = Math.min(devicePixelRatio || 1, 2);
      vw = root.clientWidth;
      vh = innerHeight;
      canvas.width = Math.round(vw * dpr);
      canvas.height = Math.round(vh * dpr);
      canvas.style.width = vw + "px";
      canvas.style.height = vh + "px";
      gl.viewport(0, 0, canvas.width, canvas.height);
      last = "";
      kick();
    };

    const frame = () => {
      raf = 0;
      const y = scrollY;
      vel += (y - lastY - vel) * 0.2;
      lastY = y;
      const band = Math.max(140, vh * 0.24);
      const boost = 1 + Math.min(Math.abs(vel) / 70, 0.7);
      let sig = `${vw},${vh},${boost.toFixed(3)}`;
      const draws = [];
      let budget = 2; // texture uploads per frame
      for (const it of items) {
        const r = it.el.getBoundingClientRect();
        if (!r.width) continue;
        if (it.tex && (r.bottom < -vh * 3 || r.top > vh * 4)) drop(it);
        else if (!it.tex && budget && r.bottom > -vh * 1.5 && r.top < vh * 2.5 && upload(it, r)) budget--;
        if (!it.tex || r.bottom < -40 || r.top > vh + 40) continue;
        const a = +getComputedStyle(it.host).opacity;
        const rad = parseFloat(getComputedStyle(it.el).borderTopLeftRadius) || 0;
        sig += `|${r.left.toFixed(1)},${r.top.toFixed(1)},${r.width.toFixed(1)},${r.height.toFixed(1)},${rad.toFixed(1)},${a.toFixed(3)}`;
        if (a > 0.001) draws.push([it, r, rad, a]);
      }
      if (sig !== last) {
        last = sig;
        idle = 0;
        gl.clearColor(0, 0, 0, 0);
        gl.clear(gl.COLOR_BUFFER_BIT);
        gl.uniform2f(u.view, vw, vh);
        gl.uniform3f(u.fx, band, 0.1 * boost, 0.05 * boost);
        for (const [it, r, rad, a] of draws) {
          gl.bindTexture(gl.TEXTURE_2D, it.tex);
          gl.uniform4f(u.rect, r.left, r.top, r.width, r.height);
          gl.uniform2f(u.size, r.width, r.height);
          gl.uniform2f(u.img, it.w, it.h);
          gl.uniform1f(u.radius, Math.min(rad, r.width / 2, r.height / 2));
          gl.uniform1f(u.alpha, a);
          gl.uniform2f(u.focus, it.fx, it.fy);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, (ROWS + 1) * 2);
        }
      } else idle++;
      if (idle < 24) raf = requestAnimationFrame(frame);
    };

    function kick() {
      idle = 0;
      if (!raf) raf = requestAnimationFrame(frame);
    }

    canvas.addEventListener("webglcontextlost", () => {
      items.forEach((it) => it.el.classList.remove("gl-ready"));
      canvas.remove();
      removeEventListener("scroll", kick);
    });

    doc.body.insertBefore(canvas, doc.body.firstChild);
    resize();
    items.forEach((it) => it.img.complete || it.img.addEventListener("load", kick));
    addEventListener("scroll", kick, { passive: true });
    addEventListener("resize", resize);
    for (const t of ["pointerover", "pointerout", "transitionrun", "animationstart"]) doc.addEventListener(t, kick, true);
  }
})();
