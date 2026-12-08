#!/bin/zsh
# check-skills: verify the skills repo is clean and that each agent's global
# rules file mirrors the canonical ~/.claude/skills/AGENTS.md.
function check-skills() {
  local skills_dir="$HOME/.claude/skills"
  local source_file="$skills_dir/AGENTS.md"
  local rc=0
  local target changes

  if [[ ! -f "$source_file" ]]; then
    echo "FAIL: missing canonical rules file: $source_file"
    return 1
  fi

  # 1. No uncommitted changes (staged, unstaged or untracked) in the skills folder.
  if [[ -d "$skills_dir/.git" || -f "$skills_dir/.git" ]]; then
    changes="$(git -C "$skills_dir" status --porcelain)"
    if [[ -n "$changes" ]]; then
      echo "FAIL: uncommitted changes in $skills_dir"
      echo "$changes"
      rc=1
    else
      echo "OK:   no uncommitted changes in $skills_dir"
    fi
  else
    echo "FAIL: $skills_dir is not a git repository"
    rc=1
  fi

  # 2. Each agent's global rules file must match AGENTS.md, when it exists.
  for target in "$HOME/.claude/CLAUDE.md" "$HOME/.config/opencode/AGENTS.md"; do
    if [[ ! -e "$target" ]]; then
      echo "SKIP: $target does not exist"
    elif cmp -s "$source_file" "$target"; then
      echo "OK:   $target matches"
    else
      echo "FAIL: $target differs from $source_file"
      diff -u "$source_file" "$target"
      rc=1
    fi
  done

  return $rc
}

check-skills
