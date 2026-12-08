'use strict';
const fs = require('node:fs');
const path = require('node:path');

const PHOTO = /\.(jpe?g|png)$/i;

function dayOf(date) {
  const pad = (n) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

/** Copy each photo in `source` into `archive/YYYY-MM-DD/`. Never overwrites. */
function importFolder(source, archive) {
  const copied = [];
  for (const entry of fs.readdirSync(source, { withFileTypes: true })) {
    if (!entry.isFile() || !PHOTO.test(entry.name)) continue;
    const from = path.join(source, entry.name);
    const folder = path.join(archive, dayOf(fs.statSync(from).mtime));
    const to = path.join(folder, entry.name);
    fs.mkdirSync(folder, { recursive: true });
    if (fs.existsSync(to)) continue;
    fs.copyFileSync(from, to);
    copied.push(to);
  }
  return copied.sort();
}

/** List archived photos by day range and part of the file name. */
function find(archive, { from = '0000-00-00', to = '9999-99-99', name = '' } = {}) {
  if (!fs.existsSync(archive)) return [];
  return fs.readdirSync(archive)
    .filter((day) => /^\d{4}-\d{2}-\d{2}$/.test(day) && day >= from && day <= to)
    .sort()
    .flatMap((day) => fs.readdirSync(path.join(archive, day))
      .filter((file) => file.toLowerCase().includes(name.toLowerCase()))
      .sort()
      .map((file) => path.join(archive, day, file)));
}

module.exports = { importFolder, find };
