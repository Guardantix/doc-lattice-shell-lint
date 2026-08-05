# Code Conventions (Python)

## File Documentation

Every Python module must have a module-level docstring describing its purpose.

## Function Documentation

Use Google-style docstrings for all public functions:

```python
def function_name(param: str) -> int:
    """Brief description.

    Args:
        param: Description of param.

    Returns:
        Description of return value.

    Raises:
        ValueError: When param is invalid.
    """
```

## Testing

- All tests use pytest
- Test files mirror source files: `src/pkg/foo.py` -> `tests/test_foo.py`
- Use `tmp_path` for filesystem tests
- No mocking of internal modules unless necessary
- The suites extracted from doc-lattice keep their original filenames; see CLAUDE.md

## Error Handling

- Custom exceptions must extend `ProjectError`
- No bare `except Exception` or `except BaseException`
- Error messages must be actionable

## Dependencies

- Pin minimum versions in `pyproject.toml`
- Dev dependencies go in the `dev` group under `[dependency-groups]` (PEP 735)

## Security

- No `datetime.now()` or `datetime.utcnow()` anywhere in `src/`. doc-lattice confines them to a
  `datetime_utils.py` that this package did not extract, so here the rule is absolute.
  `tests/test_conventions.py` enforces it
- No `innerHTML` in any file
- No hardcoded secrets
- `cli.py` is the only module that opens a path or touches the process streams. It reads the paths
  it is given and resolves nothing else, so there is no path-resolution helper here to route
  through

## Constants

There is no `constants.py` in this package; the scanner's own domains are declared in
`shell_guards.py` and `shell_scanner.py` beside the code that decides on them. If a shared string
domain is ever added:

- Use the `Literal` + `get_args()` + `frozenset` pattern
- Define it in one module and import it elsewhere
- No raw string literals that duplicate constant values
