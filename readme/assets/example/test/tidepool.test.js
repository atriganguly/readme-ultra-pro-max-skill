'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { importFolder, find } = require('../src/tidepool');

function sample() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'tidepool-'));
  const source = path.join(root, 'backup');
  fs.mkdirSync(source);
  for (const [name, date] of [['beach.jpg', new Date(2025, 0, 5, 12)], ['dog.png', new Date(2025, 5, 9, 12)], ['notes.txt', new Date(2025, 0, 5, 12)]]) {
    fs.writeFileSync(path.join(source, name), name);
    fs.utimesSync(path.join(source, name), date, date);
  }
  return { root, source, archive: path.join(root, 'archive') };
}

test('imports JPEG and PNG files into dated folders', (t) => {
  const { root, source, archive } = sample();
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  assert.deepStrictEqual(importFolder(source, archive), [
    path.join(archive, '2025-01-05', 'beach.jpg'),
    path.join(archive, '2025-06-09', 'dog.png'),
  ]);
  assert.deepStrictEqual(importFolder(source, archive), [], 'a second import overwrites nothing');
});

test('searches by date range and file name', (t) => {
  const { root, source, archive } = sample();
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  importFolder(source, archive);
  assert.strictEqual(find(archive, { from: '2025-01-01', to: '2025-03-31' }).length, 1);
  assert.strictEqual(find(archive, { name: 'DOG' }).length, 1);
});
