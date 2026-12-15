#!/bin/zsh
# check-skills: verify the skills repo is clean, that it is level with its
# upstream branch on the remote, and that each agent's global rules file
# mirrors the canonical ~/.claude/skills/AGENTS.md.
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

  # 2. The current branch must be level with its upstream on the remote.
  #    Fetch first so the comparison uses the remote's current state.
  if [[ -d "$skills_dir/.git" || -f "$skills_dir/.git" ]]; then
    local branch upstream counts ahead behind
    branch="$(git -C "$skills_dir" symbolic-ref --quiet --short HEAD)"
    upstream="$(git -C "$skills_dir" rev-parse --abbrev-ref --symbolic-full-name '@{upstream}' 2>/dev/null)"
    if [[ -z "$branch" ]]; then
      echo "FAIL: $skills_dir is on a detached HEAD, so it cannot be compared with a remote branch"
      rc=1
    elif [[ -z "$upstream" ]]; then
      echo "FAIL: branch '$branch' has no upstream branch on a remote"
      rc=1
    else
      if ! git -C "$skills_dir" fetch --quiet "${upstream%%/*}" 2>/dev/null; then
        echo "FAIL: could not fetch from remote '${upstream%%/*}', so the comparison below uses the last fetched state"
        rc=1
      fi
      counts="$(git -C "$skills_dir" rev-list --left-right --count "HEAD...$upstream")"
      ahead="${counts%%[[:space:]]*}"
      behind="${counts##*[[:space:]]}"
      if (( ahead == 0 && behind == 0 )); then
        echo "OK:   '$branch' is up to date with '$upstream'"
      elif (( behind == 0 )); then
        echo "FAIL: '$branch' is $ahead commit(s) ahead of '$upstream' (push needed)"
        rc=1
      elif (( ahead == 0 )); then
        echo "FAIL: '$branch' is $behind commit(s) behind '$upstream' (pull needed)"
        rc=1
      else
        echo "FAIL: '$branch' has diverged from '$upstream': $ahead ahead and $behind behind (rebase or merge needed)"
        rc=1
      fi
    fi
  fi

  # 3. Each agent's global rules file must match AGENTS.md, when it exists.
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
