/*!
 * DFB — intégrations communes du site statique.
 *
 *  1. Formulaires  : envoi vers contact@dfb.digital via Web3Forms (sans backend),
 *                    protection hCaptcha + champ anti-robot (honeypot).
 *  2. Cookies      : bandeau de consentement RGPD (choix mémorisé dans
 *                    localStorage sous la même clé que l'ancienne version React,
 *                    les visiteurs ayant déjà répondu ne sont pas redemandés).
 *
 * Google Tag Manager (GTM-MXRXD374) est injecté directement dans le <head> et
 * après <body> de chaque page par scripts/integrations.py.
 *
 * Utilisation d'un formulaire :
 *   <form data-dfb-form
 *         data-subject="Contact site DFB — {Nom complet}"   (les {Champ} sont remplacés)
 *         data-captcha="true|false"                          (défaut : true)
 *         data-theme="light|dark"                            (thème du captcha)
 *         data-success-title="…" data-success-text="…"
 *         data-success-mode="panel|inline">                  (inline = petites newsletters)
 *   Chaque champ envoyé doit avoir un attribut name : il sert de libellé dans l'e-mail.
 */
(function () {
  'use strict';

  var CONFIG = {
    // Clé publique Web3Forms (compte contact@dfb.digital) — sans danger dans le code.
    web3formsKey: '1ec19f35-6387-40fc-b6d1-efab49ff7273',
    // Clé de site hCaptcha partagée de Web3Forms (fonctionne sur tout domaine).
    hcaptchaSiteKey: '50b2fe65-b00b-4b9e-ad62-3ba471098be2',
    email: 'contact@dfb.digital',
    endpoint: 'https://api.web3forms.com/submit',
    consentKey: 'dfb-cookie-consent'
  };

  /* ------------------------------------------------------------------ */
  /* Utilitaires                                                         */
  /* ------------------------------------------------------------------ */

  function onReady(fn) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn);
    else fn();
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function pushDataLayer(payload) {
    try {
      window.dataLayer = window.dataLayer || [];
      window.dataLayer.push(payload);
    } catch (e) { /* GTM absent : rien à faire */ }
  }

  // Chemin relatif vers la racine du site (pages du blog en sous-dossier).
  function siteRoot() {
    var script = document.querySelector('script[src$="assets/dfb.js"]');
    if (!script) return '';
    return script.getAttribute('src').replace(/assets\/dfb\.js$/, '');
  }

  /* ------------------------------------------------------------------ */
  /* hCaptcha (chargement unique, rendu explicite)                       */
  /* ------------------------------------------------------------------ */

  var hcaptchaPromise = null;
  function loadHCaptcha() {
    if (window.hcaptcha && window.hcaptcha.render) return Promise.resolve(window.hcaptcha);
    if (hcaptchaPromise) return hcaptchaPromise;
    hcaptchaPromise = new Promise(function (resolve, reject) {
      window.dfbHCaptchaReady = function () { resolve(window.hcaptcha); };
      var s = document.createElement('script');
      s.src = 'https://js.hcaptcha.com/1/api.js?render=explicit&onload=dfbHCaptchaReady&hl=fr';
      s.async = true;
      s.defer = true;
      s.onerror = function () { hcaptchaPromise = null; reject(new Error('hCaptcha indisponible')); };
      document.head.appendChild(s);
    });
    return hcaptchaPromise;
  }

  /* ------------------------------------------------------------------ */
  /* Formulaires                                                         */
  /* ------------------------------------------------------------------ */

  function fieldEntries(form) {
    var data = new FormData(form);
    var out = [];
    data.forEach(function (value, key) {
      if (key === 'botcheck' || key === 'h-captcha-response' || key === 'g-recaptcha-response') return;
      if (typeof value !== 'string') return;
      out.push([key, value.trim()]);
    });
    return out;
  }

  function buildSubject(template, entries) {
    var map = {};
    entries.forEach(function (e) { map[e[0]] = e[1]; });
    return (template || 'Nouveau message depuis dfb.digital')
      .replace(/\{([^}]+)\}/g, function (_, k) { return map[k] || ''; })
      .replace(/\s+—\s*$/, '')
      .trim();
  }

  function setupForm(form) {
    if (form.__dfbReady) return;
    form.__dfbReady = true;

    var useCaptcha = form.getAttribute('data-captcha') !== 'false';
    var theme = form.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
    var mode = form.getAttribute('data-success-mode') || 'panel';
    var submit = form.querySelector('[type="submit"]') || form.querySelector('button');
    if (submit && !submit.getAttribute('type')) submit.setAttribute('type', 'submit');
    var submitHTML = submit ? submit.innerHTML : '';
    var token = '';
    var widgetId = null;

    // Honeypot invisible (rejeté côté Web3Forms s'il est coché par un robot).
    var trap = el('input');
    trap.type = 'checkbox';
    trap.name = 'botcheck';
    trap.tabIndex = -1;
    trap.setAttribute('autocomplete', 'off');
    trap.setAttribute('aria-hidden', 'true');
    trap.className = 'dfb-hp';
    form.appendChild(trap);

    // Zone de statut accessible (réutilise celle de la page si elle existe).
    var status = form.querySelector('[role="status"]');
    if (!status) {
      status = el('p', 'dfb-form-status');
      status.setAttribute('role', 'status');
      status.setAttribute('aria-live', 'polite');
      if (submit && submit.parentNode) submit.parentNode.insertBefore(status, submit.nextSibling);
      else form.appendChild(status);
    }
    function showStatus(message, isError) {
      status.textContent = message || '';
      status.classList.toggle('dfb-form-error', !!isError);
      if (isError) status.setAttribute('role', 'alert');
      else status.setAttribute('role', 'status');
    }

    function refreshButton() {
      if (!submit) return;
      submit.disabled = form.__dfbSending || (useCaptcha && !token);
    }

    if (useCaptcha) {
      var box = el('div', 'dfb-captcha');
      var anchor = submit;
      // Place le captcha juste avant le bloc qui contient le bouton.
      while (anchor && anchor.parentNode !== form) anchor = anchor.parentNode;
      if (anchor) form.insertBefore(box, anchor); else form.appendChild(box);

      loadHCaptcha().then(function (hcaptcha) {
        widgetId = hcaptcha.render(box, {
          sitekey: CONFIG.hcaptchaSiteKey,
          theme: theme,
          callback: function (t) { token = t; showStatus(''); refreshButton(); },
          'expired-callback': function () { token = ''; refreshButton(); },
          'error-callback': function () { token = ''; refreshButton(); }
        });
      }).catch(function () {
        showStatus('Le captcha n’a pas pu se charger. Rechargez la page ou écrivez-nous à ' + CONFIG.email + '.', true);
      });
    }

    function resetCaptcha() {
      token = '';
      try { if (widgetId !== null && window.hcaptcha) window.hcaptcha.reset(widgetId); } catch (e) { /* ignoré */ }
      refreshButton();
    }

    refreshButton();

    form.addEventListener('submit', function (event) {
      event.preventDefault();
      event.stopImmediatePropagation();
      if (form.__dfbSending) return;
      if (typeof form.reportValidity === 'function' && !form.reportValidity()) return;
      if (useCaptcha && !token) {
        showStatus('Veuillez valider le captcha avant d’envoyer.', true);
        return;
      }

      // Un robot a rempli le piège : on simule un succès sans rien envoyer.
      if (trap.checked) { form.reset(); showSuccess(); return; }

      var entries = fieldEntries(form);
      var payload = {
        access_key: CONFIG.web3formsKey,
        from_name: 'Site DFB',
        subject: buildSubject(form.getAttribute('data-subject'), entries),
        Page: document.title + ' — ' + location.href.split('#')[0]
      };
      entries.forEach(function (e) {
        if (e[1] !== '') payload[e[0]] = e[1];
        // Permet à Web3Forms de proposer « Répondre » directement au visiteur.
        if (!payload.replyto && /e-?mail/i.test(e[0]) && e[1]) payload.replyto = e[1];
      });
      if (useCaptcha) payload['h-captcha-response'] = token;

      form.__dfbSending = true;
      refreshButton();
      if (submit) submit.textContent = 'Envoi en cours…';
      showStatus('');

      fetch(CONFIG.endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(payload)
      })
        .then(function (res) {
          return res.json().catch(function () { return {}; }).then(function (data) {
            if (!res.ok || !data.success) throw new Error(data.message || 'L’envoi a échoué.');
            return data;
          });
        })
        .then(function () {
          pushDataLayer({ event: 'dfb_form_submit', form_name: form.getAttribute('data-dfb-form') || form.id || 'form' });
          form.reset();
          resetCaptcha();
          showSuccess();
        })
        .catch(function (err) {
          resetCaptcha();
          showStatus((err && err.message ? err.message + ' ' : '') +
            'Veuillez réessayer ou nous écrire directement à ' + CONFIG.email + '.', true);
        })
        .then(function () {
          form.__dfbSending = false;
          if (submit) submit.innerHTML = submitHTML;
          refreshButton();
        });
    }, true);

    function showSuccess() {
      var title = form.getAttribute('data-success-title') || 'Message envoyé !';
      var text = form.getAttribute('data-success-text') ||
        'Merci de nous avoir contactés. Notre équipe vous répondra dans les plus brefs délais.';

      if (mode === 'inline') {
        var ok = el('p', 'dfb-inline-success', '✓ ' + text);
        ok.setAttribute('role', 'status');
        form.hidden = true;
        form.parentNode.insertBefore(ok, form.nextSibling);
        return;
      }

      var panel = el('div', 'dfb-success dfb-success--' + theme);
      panel.setAttribute('role', 'status');
      panel.setAttribute('tabindex', '-1');
      var icon = el('div', 'dfb-success-icon', '✓');
      icon.setAttribute('aria-hidden', 'true');
      panel.appendChild(icon);
      panel.appendChild(el('p', 'dfb-success-title', title));
      panel.appendChild(el('p', 'dfb-success-text', text));
      var again = el('button', 'dfb-success-again', 'Envoyer un autre message');
      again.type = 'button';
      again.addEventListener('click', function () {
        panel.remove();
        form.hidden = false;
        showStatus('');
        var first = form.querySelector('input:not([type="hidden"]):not(.dfb-hp), textarea, select');
        if (first) first.focus();
      });
      panel.appendChild(again);
      form.hidden = true;
      form.parentNode.insertBefore(panel, form.nextSibling);
      panel.focus();
    }
  }

  /* ------------------------------------------------------------------ */
  /* Bandeau cookies                                                     */
  /* ------------------------------------------------------------------ */

  function setupCookieBanner() {
    var choice = null;
    try { choice = localStorage.getItem(CONFIG.consentKey); } catch (e) { /* stockage bloqué */ }
    if (choice === 'accepted' || choice === 'declined') {
      pushDataLayer({ event: 'cookie_consent', cookie_consent: choice });
      return;
    }

    var banner = el('div', 'dfb-cookie');
    banner.setAttribute('role', 'dialog');
    banner.setAttribute('aria-live', 'polite');
    banner.setAttribute('aria-label', 'Consentement aux cookies');

    var inner = el('div', 'dfb-cookie-inner');
    var p = el('p', 'dfb-cookie-text',
      'Nous utilisons des cookies pour améliorer votre expérience et analyser notre trafic. ' +
      'Vous pouvez accepter ou refuser leur utilisation. ');
    var link = el('a', null, 'En savoir plus');
    link.href = siteRoot() + 'protection-donnees.html';
    p.appendChild(link);
    p.appendChild(document.createTextNode('.'));

    var actions = el('div', 'dfb-cookie-actions');
    var refuse = el('button', 'dfb-cookie-btn dfb-cookie-btn--ghost', 'Refuser');
    var accept = el('button', 'dfb-cookie-btn dfb-cookie-btn--primary', 'Accepter');
    refuse.type = accept.type = 'button';

    function decide(value) {
      try { localStorage.setItem(CONFIG.consentKey, value); } catch (e) { /* non persistant */ }
      pushDataLayer({ event: 'cookie_consent', cookie_consent: value });
      banner.classList.remove('is-visible');
      setTimeout(function () { banner.remove(); }, 400);
    }
    refuse.addEventListener('click', function () { decide('declined'); });
    accept.addEventListener('click', function () { decide('accepted'); });

    actions.appendChild(refuse);
    actions.appendChild(accept);
    inner.appendChild(p);
    inner.appendChild(actions);
    banner.appendChild(inner);
    document.body.appendChild(banner);
    requestAnimationFrame(function () {
      requestAnimationFrame(function () { banner.classList.add('is-visible'); });
    });
  }

  /* ------------------------------------------------------------------ */
  /* Page actions: print, share, copy link, list filter                  */
  /*   <button data-dfb-print>                                           */
  /*   <button data-dfb-share>     (native share sheet, else copy link)  */
  /*   <button data-dfb-copy-link>                                       */
  /*   <select data-dfb-filter="#list"> + children with data-dept="…"    */
  /* ------------------------------------------------------------------ */

  function flash(el, text) {
    var tip = document.createElement('span');
    tip.className = 'dfb-flash';
    tip.setAttribute('role', 'status');
    tip.textContent = text;
    document.body.appendChild(tip);
    var r = el.getBoundingClientRect();
    tip.style.left = Math.max(8, r.left + r.width / 2 + window.scrollX) + 'px';
    tip.style.top = (r.top + window.scrollY - 8) + 'px';
    setTimeout(function () { tip.remove(); }, 1800);
  }

  function copyLink(el) {
    var url = location.href.split('#')[0];
    var done = function () { flash(el, 'Lien copié'); };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(url).then(done, function () { window.prompt('Copiez ce lien :', url); });
    } else {
      window.prompt('Copiez ce lien :', url);
    }
  }

  function setupPageActions() {
    document.addEventListener('click', function (event) {
      var el = event.target.closest && event.target.closest('[data-dfb-print],[data-dfb-share],[data-dfb-copy-link]');
      if (!el) return;
      event.preventDefault();
      if (el.hasAttribute('data-dfb-print')) {
        window.print();
      } else if (el.hasAttribute('data-dfb-share') && navigator.share) {
        navigator.share({ title: document.title, url: location.href.split('#')[0] }).catch(function () {});
      } else {
        copyLink(el);
      }
    });

    var selects = document.querySelectorAll('select[data-dfb-filter]');
    Array.prototype.forEach.call(selects, function (select) {
      var list = document.querySelector(select.getAttribute('data-dfb-filter'));
      if (!list) return;
      var all = select.options[0] ? select.options[0].value : '';
      select.addEventListener('change', function () {
        var v = select.value;
        Array.prototype.forEach.call(list.querySelectorAll('[data-dept]'), function (item) {
          item.hidden = !(v === all || item.getAttribute('data-dept') === v);
        });
      });
    });
  }

  /* ------------------------------------------------------------------ */

  onReady(function () {
    var forms = document.querySelectorAll('form[data-dfb-form]');
    for (var i = 0; i < forms.length; i++) setupForm(forms[i]);
    setupCookieBanner();
    setupPageActions();
  });
})();
