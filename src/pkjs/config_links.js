// Runs inside the settings page (Clay's customFn), not in PebbleKit JS: Clay
// copies its source into the page, so it can't use anything defined outside it.
//
// The page can only reach the domains in usesPermissions, so its links (HVV,
// privacy policy) don't open there. Pebble.openUrl opens them in the phone's
// browser instead; older phone apps don't have it and still follow links.
module.exports = function() {
  document.addEventListener('click', function(e) {
    var link = e.target.closest && e.target.closest('a[href^="http"]');
    if (!link || !window.Pebble || !window.Pebble.openUrl) return;
    e.preventDefault();
    window.Pebble.openUrl(link.href);
  });
};
