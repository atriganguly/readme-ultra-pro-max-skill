# Architecture

- `src/tidepool.js` holds the two operations, `importFolder` and `find`.
- `bin/tidepool.js` reads the arguments, calls them, prints paths and sets the exit code.
- The archive is plain folders named `YYYY-MM-DD`, so there is no index to corrupt.
- The date is the file's modified time. Reading the date stored inside a photo is not built.
