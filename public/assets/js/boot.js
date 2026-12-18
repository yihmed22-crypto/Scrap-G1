/* Runs before first paint: applies the visitor's saved language (no flash of the wrong direction). */
(function () {
  try {
    var ok = { ar: 1, en: 1 };
    var q = /[?&]lang=(ar|en)\b/.exec(location.search);
    var saved = null;
    try { saved = localStorage.getItem('scrap_lang'); } catch (e) {}
    var lang = (q && q[1]) || (ok[saved] ? saved : null);
    if (lang && lang !== document.documentElement.lang) {
      document.documentElement.lang = lang;
      document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
    }
  } catch (e) {}
})();
