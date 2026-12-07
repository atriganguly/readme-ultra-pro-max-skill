<!-- readme-standard: 1.0 -->
# Tidepool

Tidepool is a command line tool that turns a folder of photos into a dated, searchable archive.

[![CI](https://github.com/baked-labs/tidepool/actions/workflows/ci.yml/badge.svg)](https://github.com/baked-labs/tidepool/actions/workflows/ci.yml)

Start here: [What it is](#what-it-is) for everyone, [Quick start](#quick-start) to run it, [How it works](#how-it-works) for the design, [For agents](#for-agents) for AI agents.

## What it is

Tidepool reads a folder of photos, finds the date each one was taken, and files them into a folder per day. It then lets you search the archive by date or by file name. I built it because my phone backups were a single folder of thousands of unsorted files. It runs on your own computer and makes no network requests, which a test checks. Built by one developer with AI coding agents. The rules the agents follow are in [AGENTS.md](AGENTS.md).

## Status

<!-- generated:status start -->
**Stage:** beta. Core commands work on Linux and macOS. Windows is untested. Last verified: 2026-12-08.
<!-- generated:status end -->

<!-- generated:ledger start -->
| Works today | Not yet | Will not do |
| --- | --- | --- |
| Import a folder of JPEG and PNG files | Windows support | Upload photos to any online service |
| Sort files by capture date | RAW file formats |  |
| Search by date range and filename |  |  |
<!-- generated:ledger end -->

## Quick start

Requires Node 20 or newer.

```bash verify
npm run build
npm test
```

The tests pass and the `dist/` folder contains the built tool.

## Usage

Import a folder, then search it.

```bash
tidepool import ~/Pictures/backup
tidepool find --from 2025-01-01 --to 2025-03-31
```

The first command copies each photo into a dated folder. The second prints the matching file paths.

## How it works

Tidepool reads the capture date from each photo's metadata, falls back to the file's modified time, and stores an index file next to the archive. Details are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## For agents

Canonical rules are in [AGENTS.md](AGENTS.md).

| Task | Command |
| --- | --- |
| Build | `npm run build` |
| Test | `npm test` |
| Lint | `npm run lint` |
| README check | `python scripts/readme/readme_lint.py --strict` |

Update this README when documented behaviour changes.

## Contributing and security

Contribution rules: [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities as described in [SECURITY.md](SECURITY.md).

## Licence

MIT. See [LICENSE](LICENSE).
