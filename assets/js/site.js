// Header navigation: mobile menu and keyboard-accessible dropdowns.
(function () {
  var menuBtn = document.querySelector('.site-menu-toggle');
  var nav = document.getElementById('site-nav');
  var subs = Array.prototype.slice.call(document.querySelectorAll('.site-sub-toggle'));

  function closeSubs(except) {
    subs.forEach(function (b) {
      if (b === except) return;
      b.setAttribute('aria-expanded', 'false');
      document.getElementById(b.getAttribute('aria-controls')).classList.remove('is-open');
    });
  }

  if (menuBtn && nav) {
    menuBtn.addEventListener('click', function () {
      var open = menuBtn.getAttribute('aria-expanded') === 'true';
      menuBtn.setAttribute('aria-expanded', String(!open));
      nav.classList.toggle('is-open', !open);
    });
  }

  subs.forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var list = document.getElementById(btn.getAttribute('aria-controls'));
      var open = btn.getAttribute('aria-expanded') === 'true';
      closeSubs(btn);
      btn.setAttribute('aria-expanded', String(!open));
      list.classList.toggle('is-open', !open);
    });
  });

  document.addEventListener('click', function (e) {
    if (!e.target.closest || !e.target.closest('.has-sub')) closeSubs();
  });

  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    var openBtn = subs.filter(function (b) { return b.getAttribute('aria-expanded') === 'true'; })[0];
    closeSubs();
    if (openBtn) openBtn.focus();
  });
})();

// Code sample tabs (Python / cURL / Webhook) with arrow-key support.
(function () {
  Array.prototype.forEach.call(document.querySelectorAll('.dp-tabs'), function (list) {
    var tabs = Array.prototype.slice.call(list.querySelectorAll('[role="tab"]'));
    function select(tab) {
      tabs.forEach(function (t) {
        var on = t === tab;
        t.setAttribute('aria-selected', String(on));
        t.tabIndex = on ? 0 : -1;
        document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
      });
    }
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { select(t); });
      t.addEventListener('keydown', function (e) {
        var j = e.key === 'ArrowRight' ? i + 1 : e.key === 'ArrowLeft' ? i - 1 : null;
        if (j === null) return;
        e.preventDefault();
        var next = tabs[(j + tabs.length) % tabs.length];
        select(next); next.focus();
      });
    });
  });
})();

// Highlight the in-page section link that is currently in view.
(function () {
  var links = Array.prototype.slice.call(document.querySelectorAll('.dp-subnav a'));
  if (!links.length || !('IntersectionObserver' in window)) return;
  var byId = {};
  links.forEach(function (a) { byId[a.getAttribute('href').slice(1)] = a; });
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (!en.isIntersecting) return;
      links.forEach(function (a) { a.classList.remove('is-active'); });
      var a = byId[en.target.id];
      if (a) a.classList.add('is-active');
    });
  }, { rootMargin: '-140px 0px -60% 0px' });
  Object.keys(byId).forEach(function (id) { var el = document.getElementById(id); if (el) io.observe(el); });
})();

// "Get started" forms: no backend yet, so build a pre-filled email to the team.
(function () {
  Array.prototype.forEach.call(document.querySelectorAll('form.dp-form'), function (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var ok = true, first = null;
      Array.prototype.forEach.call(form.querySelectorAll('input[required]'), function (el) {
        var bad = !el.value.trim() || (el.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(el.value));
        el.setAttribute('aria-invalid', String(bad));
        if (bad) { ok = false; first = first || el; }
      });
      var note = form.querySelector('.dp-form-note');
      if (!ok) { note.textContent = 'Please fill in your name, a valid work email and your organization.'; first.focus(); return; }
      var v = function (n) { return (form.elements[n] && form.elements[n].value.trim()) || ''; };
      var product = form.getAttribute('data-product');
      var body = 'Name: ' + v('name') + '\nWork email: ' + v('email') + '\nOrganization: ' + v('organization') +
        '\nRole: ' + v('role') + '\nProduct: ' + product + '\n\nWhat I would like to see:\n' + v('message') + '\n\nPage: ' + location.href;
      location.href = 'mailto:' + form.getAttribute('data-mailto') + '?subject=' + encodeURIComponent('Demo request: ' + product + ' (' + v('organization') + ')') + '&body=' + encodeURIComponent(body);
      note.textContent = 'Your email app should open with your request. If it does not, email ' + form.getAttribute('data-mailto') + '.';
    });
  });
})();

// Sticky "Request a demo" bar: visible after the hero, hidden while the form is on screen.
(function () {
  var bar = document.querySelector('.dp-sticky');
  var form = document.getElementById('get-started');
  if (!bar || !form || !('IntersectionObserver' in window)) return;
  var formVisible = false;
  function update() { bar.hidden = formVisible || window.scrollY < 700; }
  new IntersectionObserver(function (en) { formVisible = en[0].isIntersecting; update(); }).observe(form);
  window.addEventListener('scroll', update, { passive: true });
})();
