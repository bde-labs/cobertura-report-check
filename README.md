# cobertura-report-check

Combine saved Cobertura XML reports and count each source line once.

![Checks](https://github.com/bde-labs/cobertura-report-check/actions/workflows/checks.yml/badge.svg) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

From a checkout containing the samples:

```sh
uvx --from git+https://github.com/bde-labs/cobertura-report-check cobertura-report-check samples/js-unit.xml samples/go-unit.xml samples/go-integration.xml
pipx install git+https://github.com/bde-labs/cobertura-report-check
python3 -B -m cobertura_report_check samples/js-unit.xml samples/go-unit.xml samples/go-integration.xml
```

```sh
python3 -B -m cobertura_report_check samples/js-unit.xml samples/go-unit.xml samples/go-integration.xml
```

```text
files: 3
executable: 500
covered: 360
percent: 72.00
skipped-lines: 0
```

## What it checks

The command validates saved Cobertura XML reports and counts each filename and line number once across all reports. A line is covered if any usable occurrence has positive hits. Invalid line entries are counted as skipped; lines outside classes are ignored. Filenames are compared exactly.

## Scope and non-goals

The checker runs offline. It does not run tests or upload reports. It counts line coverage, not branch coverage, and does not use aggregate coverage attributes.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.

Report bugs or request checks at https://github.com/bde-labs/cobertura-report-check/issues. Ask questions and share fixtures at https://github.com/bde-labs/cobertura-report-check/discussions.
