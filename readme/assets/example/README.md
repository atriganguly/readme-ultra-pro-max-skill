<!-- readme-standard: 1.0 -->
# Tidepool

Tidepool is a command line tool that turns a folder of photos into a dated, searchable archive.

Start here: [What it is](#what-it-is) for everyone, [Quick start](#quick-start) to run it, [Usage](#usage) for the commands, [For agents](#for-agents) for AI agents.

## What it is

Tidepool copies the photos in a folder into one folder per day. You can then search the archive by date or by file name. I built it because my phone backups were a single folder of thousands of unsorted files. It runs on your own computer, and a test checks that it loads nothing that could reach the network. Built by one developer with AI coding agents.

## Status

<!-- generated:status start -->
**Stage:** beta. Importing and searching are covered by tests. Last verified: 2026-12-08.
<!-- generated:status end -->

<!-- generated:ledger start -->
| Works today | Not yet | Will not do |
| --- | --- | --- |
| Import a folder of JPEG and PNG files | Reading the capture date stored inside a photo | Upload photos to any online service |
| File each photo under the day it was last changed | RAW file formats |  |
| Search by date range and file name |  |  |
<!-- generated:ledger end -->

## Quick start

Requires Node 20 or newer. There is nothing else to install.

```bash verify
npm test
node bin/tidepool.js --help
```

The tests pass and the two commands are listed.

## Usage

Import a folder, then search it.

```bash
node bin/tidepool.js import backup
node bin/tidepool.js find --from 2025-01-01 --to 2025-03-31
```

For a folder holding `beach.jpg` (January 2025) and `dog.png` (June 2025), the first command prints:

```text
archive/2025-01-05/beach.jpg
archive/2025-06-09/dog.png
```

The second prints only `archive/2025-01-05/beach.jpg`. Originals stay where they are, and files already in the archive are left alone.

| Exit code | Meaning |
| --- | --- |
| 0 | At least one file was copied or found |
| 1 | Nothing was copied or found |
| 2 | The command was wrong or a folder could not be read |

## How it works

Tidepool takes the day from each file's last change time and copies the file into `archive/` under that day. Details are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## For agents

Canonical rules are in [AGENTS.md](AGENTS.md).

| Task | Command |
| --- | --- |
| Test | `npm test` |
| Lint | `npm run lint` |

Update this README when documented behaviour changes.

## Contributing and security

Contribution rules: [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities as described in [SECURITY.md](SECURITY.md).

## Licence

MIT. See [LICENSE](LICENSE).
