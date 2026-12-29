(() => {
  "use strict";

  // single-screen layout only applies when JS can hide the inactive panel
  document.documentElement.classList.add("js");

  // uniform fit scaling like lazyexec.dev: fixed 700×768 on desktop, tallest panel on mobile
  const fit = () => {
    const root = document.documentElement;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    if (vw > 760) {
      const z = Math.min(vh / 768, (vw - 16) / 700, 1.6);
      root.style.setProperty("--z", String(Math.max(0.45, Math.round((Math.floor(z * 100) / 100 - 0.01) * 100) / 100)));
      return;
    }
    const wrap = document.querySelector(".wrap");
    if (!wrap) return;
    const panels = [...document.querySelectorAll("[data-panel]")];
    const hidden = panels.map((el) => el.hidden);
    const prevHeight = wrap.style.height;
    const prevMinHeight = wrap.style.minHeight;
    const prevOverflow = root.style.overflowY;
    root.style.overflowY = "hidden";
    wrap.style.height = "auto";
    wrap.style.minHeight = "0";
    let z = 1;
    const target = vh - 1;
    try {
      for (let pass = 0; pass < 4; pass += 1) {
        root.style.setProperty("--z", String(z));
        let height = 0;
        for (const el of panels) {
          for (const p of panels) p.hidden = p !== el;
          height = Math.max(height, wrap.getBoundingClientRect().height);
        }
        if (height <= target || z <= 0.45) break;
        const next = Math.max(0.45, Math.round((Math.floor((z * target) / height * 100) / 100 - 0.01) * 100) / 100);
        if (next >= z) break;
        z = next;
      }
    } finally {
      panels.forEach((el, i) => {
        el.hidden = hidden[i];
      });
      wrap.style.height = prevHeight;
      wrap.style.minHeight = prevMinHeight;
      root.style.overflowY = prevOverflow;
    }
    root.style.setProperty("--z", String(z));
  };
  fit();
  window.addEventListener("resize", fit);
  window.visualViewport?.addEventListener("resize", fit);
  document.fonts?.ready.then(fit);

  /* ---------------------------------------------------------------------
     Hash panels: #about / #projects switch instantly, no reload.
     Without JS both sections simply stay visible in the document.
     --------------------------------------------------------------------- */
  const panels = new Map();
  for (const el of document.querySelectorAll("[data-panel]")) {
    panels.set(el.id, el);
  }
  const navItems = new Map();
  for (const el of document.querySelectorAll("[data-nav]")) {
    navItems.set(el.dataset.nav, el);
  }

  const panelFromHash = () => {
    const id = location.hash.slice(1);
    return panels.has(id) ? id : "about";
  };

  const showPanel = (id, moveFocus) => {
    for (const [pid, el] of panels) {
      el.hidden = pid !== id;
    }
    for (const [pid, link] of navItems) {
      if (pid === id) {
        link.setAttribute("aria-current", "page");
      } else {
        link.removeAttribute("aria-current");
      }
    }
    if (moveFocus) {
      const heading = panels.get(id).querySelector(".display");
      if (heading) heading.focus({ preventScroll: true });
    }
  };

  window.addEventListener("hashchange", () => {
    showPanel(panelFromHash(), true);
  });
  showPanel(panelFromHash(), false);

  /* ---------------------------------------------------------------------
     Banner: four 16-second loops. Weights follow the visitor's local clock.
     00:00 night · 05:00 dawn · 08:00 day · 17:30 dusk · 20:30 night
     Only the current phase and the next phase are ever loaded.
     No motion-preference branch: the banner always animates when it can.
     --------------------------------------------------------------------- */
  const RING = [
    [0, "night"],
    [300, "dawn"],
    [480, "day"],
    [1050, "dusk"],
    [1230, "night"],
    [1440, "night"],
  ];
  const LOOP_SECONDS = 16;

  const phaseWeights = (minutes) => {
    const m = ((minutes % 1440) + 1440) % 1440;
    for (let i = 0; i < RING.length - 1; i += 1) {
      const [t0, p0] = RING[i];
      const [t1, p1] = RING[i + 1];
      if (m >= t0 && m < t1) {
        if (p0 === p1) return { a: p0, b: p0, t: 0 };
        return { a: p0, b: p1, t: (m - t0) / (t1 - t0) };
      }
    }
    return { a: "night", b: "night", t: 0 };
  };

  const minutesNow = () => {
    const now = new Date();
    return now.getHours() * 60 + now.getMinutes() + now.getSeconds() / 60;
  };

  const poster = document.getElementById("banner-poster");
  const videoEls = [
    document.getElementById("banner-video-a"),
    document.getElementById("banner-video-b"),
  ];

  if (poster && videoEls[0] && videoEls[1]) {
    const probe = document.createElement("video");
    const PREFERRED_EXT = probe.canPlayType('video/webm; codecs="vp9"') ? "webm" : "mp4";
    const clipUrl = (phase, ext) => `./assets/banner/${phase}.${ext}`;

    const state = {
      v1: null,
      v2: null,
      low: null,
      high: null,
      t: 0,
      single: true,
      dominant: null,
    };

    const isLive = (v) => Boolean(v && v.ready && !v.failed);

    const paint = () => {
      const lowOk = isLive(state.low);
      const highOk = !state.single && lowOk && isLive(state.high);
      for (const v of [state.v1, state.v2]) {
        const el = v.el;
        el.style.zIndex = v === state.low ? "1" : "2";
        if (v === state.low && lowOk) {
          el.style.opacity = "1";
        } else if (v === state.high && highOk) {
          el.style.opacity = String(state.t);
        } else {
          el.style.opacity = "0";
        }
      }
    };

    const syncClocks = () => {
      if (state.single || !isLive(state.low) || !isLive(state.high)) return;
      const lowEl = state.low.el;
      const highEl = state.high.el;
      const t = lowEl.currentTime % LOOP_SECONDS;
      let diff = Math.abs((highEl.currentTime % LOOP_SECONDS) - t);
      diff = Math.min(diff, LOOP_SECONDS - diff);
      if (diff > 0.12) {
        try {
          highEl.currentTime = t;
        } catch (_) {
          /* metadata not ready yet; the next ready event retries */
        }
      }
    };

    const failVideo = (v, token) => {
      if (v.token !== token) return;
      v.ready = false;
      v.failed = true;
      v.el.style.opacity = "0";
      paint();
    };

    const startPlay = (v, token) => {
      let attempt;
      try {
        attempt = v.el.play();
      } catch (_) {
        failVideo(v, token);
        return;
      }
      if (attempt && typeof attempt.catch === "function") {
        attempt.catch((err) => {
          if (v.token !== token || v.failed) return;
          if (err && err.name === "AbortError") return;
          if (err && err.name === "NotAllowedError") {
            failVideo(v, token);
            return;
          }
          if (!v.triedFallback && PREFERRED_EXT === "webm") {
            switchToMp4(v, token);
            return;
          }
          failVideo(v, token);
        });
      }
    };

    const switchToMp4 = (v, token) => {
      if (v.token !== token) return;
      v.triedFallback = true;
      v.ready = false;
      v.failed = false;
      v.el.style.opacity = "0";
      v.el.src = clipUrl(v.phase, "mp4");
      v.el.load();
      startPlay(v, v.token);
      paint();
    };

    const configure = (v, phase) => {
      v.token += 1;
      v.phase = phase;
      v.ready = false;
      v.failed = false;
      v.triedFallback = false;
      v.el.dataset.phase = phase;
      v.el.style.opacity = "0";
      v.el.src = clipUrl(phase, PREFERRED_EXT);
      v.el.load();
      startPlay(v, v.token);
    };

    const unload = (v) => {
      if (!v || v.phase === null) return;
      v.token += 1;
      v.phase = null;
      v.ready = false;
      v.failed = false;
      delete v.el.dataset.phase;
      v.el.style.opacity = "0";
      v.el.removeAttribute("src");
      v.el.load();
    };

    const makeSlot = (el) => {
      const slot = {
        el,
        phase: null,
        ready: false,
        failed: false,
        triedFallback: false,
        token: 0,
      };
      const ready = () => {
        if (!slot.phase || slot.failed) return;
        slot.ready = true;
        syncClocks();
        paint();
      };
      el.addEventListener("loadedmetadata", ready);
      el.addEventListener("playing", ready);
      el.addEventListener("error", () => {
        if (!slot.phase || slot.failed) return;
        if (!slot.triedFallback && PREFERRED_EXT === "webm") {
          switchToMp4(slot, slot.token);
        } else {
          failVideo(slot, slot.token);
        }
      });
      return slot;
    };

    state.v1 = makeSlot(videoEls[0]);
    state.v2 = makeSlot(videoEls[1]);

    const updateBanner = () => {
      const w = phaseWeights(minutesNow());
      const single = w.a === w.b;
      const dominant = single || w.t < 0.5 ? w.a : w.b;

      if (dominant !== state.dominant) {
        state.dominant = dominant;
        poster.src = clipUrl(dominant, "webp");
      }

      // Reuse whichever element already holds the current dominant phase,
      // so a phase hand-off never blanks the banner while the next loop loads.
      let low;
      let high;
      if (state.v1.phase === w.a) {
        low = state.v1;
        high = state.v2;
      } else if (state.v2.phase === w.a) {
        low = state.v2;
        high = state.v1;
      } else {
        low = state.low || state.v1;
        high = low === state.v1 ? state.v2 : state.v1;
      }
      if (low.phase !== w.a) configure(low, w.a);
      if (single) {
        unload(high);
      } else if (high.phase !== w.b) {
        configure(high, w.b);
      }

      state.low = low;
      state.high = single ? null : high;
      state.single = single;
      state.t = w.t;
      syncClocks();
      paint();
    };

    const scheduleTick = () => {
      const now = new Date();
      const wait = 60000 - (now.getSeconds() * 1000 + now.getMilliseconds()) + 40;
      window.setTimeout(() => {
        updateBanner();
        scheduleTick();
      }, wait);
    };

    document.addEventListener("visibilitychange", () => {
      if (!document.hidden) {
        updateBanner();
        syncClocks();
      }
    });

    updateBanner();
    scheduleTick();
  }
})();
