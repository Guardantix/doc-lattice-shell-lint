# doc-lattice-shell-lint

Shell lint package for doc-lattice

## Quick Start

### Prerequisites

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`)

### Install

```bash
uv sync --group dev
```

### Run

```bash
uv run doc-lattice-shell-lint --help
uv run doc-lattice-shell-lint scan script.sh
uv run doc-lattice-shell-lint scan-workflow .github/workflows/ci.yml
```

## CLI

`scan FILE...` treats each file as a shell script; a single `-` reads the script from stdin and
reports it as `<stdin>`. `scan-workflow FILE...` lifts every `jobs.*.steps[*].run` body out of
each workflow and scans each one.

Exit codes:

| Code | Meaning |
|------|---------|
| 0 | Every scanned body certified. |
| 2 | At least one body did not certify. |
| 1 | An input could not be read, was not UTF-8 text, or was refused as a workflow document. |

Each finding is one line on stdout, `LOCATION: VERDICT GUARD REASON`, where `LOCATION` is the
path for `scan` and `path:job:step` for `scan-workflow`, and `GUARD` is `-` when the verdict
carries no guard identity. Input errors go to stderr. Usage errors exit with argparse's own
status.

### Run-body extraction is deliberately minimal

The extractor is a safe-YAML reader, not a workflow model. It yields every `run` scalar under
`jobs.*.steps[*]` and resolves nothing else: no `shell:` key, no workflow or job defaults, no
matrices, no expressions. Every body it yields is scanned as Bash, so a `shell: python` step is
scanned as Bash too. For an accident lint the loud direction is the safe one, and this is a
disclosed limitation rather than a gap to be closed by growing the reader.

Anything that is not a mapping where the workflow schema requires one is refused with the
offending path named, so a file handed to `scan-workflow` by mistake reports itself instead of
certifying vacuously. A workflow has to have a jobs table, so a document with no `jobs` key, or
with an explicit `jobs:` whose value is null, is refused on the same ground: an `action.yml` or a
compose file would otherwise scan clean and exit 0. A `jobs` mapping with no entries is a table
that is present and empty, and it yields nothing, as does a job without `steps`.

### Test

```bash
uv run --group dev pytest
```

### Type check

```bash
uv run ty check src/
```

## Documentation

| Document | Purpose |
|----------|---------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | System design and decisions |
| [build-log.md](build-log.md) | Development timeline |
| [roadmap.md](roadmap.md) | Planned capabilities |
| [CLAUDE.md](CLAUDE.md) | AI assistant instructions |
| [CHANGELOG.md](CHANGELOG.md) | Release history |

## Project Structure

```
doc-lattice-shell-lint/
├── src/doc_lattice_shell_lint/    # Source code
├── tests/                    # Test suite
├── procedures/               # Coding conventions
└── pyproject.toml            # Project configuration
```
