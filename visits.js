/* Visit counter for the parent pages (John, Dec 9, 2026). Loads the analytics service's own
   script, which sends one request per page view: the page address, the referring address when
   the browser shares one, and the browser window's width and height. It sets no cookie and
   stores nothing in the browser. This is the one third-party call on the site.
   Runs on the live domain only and after the page has loaded. It is loaded by home, about,
   terms, privacy and text only. To remove it, delete this file and its tag on those pages. */
(function () {
  if (!/^(www\.)?wehelpforless\.com$/.test(location.hostname)) return;
  function start() {
    var s = document.createElement('script');
    s.src = 'https://tracker.metricool.com/resources/be.js';
    s.async = true;
    s.onload = function () {
      if (window.beTracker) { window.beTracker.t({ hash: 'ae9f6b75202094355e289b24989a473a' }); }
    };
    document.head.appendChild(s);
  }
  if (document.readyState === 'complete') { start(); } else { window.addEventListener('load', start); }
})();
