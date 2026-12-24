// The Pebble app's permissions (declared as usesPermissions in package.json).
// Until the user allows one, requests that need it fail like any other
// error; these helpers tell that apart, so the watch can say what to do.
// Phone apps without a permission system have no Pebble.permissions.

// Don't let a query that never settles hold back an error message
var QUERY_TIMEOUT_MS = 2000;

// How often, and how many times, to check whether the user has answered
var GRANT_POLL_MS = 3000;
var GRANT_POLL_TRIES = 20;

// Calls back with 'granted', 'prompt' (not answered yet), 'denied', or null
// if the phone app can't say
function query(permission, callback) {
  var done = false;
  function finish(state) {
    if (done) return;
    done = true;
    callback(state);
  }
  try {
    if (!Pebble.permissions || !Pebble.permissions.query) return finish(null);
    setTimeout(function() { finish(null); }, QUERY_TIMEOUT_MS);
    Pebble.permissions.query(permission).then(finish, function() { finish(null); });
  } catch (e) {
    finish(null);
  }
}

// Calls back with true if a failed request was down to this permission
function isBlocked(permission, callback) {
  query(permission, function(state) {
    if (state) console.log('Permission ' + permission + ': ' + state);
    callback(state === 'prompt' || state === 'denied');
  });
}

// Calls back once if the user allows the permission within the next minute.
// Gives up early if they deny it, or once isWanted() returns false.
function onceGranted(permission, isWanted, callback) {
  var tries = 0;
  function poll() {
    if (!isWanted() || tries++ >= GRANT_POLL_TRIES) return;
    query(permission, function(state) {
      if (!isWanted()) return;
      if (state === 'granted') callback();
      else if (state === 'prompt') setTimeout(poll, GRANT_POLL_MS);
    });
  }
  setTimeout(poll, GRANT_POLL_MS);
}

module.exports = {
  isBlocked: isBlocked,
  onceGranted: onceGranted,
};
