/* Novatrix — shared behaviour. No user-facing text lives here: all copy is in the HTML. */
(function () {
  'use strict';

  var doc = document.documentElement;
  doc.classList.remove('no-js');
  doc.classList.add('js');
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- Shared form helpers ---------- */
  var WA_NUMBER = '201018626507'; // TODO: Hossam — current placeholder WhatsApp number (also in the pages)

  function toLatinDigits(s) {
    return s.replace(/[٠-٩]/g, function (d) { return String(d.charCodeAt(0) - 0x0660); })
            .replace(/[۰-۹]/g, function (d) { return String(d.charCodeAt(0) - 0x06F0); });
  }
  // Egyptian mobile: 01[0125]xxxxxxxx, also accepts +20 / 0020 / 20 prefixes, spaces and dashes.
  function normalizePhone(raw) {
    var d = toLatinDigits(raw || '').replace(/\D/g, '');
    if (d.indexOf('0020') === 0) d = d.slice(4);
    else if (d.indexOf('20') === 0 && d.length === 12) d = d.slice(2);
    if (d.length === 10 && d.charAt(0) === '1') d = '0' + d;
    return d;
  }
  function isEgyptianMobile(norm) { return /^01[0125]\d{8}$/.test(norm); }
  function isEmail(v) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v); }

  function setFieldError(field, msg) {
    var err = document.getElementById(field.id + '-error');
    if (err) err.textContent = msg || '';
    if (msg) field.setAttribute('aria-invalid', 'true');
    else field.removeAttribute('aria-invalid');
  }

  /* ---------- Sticky header shrink ---------- */
  var header = document.querySelector('.site-header');
  function onScroll() {
    if (header) header.classList.toggle('is-scrolled', window.scrollY > 24);
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ---------- Mobile menu ---------- */
  var toggle = document.querySelector('.menu-toggle');
  var menu = document.getElementById('nav-menu');
  function setMenu(open) {
    if (!toggle || !menu) return;
    toggle.setAttribute('aria-expanded', String(open));
    menu.classList.toggle('open', open);
    document.body.classList.toggle('menu-open', open);
  }
  if (toggle && menu) {
    toggle.addEventListener('click', function () {
      setMenu(toggle.getAttribute('aria-expanded') !== 'true');
    });
    menu.addEventListener('click', function (e) {
      var link = e.target.closest('a');
      if (link) setMenu(false);
    });
    window.addEventListener('resize', function () {
      if (window.innerWidth > 1024) setMenu(false);
    });
  }

  /* ---------- Dropdowns ---------- */
  var dropdowns = document.querySelectorAll('.dropdown');
  dropdowns.forEach(function (dd) {
    var btn = dd.querySelector('.dropdown-toggle');
    if (!btn) return;
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = !dd.classList.contains('open');
      dropdowns.forEach(function (o) {
        o.classList.remove('open');
        var b = o.querySelector('.dropdown-toggle');
        if (b) b.setAttribute('aria-expanded', 'false');
      });
      dd.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', String(open));
    });
  });
  document.addEventListener('click', function (e) {
    dropdowns.forEach(function (dd) {
      if (!dd.contains(e.target)) {
        dd.classList.remove('open');
        var b = dd.querySelector('.dropdown-toggle');
        if (b) b.setAttribute('aria-expanded', 'false');
      }
    });
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    setMenu(false);
    dropdowns.forEach(function (dd) {
      dd.classList.remove('open');
      var b = dd.querySelector('.dropdown-toggle');
      if (b) b.setAttribute('aria-expanded', 'false');
    });
  });

  /* ---------- Scroll reveal ---------- */
  var revealEls = document.querySelectorAll('.reveal');
  if (reduceMotion || !('IntersectionObserver' in window)) {
    revealEls.forEach(function (el) { el.classList.add('is-visible'); });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
    revealEls.forEach(function (el) { io.observe(el); });
  }

  /* ---------- Animated counters (sample dashboard) ---------- */
  function formatNum(n, decimals) {
    return n.toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  }
  function runCounter(el) {
    var target = parseFloat(el.getAttribute('data-count'));
    var decimals = parseInt(el.getAttribute('data-decimals') || '0', 10);
    if (isNaN(target)) return;
    if (reduceMotion) { el.textContent = formatNum(target, decimals); return; }
    var start = null;
    var duration = 1600;
    function step(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / duration, 1);
      var eased = 1 - Math.pow(1 - p, 3);
      el.textContent = formatNum(target * eased, decimals);
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
  var counters = document.querySelectorAll('[data-count]');
  if ('IntersectionObserver' in window) {
    var co = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { runCounter(entry.target); co.unobserve(entry.target); }
      });
    }, { threshold: 0.4 });
    counters.forEach(function (el) { co.observe(el); });
  } else {
    counters.forEach(runCounter);
  }

  /* ---------- Sample activity feed: rotates items supplied in a <template> ---------- */
  var feed = document.querySelector('[data-feed]');
  var feedTpl = document.getElementById('feed-items');
  if (feed && feedTpl && !reduceMotion) {
    var pool = Array.prototype.slice.call(feedTpl.content.querySelectorAll('li'));
    var idx = 0;
    var maxItems = feed.children.length || 3;
    setInterval(function () {
      if (!pool.length || document.hidden) return;
      var li = pool[idx % pool.length].cloneNode(true);
      idx++;
      li.classList.add('is-new');
      feed.insertBefore(li, feed.firstChild);
      while (feed.children.length > maxItems) feed.removeChild(feed.lastChild);
    }, 3800);
  }

  /* ---------- Tabs (CafePOS demo: cafe / PlayStation lounge) ----------
     Without JS the tab buttons stay hidden and both panels show one after the other.
     A link to #<panel id> (e.g. cafepos.html#playstation) opens that tab. */
  document.querySelectorAll('[data-tabs]').forEach(function (box) {
    var list = box.querySelector('[role="tablist"]');
    var tabs = Array.prototype.slice.call(box.querySelectorAll('[role="tab"]'));
    var panels = tabs.map(function (t) { return document.getElementById(t.getAttribute('aria-controls')); });
    if (!list || !tabs.length) return;
    function select(i, focus) {
      tabs.forEach(function (t, j) {
        var on = i === j;
        t.setAttribute('aria-selected', String(on));
        t.tabIndex = on ? 0 : -1;
        if (panels[j]) panels[j].hidden = !on;
      });
      if (focus) tabs[i].focus();
    }
    function fromHash() {
      var id = decodeURIComponent(window.location.hash.slice(1));
      for (var j = 0; id && j < panels.length; j++) {
        if (panels[j] && panels[j].id === id) {
          select(j);
          box.scrollIntoView({ block: 'start' });
          return;
        }
      }
    }
    list.hidden = false;
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { select(i); });
      t.addEventListener('keydown', function (e) {
        var rtl = doc.dir === 'rtl';
        var step = e.key === 'ArrowRight' ? (rtl ? -1 : 1) : e.key === 'ArrowLeft' ? (rtl ? 1 : -1) : 0;
        if (e.key === 'Home') { e.preventDefault(); select(0, true); }
        else if (e.key === 'End') { e.preventDefault(); select(tabs.length - 1, true); }
        else if (step) { e.preventDefault(); select((i + step + tabs.length) % tabs.length, true); }
      });
    });
    select(0);
    fromHash();
    window.addEventListener('hashchange', fromHash);
  });

  /* ---------- Gallery lightbox ----------
     Previous / next stay inside the gallery that was clicked (each demo tab is its own gallery). */
  var lightbox = document.getElementById('lightbox');
  if (lightbox) {
    var lbImg = lightbox.querySelector('img');
    var lbCap = lightbox.querySelector('.lightbox-caption');
    var allItems = Array.prototype.slice.call(document.querySelectorAll('[data-lightbox]'));
    var items = allItems;
    var current = 0;
    var lastFocus = null;

    function show(i) {
      current = (i + items.length) % items.length;
      var btn = items[current];
      var thumb = btn.querySelector('img');
      var fig = btn.closest('figure');
      var cap = fig ? fig.querySelector('figcaption') : null;
      lbImg.src = btn.getAttribute('data-lightbox');
      lbImg.alt = thumb ? thumb.alt : '';
      lbCap.textContent = cap ? cap.textContent : '';
    }
    function open(i) {
      lastFocus = document.activeElement;
      show(i);
      lightbox.classList.add('open');
      lightbox.setAttribute('aria-hidden', 'false');
      document.body.style.overflow = 'hidden';
      lightbox.querySelector('.lb-close').focus();
    }
    function close() {
      lightbox.classList.remove('open');
      lightbox.setAttribute('aria-hidden', 'true');
      document.body.style.overflow = '';
      if (lastFocus) lastFocus.focus();
    }
    allItems.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var gallery = btn.closest('.gallery');
        items = gallery ? Array.prototype.slice.call(gallery.querySelectorAll('[data-lightbox]')) : allItems;
        open(items.indexOf(btn));
      });
    });
    // RTL: "next" is visually on the left, "prev" on the right.
    lightbox.querySelector('.lb-close').addEventListener('click', close);
    lightbox.querySelector('.lb-next').addEventListener('click', function () { show(current + 1); });
    lightbox.querySelector('.lb-prev').addEventListener('click', function () { show(current - 1); });
    lightbox.addEventListener('click', function (e) { if (e.target === lightbox) close(); });
    document.addEventListener('keydown', function (e) {
      if (!lightbox.classList.contains('open')) return;
      var rtl = doc.dir === 'rtl';
      if (e.key === 'Escape') close();
      else if (e.key === 'ArrowLeft') show(current + (rtl ? 1 : -1));
      else if (e.key === 'ArrowRight') show(current + (rtl ? -1 : 1));
    });
  }

  /* ---------- Where the contact form sends (Formspree) ----------
     GitHub Pages can't receive forms, so the form posts to Formspree (free plan: 50 messages a month,
     they arrive by email and in the Formspree dashboard).
     To switch it on: make a free account at formspree.io, create a form, and paste its endpoint here, e.g.
     'https://formspree.io/f/abcdwxyz'. The form id is not a secret (it is visible in any page that uses it),
     but don't put an email address or any password here.
     Left empty: the form tries Netlify Forms (only works on Netlify) and otherwise offers WhatsApp. */
  var FORM_ENDPOINT = '';

  /* ---------- n8n webhook (DISABLED) ----------
     Leave this empty and nothing happens: no request is made at all. The form keeps using Netlify Forms + WhatsApp.
     To switch it on later (after the n8n subscription): paste the workflow's Production webhook URL here, e.g.
     'https://YOUR-N8N-HOST/webhook/novatrix-lead', AND add that origin to connect-src in _headers (CSP),
     otherwise the browser blocks the call. It is sent only after Netlify accepted the form. */
  var N8N_WEBHOOK_URL = '';

  function notifyN8n(data) {
    if (!N8N_WEBHOOK_URL || !window.fetch) return;
    var payload = { page: window.location.pathname };
    data.forEach(function (v, k) { if (k !== 'bot-field') payload[k] = v; });
    fetch(N8N_WEBHOOK_URL, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), keepalive: true
    }).catch(function () { /* the lead is already safe in Netlify */ });
  }

  /* ---------- Contact form (Netlify Forms + WhatsApp fallback) ----------
     Messages come from data-* attributes in the HTML so the same code serves Arabic and English. */
  var form = document.querySelector('form[data-contact-form]');
  if (form) {
    form.noValidate = true; // we validate in JS to show messages in the page language
    var statusOk = document.getElementById('form-success');
    var statusErr = document.getElementById('form-error');
    var waFallback = document.getElementById('wa-fallback');
    var submitBtn = form.querySelector('[type="submit"]');

    // Preselect the service from ?service=... (only if it's one of the options)
    var wanted = new URLSearchParams(window.location.search).get('service');
    var serviceSel = form.elements.service;
    if (wanted && serviceSel && serviceSel.querySelector('option[value="' + wanted.replace(/[^a-z0-9-]/gi, '') + '"]')) {
      serviceSel.value = wanted;
    }

    // Parts of the form that depend on the chosen service (e.g. the CafePOS trial asks for shop name, type, city).
    // Hidden parts are also disabled, so they are neither validated nor sent.
    function applyService() {
      var v = serviceSel ? serviceSel.value : '';
      Array.prototype.forEach.call(form.querySelectorAll('[data-show-for], [data-hide-for]'), function (box) {
        var on = box.hasAttribute('data-show-for') ? box.getAttribute('data-show-for') === v
                                                   : box.getAttribute('data-hide-for') !== v;
        box.hidden = !on;
        Array.prototype.forEach.call(box.querySelectorAll('input, select, textarea'), function (el) {
          el.disabled = !on;
          if (!on) setFieldError(el, '');
        });
      });
      Array.prototype.forEach.call(form.querySelectorAll('[data-optional-for]'), function (el) {
        var optional = el.getAttribute('data-optional-for') === v;
        el.required = !optional;
        if (optional) setFieldError(el, '');
        var label = form.querySelector('label[for="' + el.id + '"]');
        if (label) {
          var req = label.querySelector('.req'), opt = label.querySelector('.optional');
          if (req) req.hidden = optional;
          if (opt) opt.hidden = !optional;
        }
      });
    }
    if (serviceSel) serviceSel.addEventListener('change', applyService);

    function validateField(field) {
      if (field.disabled) return true; // hidden part of the form
      var v = (field.value || '').trim();
      if (field.required && !v) { setFieldError(field, field.getAttribute('data-msg-required')); return false; }
      if (v && field.name === 'phone' && !isEgyptianMobile(normalizePhone(v))) {
        setFieldError(field, field.getAttribute('data-msg-invalid')); return false;
      }
      if (v && field.type === 'email' && !isEmail(v)) {
        setFieldError(field, field.getAttribute('data-msg-invalid')); return false;
      }
      setFieldError(field, '');
      return true;
    }
    var checked = Array.prototype.filter.call(form.elements, function (el) {
      return el.hasAttribute('data-msg-required') || el.hasAttribute('data-msg-invalid');
    });
    checked.forEach(function (el) {
      el.addEventListener('blur', function () { if (el.value.trim() || el.hasAttribute('aria-invalid')) validateField(el); });
      el.addEventListener('input', function () { if (el.hasAttribute('aria-invalid')) validateField(el); });
    });
    applyService();

    function fieldText(el) {
      if (!el || !el.value) return '';
      if (el.tagName === 'SELECT') return el.options[el.selectedIndex].text.trim();
      return el.value.trim();
    }
    function whatsappText() {
      var lines = [form.getAttribute('data-wa-intro') || ''];
      Array.prototype.forEach.call(form.querySelectorAll('[data-wa-label]'), function (el) {
        if (el.disabled) return;
        var v = el.name === 'phone' ? toLatinDigits(el.value.trim()) : fieldText(el);
        if (v) lines.push(el.getAttribute('data-wa-label') + ': ' + v);
      });
      return lines.join('\n');
    }
    function show(el, on) { if (el) el.hidden = !on; }

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      show(statusOk, false); show(statusErr, false);
      var firstBad = null;
      checked.forEach(function (el) { if (!validateField(el) && !firstBad) firstBad = el; });
      if (firstBad) { firstBad.focus(); return; }

      if (waFallback) waFallback.href = 'https://wa.me/' + WA_NUMBER + '?text=' + encodeURIComponent(whatsappText());

      // Honeypot filled → a bot. Pretend it worked and send nothing.
      var trap = form.elements['bot-field'];
      if (trap && trap.value) { show(statusOk, true); form.reset(); applyService(); return; }

      var data = new FormData(form);
      data.set('phone', normalizePhone(data.get('phone')));
      var body = new URLSearchParams(data).toString();
      var label = submitBtn ? submitBtn.textContent : '';
      if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = submitBtn.getAttribute('data-sending') || label; }

      var done = function (ok) {
        if (submitBtn) { submitBtn.disabled = false; submitBtn.textContent = label; }
        show(ok ? statusOk : statusErr, true);
        (ok ? statusOk : statusErr).focus();
        if (ok) { form.reset(); applyService(); }
      };
      if (window.location.protocol === 'file:' || !window.fetch) { done(false); return; }
      var request;
      if (FORM_ENDPOINT) {
        // Formspree: send the fields only (no Netlify extras), and ask for a JSON answer instead of a redirect.
        var out = new FormData();
        data.forEach(function (v, k) { if (k !== 'bot-field' && k !== 'form-name') out.append(k, v); });
        out.append('page', window.location.pathname);
        out.append('_subject', 'Novatrix — ' + (fieldText(serviceSel) || 'رسالة من الموقع'));
        request = fetch(FORM_ENDPOINT, { method: 'POST', headers: { 'Accept': 'application/json' }, body: out });
      } else {
        // Netlify Forms (only works when the site is hosted on Netlify). Anywhere else this fails and the
        // visitor gets the WhatsApp button with the message already written.
        request = fetch('/', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: body });
      }
      request
        .then(function (res) { if (res.ok) notifyN8n(data); done(res.ok); })
        .catch(function () { done(false); });
    });
  }

  /* ---------- Client login form ----------
     The portal sign-in service is not live yet: a valid submit reveals the "being prepared" note and
     fills its WhatsApp button with the identifier the visitor typed. Validation and the password
     show/hide toggle are fully client-side. */
  var loginForm = document.querySelector('form[data-login-form]');
  if (loginForm) {
    loginForm.noValidate = true;
    var loginInfo = document.getElementById('login-info');
    var loginWa = document.getElementById('login-wa');
    var loginId = loginForm.elements.identifier;
    var loginPw = loginForm.elements.password;
    var loginFields = [loginId, loginPw].filter(Boolean);

    function validateLoginField(field) {
      var v = (field.value || '').trim();
      if (!v) { setFieldError(field, field.getAttribute('data-msg-required')); return false; }
      if (field === loginId && !(isEmail(v) || isEgyptianMobile(normalizePhone(v)))) {
        setFieldError(field, field.getAttribute('data-msg-invalid')); return false;
      }
      if (field === loginPw && v.length < 6) {
        setFieldError(field, field.getAttribute('data-msg-short')); return false;
      }
      setFieldError(field, '');
      return true;
    }
    loginFields.forEach(function (el) {
      el.addEventListener('blur', function () { if (el.value.trim()) validateLoginField(el); });
      el.addEventListener('input', function () { if (el.hasAttribute('aria-invalid')) validateLoginField(el); });
    });

    // Show / hide password (labels come from data-* attributes so both languages use this code)
    Array.prototype.forEach.call(loginForm.querySelectorAll('[data-pw-toggle]'), function (btn) {
      var target = document.getElementById(btn.getAttribute('data-pw-toggle'));
      if (!target) return;
      btn.addEventListener('click', function () {
        var show = target.type === 'password';
        target.type = show ? 'text' : 'password';
        btn.setAttribute('aria-pressed', String(show));
        btn.setAttribute('aria-label', btn.getAttribute(show ? 'data-label-hide' : 'data-label-show'));
        target.focus();
      });
    });

    loginForm.addEventListener('submit', function (e) {
      e.preventDefault();
      if (loginInfo) loginInfo.hidden = true;
      var firstBad = null;
      loginFields.forEach(function (el) {
        if (!validateLoginField(el) && !firstBad) firstBad = el;
      });
      if (firstBad) { firstBad.focus(); return; }
      if (loginWa) {
        var intro = loginWa.getAttribute('data-wa-template') || '';
        loginWa.href = 'https://wa.me/' + WA_NUMBER + '?text=' + encodeURIComponent(intro + '\n' + loginId.value.trim());
      }
      // Nothing is checked against a server yet, so don't keep the password in the page.
      if (loginPw) {
        loginPw.value = '';
        loginPw.type = 'password';
        setFieldError(loginPw, '');
        Array.prototype.forEach.call(loginForm.querySelectorAll('[data-pw-toggle]'), function (btn) {
          btn.setAttribute('aria-pressed', 'false');
          btn.setAttribute('aria-label', btn.getAttribute('data-label-show'));
        });
      }
      if (loginInfo) { loginInfo.hidden = false; loginInfo.focus(); }
    });
  }

  /* ---------- Footer year ---------- */
  document.querySelectorAll('[data-year]').forEach(function (el) {
    el.textContent = String(new Date().getFullYear());
  });
})();
