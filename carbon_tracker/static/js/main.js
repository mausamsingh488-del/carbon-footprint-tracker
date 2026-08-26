document.addEventListener("DOMContentLoaded", function () {
  // Init scroll animations
  if (window.AOS) {
    AOS.init({ duration: 700, once: true, offset: 60 });
  }

  // ---- Dark / light mode toggle ----
  const toggleBtn = document.getElementById("themeToggle");
  const root = document.documentElement;
  const icon = toggleBtn ? toggleBtn.querySelector("i") : null;

  function syncIcon() {
    if (!icon) return;
    const theme = root.getAttribute("data-theme");
    icon.className = theme === "dark" ? "fa-solid fa-sun" : "fa-solid fa-moon";
  }
  syncIcon();

  if (toggleBtn) {
    toggleBtn.addEventListener("click", function () {
      const current = root.getAttribute("data-theme") === "dark" ? "dark" : "light";
      const next = current === "light" ? "dark" : "light";
      root.setAttribute("data-theme", next);
      syncIcon();

      fetch("/toggle-theme", {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
      }).catch(() => {});
    });
  }

  // ---- Auto-dismiss flash alerts ----
  document.querySelectorAll(".alert").forEach(function (alertEl) {
    setTimeout(function () {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
      bsAlert.close();
    }, 6000);
  });

  // ---- Password strength indicator (used on register / reset pages) ----
  const pwdInput = document.querySelector("[data-pwd-strength]");
  const pwdBar = document.getElementById("pwdStrengthBar");
  if (pwdInput && pwdBar) {
    pwdInput.addEventListener("input", function () {
      const val = pwdInput.value;
      let score = 0;
      if (val.length >= 8) score++;
      if (/[A-Z]/.test(val)) score++;
      if (/[0-9]/.test(val)) score++;
      if (/[^A-Za-z0-9]/.test(val)) score++;
      const pct = (score / 4) * 100;
      const colors = ["#e74c3c", "#e67e22", "#f1c40f", "#0f9d58"];
      pwdBar.style.width = pct + "%";
      pwdBar.style.background = colors[Math.max(score - 1, 0)];
    });
  }
});
