// Small enhancements. The site reads fine with scripts off.
(function () {
  'use strict';
  var root = document.documentElement;
  // Interface text in the page's language, set by the layout.
  var T = window.SITE_TEXT || {
    theme_dark: 'Switch to dark theme', theme_light: 'Switch to light theme',
    copy: 'copy', copied: 'copied', entry: 'entry', entries: 'entries'
  };

  // ---- Theme: follows the system until the visitor picks one. ----
  var themeBtn = document.querySelector('[data-theme-toggle]');
  function currentTheme() {
    var set = root.getAttribute('data-theme');
    if (set) return set;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  function labelTheme() {
    if (!themeBtn) return;
    var next = currentTheme() === 'dark' ? 'light' : 'dark';
    var label = next === 'dark' ? T.theme_dark : T.theme_light;
    themeBtn.setAttribute('aria-label', label);
    themeBtn.title = label;
  }
  if (themeBtn) {
    labelTheme();
    themeBtn.addEventListener('click', function () {
      var next = currentTheme() === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('theme', next); } catch (e) {}
      labelTheme();
    });
  }

  // ---- Email: assembled only when asked for. ----
  function fillEmail(panel) {
    var el = panel.querySelector('[data-email]');
    if (!el || el.getAttribute('data-done')) return;
    var address = el.getAttribute('data-u') + '@' + el.getAttribute('data-d');
    el.textContent = address;
    el.setAttribute('data-done', '1');
    var link = panel.querySelector('[data-email-link]');
    if (link) { link.href = 'mailto:' + address; link.hidden = false; }
    var copy = panel.querySelector('[data-email-copy]');
    if (copy && navigator.clipboard) {
      copy.hidden = false;
      copy.addEventListener('click', function () {
        navigator.clipboard.writeText(address).then(function () {
          copy.textContent = T.copied;
          setTimeout(function () { copy.textContent = T.copy; }, 1500);
        });
      });
    }
  }
  Array.prototype.forEach.call(document.querySelectorAll('[data-email-toggle]'), function (btn) {
    var panel = document.getElementById(btn.getAttribute('aria-controls'));
    if (!panel) return;
    btn.addEventListener('click', function () {
      var open = !panel.classList.contains('open');
      if (open) fillEmail(panel);
      panel.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      var label = btn.getAttribute(open ? 'data-label-hide' : 'data-label-show');
      if (label) btn.textContent = label;
    });
  });

  // ---- Publications: search and filter by type. ----
  var search = document.getElementById('pub-search');
  var filterBtns = document.querySelectorAll('[data-filter]');
  if (search && filterBtns.length) {
    var pubs = Array.prototype.map.call(document.querySelectorAll('.pub'), function (el) {
      return { el: el, type: el.getAttribute('data-type'), text: el.textContent.toLowerCase() };
    });
    var years = document.querySelectorAll('.pub-year');
    var empty = document.getElementById('pub-empty');
    var kind = 'all';

    var apply = function () {
      var q = search.value.trim().toLowerCase();
      var counts = { all: 0 };
      var shown = 0;
      pubs.forEach(function (p) {
        var matches = !q || p.text.indexOf(q) !== -1;
        if (matches) { counts.all++; counts[p.type] = (counts[p.type] || 0) + 1; }
        var visible = matches && (kind === 'all' || p.type === kind);
        p.el.hidden = !visible;
        if (visible) shown++;
      });
      Array.prototype.forEach.call(filterBtns, function (b) {
        var id = b.getAttribute('data-filter');
        b.setAttribute('aria-pressed', id === kind ? 'true' : 'false');
        var c = b.querySelector('[data-count]');
        if (c) c.textContent = counts[id] || 0;
      });
      Array.prototype.forEach.call(years, function (y) {
        var n = y.querySelectorAll('.pub:not([hidden])').length;
        y.hidden = n === 0;
        var c = y.querySelector('[data-year-count]');
        if (c) c.textContent = n + ' ' + (n === 1 ? T.entry : T.entries);
      });
      if (empty) empty.hidden = shown !== 0;
    };

    search.addEventListener('input', apply);
    Array.prototype.forEach.call(filterBtns, function (b) {
      b.addEventListener('click', function () { kind = b.getAttribute('data-filter'); apply(); });
    });
  }
})();
