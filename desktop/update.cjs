// The update notice: the newest version among a release's installer names
// (GUESS-2.0.20261215-arm64.dmg, GUESS-Setup-2.0.20261215.exe, ...).
const parts = (v) => v.split(".").map(Number);

/** Is version a newer than b? Both "major.minor.patch". */
function isNewer(a, b) {
  const [x, y] = [parts(a), parts(b)];
  for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] > y[i];
  return false;
}

/** The newest version in a list of file names, or null. */
function newestVersion(names) {
  const found = names.map((n) => /(\d+\.\d+\.\d+)/.exec(n)?.[1]).filter(Boolean);
  return found.reduce((best, v) => (!best || isNewer(v, best) ? v : best), null);
}

module.exports = { isNewer, newestVersion };
