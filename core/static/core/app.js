(() => {
  "use strict";

  /* ---- Mobile sidebar: slide-in + backdrop overlay ---- */
  const menu = document.querySelector("#menu");
  const sidebar = document.querySelector(".sidebar");
  let overlay = document.querySelector(".sidebar-overlay");
  if (!overlay && sidebar) {
    overlay = document.createElement("div");
    overlay.className = "sidebar-overlay";
    document.body.appendChild(overlay);
  }
  function closeSidebar() {
    sidebar?.classList.remove("open");
    overlay?.classList.remove("show");
  }
  function openSidebar() {
    sidebar?.classList.add("open");
    overlay?.classList.add("show");
  }
  menu?.addEventListener("click", () => {
    sidebar?.classList.contains("open") ? closeSidebar() : openSidebar();
  });
  overlay?.addEventListener("click", closeSidebar);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeSidebar();
  });
  document.querySelectorAll(".sidebar a").forEach((a) => a.addEventListener("click", closeSidebar));

  /* ---- Mark the current nav link active (adds a subtle animated indicator) ---- */
  const here = window.location.pathname;
  document.querySelectorAll(".sidebar nav a").forEach((a) => {
    const href = a.getAttribute("href");
    if (href && href !== "/" && here.startsWith(href)) a.classList.add("active");
  });

  /* ---- Theme toggle: light / dark, persisted ---- */
  const root = document.documentElement;
  const stored = localStorage.getItem("theme");
  if (stored === "light" || stored === "dark") root.setAttribute("data-theme", stored);
  document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const current = root.getAttribute("data-theme") ||
        (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
      const next = current === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      localStorage.setItem("theme", next);
    });
  });

  /* ---- Button ripple: a small tactile click feedback ---- */
  document.querySelectorAll("button, .action").forEach((el) => {
    el.addEventListener("click", function (e) {
      if (this.disabled) return;
      const rect = this.getBoundingClientRect();
      const size = Math.max(rect.width, rect.height);
      const ripple = document.createElement("span");
      ripple.className = "ripple";
      ripple.style.width = ripple.style.height = size + "px";
      ripple.style.left = (e.clientX - rect.left - size / 2) + "px";
      ripple.style.top = (e.clientY - rect.top - size / 2) + "px";
      this.appendChild(ripple);
      setTimeout(() => ripple.remove(), 600);
    });
  });

  /* ---- Scroll-reveal: fades sections in as they enter the viewport ---- */
  const revealables = document.querySelectorAll(".card, .stats > *, table, .reveal");
  if ("IntersectionObserver" in window && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    revealables.forEach((el) => el.classList.add("reveal"));
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("in-view");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -40px 0px" }
    );
    revealables.forEach((el) => io.observe(el));
    // Anything already in view on load (above the fold) should just be visible,
    // not wait for a scroll event that may never come.
    requestAnimationFrame(() => {
      revealables.forEach((el) => {
        const r = el.getBoundingClientRect();
        if (r.top < window.innerHeight) el.classList.add("in-view");
      });
    });
  }

  /* ---- Toasts: auto-dismiss Django messages after a few seconds ---- */
  document.querySelectorAll(".messages .notice").forEach((n, i) => {
    n.style.animationDelay = i * 70 + "ms";
    setTimeout(() => {
      n.style.transition = "opacity 300ms ease, transform 300ms ease";
      n.style.opacity = "0";
      n.style.transform = "translateX(24px)";
      setTimeout(() => n.remove(), 320);
    }, 5200 + i * 300);
  });

  /* ---- Top loading bar: gives instant feedback on navigation/form submit ---- */
  let bar = document.querySelector("#pagebar");
  if (!bar) {
    bar = document.createElement("div");
    bar.id = "pagebar";
    document.body.prepend(bar);
  }
  function startBar() { bar.classList.add("loading"); }
  document.querySelectorAll("a[href]:not([target]):not([href^='#']):not([href^='mailto']):not([href^='tel'])")
    .forEach((a) => a.addEventListener("click", startBar));
  document.querySelectorAll("form").forEach((f) => f.addEventListener("submit", startBar));
  window.addEventListener("pageshow", () => bar.classList.remove("loading"));

  /* ---- Existing attendance quick-set-all-status helper ---- */
  document.querySelectorAll("[data-set-status]").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll("select.status").forEach((select) => {
        select.value = button.dataset.setStatus;
      });
    });
  });
})();
