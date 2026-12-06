// While GitHub hides the StrawWaffle account (since 6 Dec 2026), a click on any link to
// github.com/StrawWaffle opens this note instead of GitHub's 404. Every StrawWaffle site
// loads this one file, so emptying it (or deleting the include) ends it everywhere.
(function () {
  var GH = /^https?:\/\/(www\.)?github\.com\/strawwaffle(\/([^\/?#]+))?/i;
  // Public copies elsewhere, by repository name.
  var MIRRORS = {
    glorp: 'https://gitlab.com/StrawWaffle/glorp',
    'dgg-radio': 'https://gitlab.com/StrawWaffle/dgg-radio',
  };
  var MAIL = 'strawwaffle.dev@proton.me';
  var dialog, mirrorLine, mirrorLink;

  function build() {
    dialog = document.createElement('dialog');
    dialog.setAttribute('aria-labelledby', 'gh-notice-title');
    dialog.style.cssText =
      'max-width:min(420px,calc(100vw - 32px));padding:20px 22px;border:1px solid #8886;border-radius:8px;' +
      'background:#211d25;color:#ece3d2;font:15px/1.5 system-ui,-apple-system,sans-serif;box-shadow:0 8px 30px #0008';
    dialog.innerHTML =
      '<h2 id="gh-notice-title" style="margin:0 0 8px;font-size:18px">Source temporarily unavailable</h2>' +
      '<p style="margin:0 0 10px">The code isn\'t on GitHub right now. If it\'s urgent, contact StrawWaffle: ' +
      '<a style="color:#f2c14e" href="mailto:' + MAIL + '">' + MAIL + '</a>.</p>' +
      '<p class="gh-mirror" style="margin:0 0 10px" hidden>Meanwhile there\'s a copy on ' +
      '<a style="color:#f2c14e" href="">GitLab</a>.</p>' +
      '<form method="dialog" style="margin:14px 0 0;text-align:right">' +
      '<button style="font:inherit;padding:6px 14px;border-radius:6px;border:1px solid #8888;background:#3a3340;color:inherit;cursor:pointer">Close</button></form>';
    dialog.addEventListener('click', function (e) { if (e.target === dialog) dialog.close(); });
    document.body.appendChild(dialog);
    mirrorLine = dialog.querySelector('.gh-mirror');
    mirrorLink = mirrorLine.querySelector('a');
  }

  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0) return;
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a) return;
    var m = GH.exec(a.href);
    if (!m) return;
    e.preventDefault();
    if (!dialog) build();
    var mirror = MIRRORS[(m[3] || '').toLowerCase()];
    mirrorLine.hidden = !mirror;
    if (mirror) mirrorLink.href = mirror;
    if (dialog.showModal) dialog.showModal(); else alert('Source temporarily unavailable. If it\'s urgent, contact StrawWaffle: ' + MAIL);
  }, true);
})();
