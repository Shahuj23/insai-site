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
