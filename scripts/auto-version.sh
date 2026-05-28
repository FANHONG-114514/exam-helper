#!/bin/bash
# Auto-version: commit & push exam-helper changes
# Called by Claude Code postToolUse hook on Edit/Write to SKILL.md

REPO_DIR="$HOME/.claude/skills/exam-helper"
cd "$REPO_DIR" || exit 1

export HTTPS_PROXY="http://127.0.0.1:7890"
export HTTP_PROXY="http://127.0.0.1:7890"

# Check if there are changes
if git diff --quiet && git diff --cached --quiet; then
  exit 0
fi

# Only proceed if repo has changes
if git diff --quiet && git diff --cached --quiet; then
  exit 0
fi

# Stage all changes
git add -A

# Generate commit message from diff summary
TIMESTAMP=$(date +"%Y-%m-%d %H:%M")
CHANGES=$(git diff --cached --stat | tail -1)

if [ -z "$CHANGES" ]; then
  MSG="auto: update at $TIMESTAMP"
else
  MSG="auto: $CHANGES at $TIMESTAMP"
fi

git commit -m "$MSG"
git push origin master 2>&1

echo "[auto-version] committed & pushed: $MSG"
