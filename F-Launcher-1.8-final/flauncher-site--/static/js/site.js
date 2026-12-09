/* F Launcher — public site interactions */
(function () {
  'use strict';

  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- theme ---------- */
  var root = document.documentElement;
  try {
    var saved = localStorage.getItem('fl-theme');
    if (saved) root.setAttribute('data-theme', saved);
  } catch (e) {}

  function syncThemeIcon() {
    var light = root.getAttribute('data-theme') === 'light';
    var use = document.querySelector('#themeIcon use');
    if (use) use.setAttribute('href', light ? '#i-sun' : '#i-moon');
  }
  function toggleTheme() {
    var next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
    root.setAttribute('data-theme', next);
    try { localStorage.setItem('fl-theme', next); } catch (e) {}
    syncThemeIcon();
  }
  syncThemeIcon();
  ['themeBtn', 'themeBtn2'].forEach(function (id) {
    var el = document.getElementById(id);
    if (el) el.addEventListener('click', toggleTheme);
  });

  /* ---------- header ---------- */
  var hdr = document.getElementById('hdr');
  function onScroll() {
    if (hdr) hdr.classList.toggle('scrolled', window.scrollY > 12);
    if (window.scrollY < 240) {
      document.querySelectorAll('.nav a.active').forEach(function (a) { a.classList.remove('active'); });
    }
  }
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  /* ---------- mobile nav ---------- */
  var burger = document.getElementById('burger');
  if (burger) {
    burger.addEventListener('click', function () {
      var open = document.body.classList.toggle('nav-open');
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
      burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    });
    document.querySelectorAll('.mobile-nav a').forEach(function (a) {
      a.addEventListener('click', function () {
        document.body.classList.remove('nav-open');
        burger.setAttribute('aria-expanded', 'false');
      });
    });
  }

  /* ---------- feature tabs ---------- */
  var TABS = window.__TABS__ || [];
  var tabs = Array.prototype.slice.call(document.querySelectorAll('.tab'));
  var panelCopy = document.getElementById('panelCopy');

  function paint(key) {
    var d = TABS.filter(function (t) { return String(t.id) === String(key); })[0];
    if (!d || !panelCopy) return;
    var checks = (d.checks || []).map(function (c) {
      return '<li><svg aria-hidden="true"><use href="#i-check"/></svg><span></span></li>';
    });
    panelCopy.innerHTML =
      '<h3 class="h3"></h3><p></p><ul class="checks">' + checks.join('') + '</ul><div class="panel-stats"></div>';
    panelCopy.querySelector('h3').textContent = d.h || '';
    panelCopy.querySelector('p').textContent = d.p || '';
    panelCopy.querySelectorAll('.checks span').forEach(function (s, i) {
      s.textContent = (d.checks || [])[i] || '';
    });
    var ps = panelCopy.querySelector('.panel-stats');
    (d.chips || []).forEach(function (c) {
      var el = document.createElement('span');
      el.className = 'chip';
      el.textContent = c;
      ps.appendChild(el);
    });
    panelCopy.classList.remove('fade-swap');
    void panelCopy.offsetWidth;
    panelCopy.classList.add('fade-swap');

    var mock = d.mock || {};
    var tag = document.getElementById('appTag');
    var title = document.getElementById('appTitle');
    var meta = document.getElementById('appMeta');
    var launch = document.getElementById('appLaunch');
    if (tag) tag.textContent = mock.tag || '';
    if (title) title.textContent = mock.title || '';
    if (meta) meta.textContent = mock.meta || '';
    if (launch) launch.innerHTML = '<svg aria-hidden="true"><use href="#i-cursor"/></svg> ' + (mock.action || '');

    document.querySelectorAll('.app-rail .r').forEach(function (r) {
      r.classList.toggle('on', r.getAttribute('data-rail') === String(key));
    });
  }

  tabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      tabs.forEach(function (t) { t.setAttribute('aria-selected', 'false'); });
      tab.setAttribute('aria-selected', 'true');
      paint(tab.getAttribute('data-tab'));
    });
  });

  /* ---------- toast / copy IP ---------- */
  var toast = document.getElementById('toast');
  var toastTimer;
  function say(msg) {
    if (!toast) return;
    toast.textContent = msg;
    toast.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toast.classList.remove('on'); }, 1800);
  }
  document.addEventListener('click', function (e) {
    var btn = e.target.closest ? e.target.closest('.srv-ip') : null;
    if (!btn) return;
    var ip = btn.getAttribute('data-ip');
    function done() {
      btn.classList.add('copied');
      say(ip + ' copied');
      setTimeout(function () { btn.classList.remove('copied'); }, 1600);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(ip).then(done, done);
    } else { done(); }
  });

  /* ---------- counters ---------- */
  function runCounter(el) {
    var target = parseFloat(el.getAttribute('data-count'));
    var suffix = el.getAttribute('data-suffix') || '';
    if (reduce || isNaN(target)) { el.textContent = target + suffix; return; }
    var start = performance.now(), dur = 1100;
    el.textContent = '0' + suffix;
    function step(t) {
      var p = Math.min(1, (t - start) / dur);
      var eased = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(target * eased) + suffix;
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  /* ---------- reveal + counters ---------- */
  var reveals = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        en.target.classList.add('in');
        io.unobserve(en.target);
        en.target.querySelectorAll('[data-count]').forEach(runCounter);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add('in'); });
    document.querySelectorAll('[data-count]').forEach(runCounter);
  }

  /* ---------- scrollspy ---------- */
  var navLinks = Array.prototype.slice.call(document.querySelectorAll('.nav a[href^="/#"]'));
  var spy = navLinks.map(function (a) { return document.querySelector(a.getAttribute('href').slice(1)); }).filter(Boolean);
  if (spy.length && 'IntersectionObserver' in window) {
    var spyIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        navLinks.forEach(function (a) {
          a.classList.toggle('active', a.getAttribute('href') === '/#' + en.target.id);
        });
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    spy.forEach(function (s) { spyIO.observe(s); });
  }

  /* ---------- hero parallax ---------- */
  var art = document.querySelector('.hero-art-inner');
  var hero = document.querySelector('.hero');
  if (art && hero && !reduce && window.matchMedia('(hover: hover)').matches) {
    hero.addEventListener('mousemove', function (e) {
      var r = hero.getBoundingClientRect();
      var x = (e.clientX - r.left) / r.width - 0.5;
      var y = (e.clientY - r.top) / r.height - 0.5;
      art.style.transform = 'translate3d(' + (x * 12).toFixed(2) + 'px,' + (y * 10).toFixed(2) + 'px,0)';
    });
    hero.addEventListener('mouseleave', function () { art.style.transform = ''; });
  }
})();

/* ---------- legal pages: highlight the section you are reading ---------- */
(function () {
  var toc = document.querySelector('.legal-toc');
  if (!toc) return;
  var links = [].slice.call(toc.querySelectorAll('a[href^="#"]'));
  var secs = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); });
  if (!secs.length || !('IntersectionObserver' in window)) return;

  var current = 0;
  var mark = function (i) {
    links.forEach(function (a, n) { a.classList.toggle('is-on', n === i); });
  };
  mark(0);

  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      var i = secs.indexOf(e.target);
      if (i < 0) return;
      if (e.isIntersecting && e.intersectionRatio > 0.02) { current = i; mark(i); }
    });
  }, { rootMargin: '-96px 0px -55% 0px', threshold: [0.02, 0.4] });

  secs.forEach(function (s) { if (s) io.observe(s); });

  links.forEach(function (a, i) {
    a.addEventListener('click', function () { mark(i); });
  });
})();
