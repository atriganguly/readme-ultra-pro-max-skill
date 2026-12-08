#!/usr/bin/env node
'use strict';
const path = require('node:path');
const { parseArgs } = require('node:util');
const { importFolder, find } = require('../src/tidepool');

const HELP = `usage:
  tidepool import <folder> [--archive <dir>]
  tidepool find [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--name <text>] [--archive <dir>]`;

function main(argv) {
  const { values, positionals } = parseArgs({
    args: argv,
    allowPositionals: true,
    options: {
      archive: { type: 'string', default: 'archive' },
      from: { type: 'string' },
      to: { type: 'string' },
      name: { type: 'string' },
      help: { type: 'boolean' },
    },
  });
  const [command, folder] = positionals;
  if (values.help) {
    console.log(HELP);
    return 0;
  }
  let paths;
  if (command === 'import' && folder) paths = importFolder(folder, values.archive);
  else if (command === 'find') paths = find(values.archive, values);
  else {
    console.error(HELP);
    return 2;
  }
  for (const p of paths) console.log(p.split(path.sep).join('/'));
  return paths.length ? 0 : 1;
}

try {
  process.exitCode = main(process.argv.slice(2));
} catch (error) {
  console.error(`tidepool: ${error.message}`);
  process.exitCode = 2;
}
