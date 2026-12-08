// 9.6 (owner): on a phone browser, before the questionnaire, ask the person to add the app to the Home Screen first.
// The browser tab and the Home Screen app keep separate storage (iOS always, Android often), so answers given in the
// browser are not there when the Home Screen app opens, and the questionnaire has to be done again.
// Shown on iPhone/iPad/Android browsers only, never in the installed app, until "Continue in the browser" is tapped once.
(function () {
  var KEY = 'calisthenics.install_hint_dismissed';
  try {
    var standalone = (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) || window.navigator.standalone === true;
    if (standalone) return;
    var ua = navigator.userAgent || '';
    var ios = /iPhone|iPad|iPod/.test(ua);
    var android = /Android/.test(ua);
    if (!ios && !android) return;
    if (localStorage.getItem(KEY)) return;
  } catch (e) { return; }

  var deferredPrompt = null;
  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    deferredPrompt = e;
    var b = document.getElementById('install-hint-install');
    if (b) b.style.display = 'block';
  });

  function show() {
    if (document.getElementById('install-hint')) return;
    var steps = ios
      ? '<ol><li>Tap the <b>Share</b> button <span aria-hidden="true">(square with an arrow)</span> in Safari.</li>' +
        '<li>Choose <b>Add to Home Screen</b>.</li><li>Open Calisthenics from the new icon and start there.</li></ol>'
      : '<ol><li>Tap <b>Install</b> below, or the browser menu <span aria-hidden="true">(&#8942;)</span> then <b>Add to Home screen</b> / <b>Install app</b>.</li>' +
        '<li>Open Calisthenics from the new icon and start there.</li></ol>';
    var el = document.createElement('div');
    el.id = 'install-hint';
    el.setAttribute('role', 'dialog');
    el.setAttribute('aria-modal', 'true');
    el.setAttribute('aria-labelledby', 'install-hint-title');
    el.innerHTML =
      '<div class="ih-card">' +
      '<h2 id="install-hint-title">Add the app to your Home Screen first</h2>' +
      '<p>Do this before the questionnaire. Your answers and workouts are saved where you enter them: ' +
      'the Home Screen app does not see what you enter here in the browser, so you would have to answer the questionnaire again.</p>' +
      steps +
      '<button id="install-hint-install" type="button" style="display:' + (deferredPrompt ? 'block' : 'none') + '">Install</button>' +
      '<button id="install-hint-continue" type="button" class="ih-secondary">Continue in the browser</button>' +
      '</div>';
    var style = document.createElement('style');
    style.textContent =
      '#install-hint{position:fixed;inset:0;z-index:2147483647;background:rgba(20,20,30,.55);display:flex;align-items:flex-end;justify-content:center;' +
      'font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;padding:16px;padding-bottom:max(16px,env(safe-area-inset-bottom))}' +
      '#install-hint .ih-card{background:#F7F5F0;color:#1B1B24;border-radius:20px;padding:20px;max-width:480px;width:100%;box-sizing:border-box}' +
      '#install-hint h2{font-size:20px;margin:0 0 8px}#install-hint p,#install-hint li{font-size:15px;line-height:1.4}' +
      '#install-hint ol{padding-left:20px;margin:8px 0 16px}' +
      '#install-hint button{width:100%;border:0;border-radius:999px;padding:14px;font-size:16px;font-weight:600;margin-top:8px;background:#303AF2;color:#fff}' +
      '#install-hint button.ih-secondary{background:transparent;color:#303AF2}';
    document.head.appendChild(style);
    document.body.appendChild(el);
    document.getElementById('install-hint-continue').addEventListener('click', function () {
      try { localStorage.setItem(KEY, '1'); } catch (e) {}
      el.remove();
    });
    document.getElementById('install-hint-install').addEventListener('click', function () {
      if (!deferredPrompt) return;
      deferredPrompt.prompt();
      deferredPrompt.userChoice.then(function () { deferredPrompt = null; }).catch(function () {});
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', show); else show();
})();
