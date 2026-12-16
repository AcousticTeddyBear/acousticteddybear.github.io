(function () {
  'use strict';
  var root = document.documentElement;
  var KEY = 'sealion6-theme';
  var mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;

  /* ---------- Theme ---------- */
  function getPref() {
    try { return localStorage.getItem(KEY) || 'auto'; } catch (e) { return 'auto'; }
  }
  function setPref(v) {
    try { localStorage.setItem(KEY, v); } catch (e) {}
    apply();
  }
  function effective(pref) {
    if (pref === 'light' || pref === 'dark') return pref;
    return mq && mq.matches ? 'dark' : 'light';
  }
  function apply() {
    var pref = getPref();
    var eff = effective(pref);
    root.setAttribute('data-theme', eff);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', eff === 'dark' ? '#0E1519' : '#FFFFFF');
    document.querySelectorAll('[data-theme-toggle]').forEach(function (b) {
      b.setAttribute('aria-label', eff === 'dark' ? 'Switch to light mode' : 'Switch to dark mode');
      b.querySelector('.i-moon').style.display = eff === 'dark' ? 'none' : '';
      b.querySelector('.i-sun').style.display = eff === 'dark' ? '' : 'none';
    });
    document.querySelectorAll('[data-theme-set]').forEach(function (b) {
      b.setAttribute('aria-checked', b.getAttribute('data-theme-set') === pref ? 'true' : 'false');
    });
  }
  if (mq) {
    var onChange = function () { if (getPref() === 'auto') apply(); };
    if (mq.addEventListener) mq.addEventListener('change', onChange); else if (mq.addListener) mq.addListener(onChange);
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-theme-toggle]');
    if (t) { setPref(effective(getPref()) === 'dark' ? 'light' : 'dark'); return; }
    var s = e.target.closest('[data-theme-set]');
    if (s) { setPref(s.getAttribute('data-theme-set')); }
  });
  apply();

  /* ---------- Sections: open from hash, chips ---------- */
  function openFromHash(scroll) {
    var id = decodeURIComponent(location.hash.slice(1));
    if (!id || id === 'search') return;
    var el = document.getElementById(id);
    if (el && el.tagName === 'DETAILS') {
      el.open = true;
      if (scroll) el.scrollIntoView({ block: 'start' });
    }
    document.querySelectorAll('.chip').forEach(function (c) {
      c.classList.toggle('on', c.getAttribute('href') === '#' + id);
    });
  }
  window.addEventListener('hashchange', function () { openFromHash(true); });
  if (location.hash) { openFromHash(true); }
  document.querySelectorAll('.chip').forEach(function (c) {
    c.addEventListener('click', function (e) {
      var id = c.getAttribute('href').slice(1);
      var el = document.getElementById(id);
      if (!el) return;
      e.preventDefault();
      el.open = true;
      history.replaceState(null, '', '#' + id);
      document.querySelectorAll('.chip').forEach(function (x) { x.classList.toggle('on', x === c); });
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });

  /* ---------- Image zoom ---------- */
  var lb = document.getElementById('lightbox');
  if (lb) {
    var lbImg = lb.querySelector('img');
    var lbCap = lb.querySelector('.lb-cap');
    var view = lb.querySelector('.lb-view');
    var scale = 1;
    var setScale = function (s) {
      scale = Math.max(1, Math.min(4, s));
      lbImg.style.width = (scale * Math.min(view.clientWidth, lbImg.naturalWidth || view.clientWidth)) + 'px';
    };
    var lastFocus = null;
    document.addEventListener('click', function (e) {
      var z = e.target.closest('.zoom');
      if (!z) return;
      var img = z.querySelector('img');
      lastFocus = z;
      lbImg.src = img.getAttribute('src');
      lbImg.alt = img.alt;
      var cap = z.parentNode.querySelector('figcaption');
      lbCap.textContent = cap ? cap.textContent : img.alt;
      lb.hidden = false;
      document.body.style.overflow = 'hidden';
      var go = function () { setScale(1); view.scrollTop = 0; view.scrollLeft = 0; };
      if (lbImg.complete) go(); else lbImg.onload = go;
      lb.querySelector('[data-close]').focus();
    });
    var close = function () {
      lb.hidden = true;
      document.body.style.overflow = '';
      if (lastFocus) lastFocus.focus();
    };
    lb.querySelector('[data-close]').addEventListener('click', close);
    lb.querySelector('[data-in]').addEventListener('click', function () { setScale(scale + 1); });
    lb.querySelector('[data-out]').addEventListener('click', function () { setScale(scale - 1); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !lb.hidden) close(); });
    window.addEventListener('resize', function () { if (!lb.hidden) setScale(scale); });
  }

  /* ---------- Search (home page) ---------- */
  var q = document.getElementById('q');
  if (q) {
    var results = document.getElementById('results');
    var homeContent = document.getElementById('homeContent');
    var clearBtn = document.getElementById('clear');
    var index = null;
    var load = function () {
      if (index) return Promise.resolve(index);
      return fetch('assets/search.json').then(function (r) { return r.json(); }).then(function (d) { index = d; return d; });
    };
    var esc = function (s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    var norm = function (s) { return s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); };
    // One pass over the plain text, so no search word can match inside a tag added for another.
    var highlight = function (text, terms) {
      var words = terms.filter(Boolean).sort(function (a, b) { return b.length - a.length; })
        .map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); });
      if (!words.length) return esc(text);
      return text.split(new RegExp('(' + words.join('|') + ')', 'ig')).map(function (part, i) {
        return i % 2 ? '<mark>' + esc(part) + '</mark>' : esc(part);
      }).join('');
    };
    var snippet = function (text, terms) {
      var n = norm(text), pos = -1;
      for (var i = 0; i < terms.length; i++) { pos = n.indexOf(terms[i]); if (pos >= 0) break; }
      if (pos < 0) pos = 0;
      var start = Math.max(0, pos - 50);
      var s = text.slice(start, start + 150);
      return (start > 0 ? '…' : '') + s + (start + 150 < text.length ? '…' : '');
    };
    var run = function () {
      var raw = q.value.trim();
      clearBtn.hidden = !raw;
      if (!raw) { results.hidden = true; homeContent.hidden = false; return; }
      load().then(function (idx) {
        var terms = norm(raw).split(/\s+/).filter(Boolean);
        var hits = [];
        idx.forEach(function (it) {
          var hay = norm(it.title + ' ' + it.text);
          var title = norm(it.title);
          var ok = terms.every(function (t) { return hay.indexOf(t) >= 0 || hay.indexOf(t.replace(/s$/, '')) >= 0; });
          if (!ok) return;
          var score = 0;
          terms.forEach(function (t) { if (title.indexOf(t) >= 0) score += 5; score += hay.split(t).length - 1; });
          hits.push({ it: it, score: score });
        });
        hits.sort(function (a, b) { return b.score - a.score; });
        homeContent.hidden = true;
        results.hidden = false;
        if (!hits.length) {
          results.innerHTML = '<div class="empty">No matches for “' + esc(raw) + '”. Try another word, like tire, charge or light.</div>';
          return;
        }
        var groups = {}, order = [];
        hits.forEach(function (h) {
          var p = h.it.pageTitle;
          if (!groups[p]) { groups[p] = []; order.push(p); }
          groups[p].push(h.it);
        });
        var pages = order.length;
        var html = '<div class="count" role="status">' + hits.length + ' result' + (hits.length > 1 ? 's' : '') + ' on ' + pages + ' page' + (pages > 1 ? 's' : '') + '</div>';
        order.forEach(function (p) {
          html += '<div class="group"><h3>' + esc(p) + '</h3><div class="list">';
          groups[p].forEach(function (it) {
            html += '<a href="' + it.url + '"><b>' + highlight(it.title, terms) + '</b><span>' + highlight(snippet(it.text, terms), terms) + '</span></a>';
          });
          html += '</div></div>';
        });
        results.innerHTML = html;
      });
    };
    q.addEventListener('input', run);
    clearBtn.addEventListener('click', function () { q.value = ''; run(); q.focus(); });
    if (location.hash === '#search') { setTimeout(function () { q.focus(); }, 50); }
  }

  /* ---------- Offline (service worker) ---------- */
  var pill = document.getElementById('offline');
  var setPill = function (ready) {
    if (!pill) return;
    pill.classList.toggle('pending', !ready);
    pill.lastChild.textContent = ready ? 'Offline ready' : 'Saving for offline…';
  };
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
    setPill(!!navigator.serviceWorker.controller);
    navigator.serviceWorker.register('sw.js').then(function (reg) {
      var check = function () {
        if (reg.active) setPill(true);
      };
      if (reg.installing) reg.installing.addEventListener('statechange', function (e) { if (e.target.state === 'activated') setPill(true); });
      check();
    }).catch(function () { if (pill) pill.hidden = true; });
  } else if (pill) {
    pill.hidden = true;
  }
})();
