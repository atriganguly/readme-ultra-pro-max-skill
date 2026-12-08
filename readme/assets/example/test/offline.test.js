'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

test('the source loads no network module', () => {
  const allowed = new Set(['node:fs', 'node:path', 'node:util', '../src/tidepool']);
  for (const file of ['src/tidepool.js', 'bin/tidepool.js']) {
    const code = fs.readFileSync(path.join(__dirname, '..', file), 'utf8');
    assert.doesNotMatch(code, /\bfetch\s*\(|\bimport\s*\(/);
    for (const [, name] of code.matchAll(/require\(['"]([^'"]+)['"]\)/g)) {
      assert.ok(allowed.has(name), `${file} loads ${name}`);
    }
  }
});
