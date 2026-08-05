# doc-lattice-shell-lint

Shell lint package for doc-lattice

## Project Info

- **Type:** Python CLI / Package
- **Python:** 3.14
- **Scaffolded:** gx-new v0.1.0, 2026-08-05

## Data Sources

> _Fill in during first session._

## Procedures

| Document | Purpose |
|----------|---------|
| `procedures/code-conventions.md` | Coding conventions |

## Testing

```bash
uv run --group dev pytest
```

## Style

- No em-dashes in drafted content
- See `procedures/code-conventions.md` for full conventions

## File Format

- Python: ruff + pyright (see pyproject.toml)
- Markdown: one sentence per line

## Worktree Path Guard

`.claude/settings.json` wires a `PreToolUse` hook (`.claude/hooks/worktree_path_guard.sh`)
that denies Edit/Write/Read/NotebookEdit calls targeting the main checkout while the
session works inside `.claude/worktrees/`. This prevents writes from landing on main and
reads from using the wrong tree. The denial message includes the corrected
worktree-prefixed path; re-issue the call with it. Both files are committed.
`.claude/settings.local.json` stays personal, machine-local territory (gitignored).
