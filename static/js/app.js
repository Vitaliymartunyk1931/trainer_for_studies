/* Тренажер ЄВІ/ЄВВ — інтерфейсні скрипти */
(function () {
  "use strict";

  /* ---------- Тема ---------- */
  var STORAGE_KEY = "trainer-theme";
  var root = document.documentElement;

  function applyTheme(theme) {
    root.setAttribute("data-theme", theme);
    try { localStorage.setItem(STORAGE_KEY, theme); } catch (e) {}
    document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
      btn.setAttribute(
        "aria-label",
        theme === "dark" ? "Увімкнути світлу тему" : "Увімкнути темну тему"
      );
      var sun = btn.querySelector("[data-icon-sun]");
      var moon = btn.querySelector("[data-icon-moon]");
      if (sun && moon) {
        sun.style.display = theme === "dark" ? "block" : "none";
        moon.style.display = theme === "dark" ? "none" : "block";
      }
    });
  }

  var saved;
  try { saved = localStorage.getItem(STORAGE_KEY); } catch (e) {}
  var prefersDark = window.matchMedia &&
    window.matchMedia("(prefers-color-scheme: dark)").matches;
  applyTheme(saved || (prefersDark ? "dark" : "light"));

  document.addEventListener("click", function (event) {
    var toggle = event.target.closest("[data-theme-toggle]");
    if (!toggle) return;
    applyTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark");
  });

  /* ---------- Мобільне меню ---------- */
  var sidebar = document.querySelector(".sidebar");
  var scrim = document.querySelector(".scrim");

  function closeMenu() {
    if (sidebar) sidebar.classList.remove("is-open");
    if (scrim) scrim.classList.remove("is-open");
  }

  document.addEventListener("click", function (event) {
    if (event.target.closest("[data-menu-toggle]")) {
      if (sidebar) sidebar.classList.toggle("is-open");
      if (scrim) scrim.classList.toggle("is-open");
      return;
    }
    if (event.target.closest(".scrim")) closeMenu();
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") closeMenu();
  });

  /* ---------- Автовідправлення фільтрів ---------- */
  document.querySelectorAll("[data-autosubmit] select").forEach(function (select) {
    select.addEventListener("change", function () {
      select.closest("form").submit();
    });
  });

  /* ---------- Таймер тесту ---------- */
  var timer = document.querySelector("[data-timer]");
  if (timer) {
    var started = parseInt(timer.getAttribute("data-timer"), 10) || 0;
    var tick = function () {
      var seconds = Math.floor(Date.now() / 1000) - started;
      if (seconds < 0) seconds = 0;
      var m = String(Math.floor(seconds / 60)).padStart(2, "0");
      var s = String(seconds % 60).padStart(2, "0");
      timer.textContent = m + ":" + s;
    };
    tick();
    setInterval(tick, 1000);
  }

  /* ---------- Блок причини помилки ---------- */
  var causeBlock = document.querySelector("[data-cause-block]");
  if (causeBlock) {
    var correctKey = causeBlock.getAttribute("data-correct");
    document.querySelectorAll('.choice input[type="radio"]').forEach(function (input) {
      input.addEventListener("change", function () {
        causeBlock.hidden = input.value === correctKey;
      });
    });
  }
})();
