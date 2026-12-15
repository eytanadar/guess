const { test } = require("node:test");
const assert = require("node:assert");
const { isNewer, newestVersion } = require("./update.cjs");

test("newest version from installer names", () => {
  assert.equal(newestVersion(["GUESS-2.0.20261215-arm64.dmg", "GUESS-Setup-2.0.20270102.exe", "notes.txt"]), "2.0.20270102");
  assert.equal(newestVersion(["notes.txt"]), null);
});

test("compares numerically, not as text", () => {
  assert.ok(isNewer("2.0.20270102", "2.0.20261215"));
  assert.ok(isNewer("2.10.0", "2.9.0"));
  assert.ok(!isNewer("2.0.20261215", "2.0.20261215"));
  assert.ok(!isNewer("1.9.99999999", "2.0.0"));
});
