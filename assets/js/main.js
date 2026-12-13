/* Hyeri Kim — portfolio. Small, dependency-free enhancements (~3 KB). */
(() => {
  const doc = document;
  const root = doc.documentElement;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const scrollTimeline = CSS.supports && CSS.supports("animation-timeline: view()");

  /* ---- Subtitle: scramble-type effect ------------------------------------ */
  const sub = doc.querySelector(".hero__sub");
  if (sub && !reduce) {
    const lines = [...sub.querySelectorAll("[data-line]")];
    const finals = lines.map((l) => l.textContent);
    const glyphs = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#%&*+=/<>";
    const blank = (s) => s.replace(/[^\s]/g, " ");
    lines.forEach((l, i) => (l.textContent = blank(finals[i])));
    const start = performance.now() + 1000;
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
  if (!reduce && "IntersectionObserver" in window) {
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
})();
