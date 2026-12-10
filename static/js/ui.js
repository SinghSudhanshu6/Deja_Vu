/* Déjà Vu - interface behaviour (no dependencies) */
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /* live UTC clock in the top bar */
  var clock = $('#clock');
  function tick() { if (clock) clock.textContent = new Date().toISOString().slice(11, 19) + ' UTC'; }
  tick(); setInterval(tick, 1000);

  /* active nav link = longest matching path prefix */
  var links = $$('.side nav a'), best = null;
  links.forEach(function (a) {
    var h = a.getAttribute('href');
    if ((location.pathname === h || (h !== '/' && location.pathname.indexOf(h) === 0)) && (!best || h.length > best.getAttribute('href').length)) best = a;
  });
  if (best) best.classList.add('active');

  /* mobile menu */
  var menu = $('#menuBtn'), side = $('#side');
  if (menu && side) menu.addEventListener('click', function () { side.classList.toggle('open'); });

  /* cursor glow inside cards, subtle 3D tilt on stat cards */
  document.addEventListener('pointermove', function (e) {
    var c = e.target.closest && e.target.closest('.card');
    if (!c) return;
    var r = c.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    c.style.setProperty('--mx', x + 'px'); c.style.setProperty('--my', y + 'px');
    if (!reduce && c.classList.contains('stat')) {
      c.style.transform = 'perspective(700px) rotateX(' + ((y / r.height - 0.5) * -10).toFixed(2) + 'deg) rotateY(' + ((x / r.width - 0.5) * 12).toFixed(2) + 'deg) translateZ(6px)';
    }
  }, { passive: true });
  $$('.stat').forEach(function (c) { c.addEventListener('pointerleave', function () { c.style.transform = ''; }); });

  /* shockwave through the 3D scene on any button click */
  document.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('.btn,button')) window.dispatchEvent(new CustomEvent('cyber:pulse'));
  });

  /* count-up numbers */
  $$('.stat b').forEach(function (el) {
    var txt = el.textContent.trim(), m = txt.match(/^(-?\d+(?:\.\d+)?)(%?)$/);
    if (!m || reduce) return;
    var end = parseFloat(m[1]), dec = (m[1].split('.')[1] || '').length, t0 = performance.now(), dur = 1100;
    (function step(now) {
      var k = Math.min((now - t0) / dur, 1), e = 1 - Math.pow(1 - k, 3);
      el.textContent = (end * e).toFixed(dec) + m[2];
      if (k < 1) requestAnimationFrame(step);
    })(t0);
  });

  /* ring gauges + bar charts fill in once the page is up */
  requestAnimationFrame(function () { setTimeout(function () {
    $$('.ring').forEach(function (r) {
      var pct = Math.max(0, Math.min(100, parseFloat(r.dataset.pct) || 0));
      $('.fg', r).style.strokeDashoffset = 326.7 * (1 - pct / 100);
    });
    var bars = $$('.bar'), max = Math.max.apply(null, bars.map(function (b) { return parseFloat(b.dataset.v) || 0; }).concat([1]));
    bars.forEach(function (b) { $('.track i', b).style.width = ((parseFloat(b.dataset.v) || 0) / max * 100) + '%'; });
  }, 120); });
  $$('.bar .t').forEach(function (t) { t.textContent = t.textContent.replace(/_/g, ' '); });

  /* headline decode effect on load */
  var h1 = $('main h1');
  if (h1 && !reduce && h1.textContent.trim().length <= 28) {
    var final = h1.textContent, glyphs = '01<>/#%$ABCDEF', s0 = performance.now(), dur = 600;
    var id = setInterval(function () {
      var k = (performance.now() - s0) / dur;
      if (k >= 1) { clearInterval(id); h1.textContent = final; return; }
      h1.textContent = final.split('').map(function (c, i) {
        return c === ' ' || i < k * final.length ? c : glyphs[Math.floor(Math.random() * glyphs.length)];
      }).join('');
    }, 32);
  }

  /* live search box on long tables */
  $$('main table').forEach(function (tbl) {
    var rows = $$('tr', tbl).slice(1);
    if (rows.length < 6) return;
    var bar = document.createElement('div'); bar.className = 'tfilter';
    bar.innerHTML = '<input type="search" placeholder="Filter rows..." aria-label="Filter rows"><span></span>';
    tbl.parentNode.insertBefore(bar, tbl);
    var inp = $('input', bar), count = $('span', bar);
    inp.addEventListener('input', function () {
      var q = inp.value.trim().toLowerCase(), shown = 0;
      rows.forEach(function (r) { var ok = !q || r.textContent.toLowerCase().indexOf(q) > -1; r.style.display = ok ? '' : 'none'; if (ok) shown++; });
      count.textContent = q ? shown + ' of ' + rows.length : '';
    });
  });

  /* flash messages fade out */
  $$('.msg').forEach(function (m) { setTimeout(function () { m.style.opacity = 0; setTimeout(function () { m.remove(); }, 700); }, 7000); });

  /* login boot log */
  var boot = $('#boot');
  if (boot) {
    var lines = ['> establishing secure channel ... <span class="ok">ok</span>', '> loading déjà vu ... <span class="ok">ok</span>', '> audit chain verified ... <span class="ok">ok</span>', '> awaiting credentials_'];
    var li = 0;
    (function next() {
      if (li >= lines.length) return;
      boot.innerHTML += (li ? '\n' : '') + lines[li++];
      setTimeout(next, reduce ? 0 : 380);
    })();
  }

  /* command palette: Ctrl/Cmd+K or click the hint */
  var items = links.map(function (a) { return { label: a.textContent.replace(/\s+/g, ' ').trim(), icon: $('i', a) ? $('i', a).textContent : '>', href: a.getAttribute('href') }; });
  var extra = document.body.dataset.newUrl;
  if (extra) items.unshift({ label: 'New incident', icon: '+', href: extra });
  if (!items.length) return;
  var pal = document.createElement('div'); pal.id = 'cmdk';
  pal.innerHTML = '<div class="box"><input type="text" placeholder="Jump to..." aria-label="Command palette"><ul></ul></div>';
  document.body.appendChild(pal);
  var pin = $('input', pal), pul = $('ul', pal), sel = 0, shown = items;
  function render() {
    pul.innerHTML = '';
    shown.forEach(function (it, i) {
      var li = document.createElement('li'); li.className = i === sel ? 'sel' : '';
      li.innerHTML = '<i></i><span></span>'; $('i', li).textContent = it.icon; $('span', li).textContent = it.label;
      li.addEventListener('click', function () { location.href = it.href; });
      pul.appendChild(li);
    });
  }
  function open() { pal.classList.add('open'); pin.value = ''; shown = items; sel = 0; render(); pin.focus(); }
  function close() { pal.classList.remove('open'); }
  var hint = $('#cmdHint'); if (hint) hint.addEventListener('click', open);
  pal.addEventListener('click', function (e) { if (e.target === pal) close(); });
  document.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); pal.classList.contains('open') ? close() : open(); return; }
    if (!pal.classList.contains('open')) return;
    if (e.key === 'Escape') close();
    else if (e.key === 'ArrowDown') { e.preventDefault(); sel = (sel + 1) % shown.length; render(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); sel = (sel - 1 + shown.length) % shown.length; render(); }
    else if (e.key === 'Enter' && shown[sel]) location.href = shown[sel].href;
  });
  pin.addEventListener('input', function () {
    var q = pin.value.toLowerCase(); shown = items.filter(function (i) { return i.label.toLowerCase().indexOf(q) > -1; }); sel = 0; render();
  });
})();
