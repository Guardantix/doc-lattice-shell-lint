#!/usr/bin/env bash
# PreToolUse guard: when the session cwd is inside a git worktree under
# .claude/worktrees/, deny Edit/Write/Read/NotebookEdit calls whose target
# path points at the MAIN checkout -- those silently strand work on the
# main branch.
# Allowed while in a worktree:
#   - paths inside the worktree itself
#   - the main checkout's .claude/settings.local.json (local config)
#   - paths outside the repo entirely (scratchpads, other repos, ~/.claude)
# Exit 0 = allow; exit 2 = deny (stderr is shown to the model).
set -euo pipefail

command -v jq >/dev/null 2>&1 || exit 0  # degrade open if jq is missing

payload="$(cat)"
cwd="$(jq -r '.cwd // empty' <<<"$payload" 2>/dev/null || true)"
target="$(jq -r '.tool_input.file_path // .tool_input.notebook_path // empty' <<<"$payload" 2>/dev/null || true)"

# No cwd/path info, or not a worktree session -> allow.
[[ -z "$cwd" || -z "$target" ]] && exit 0
case "$cwd" in
  */.claude/worktrees/*) ;;
  *) exit 0 ;;
esac

main_root="${cwd%%/.claude/worktrees/*}"
rest="${cwd#"$main_root"/.claude/worktrees/}"
wt_root="$main_root/.claude/worktrees/${rest%%/*}"

case "$target" in
  "$wt_root"/*) exit 0 ;;
  "$main_root"/.claude/settings.local.json) exit 0 ;;
  "$main_root"/*)
    {
      echo "worktree path guard: DENIED -- this session's working tree is"
      echo "  $wt_root"
      echo "but the target path is in the MAIN checkout:"
      echo "  $target"
      echo "Re-issue the call with the worktree prefix:"
      echo "  $wt_root/${target#"$main_root"/}"
      echo "(To read main's version deliberately, use git instead: git show origin/main:<relpath>)"
    } >&2
    exit 2
    ;;
  *) exit 0 ;;
esac
