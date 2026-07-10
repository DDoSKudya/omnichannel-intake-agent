#!/usr/bin/env bash
set -euo pipefail

violations=()

while IFS= read -r file; do
  [[ -z "$file" ]] && continue
  case "$file" in
    .env)
      violations+=("$file")
      ;;
    .env.*)
      if [[ "$file" != ".env.example" ]]; then
        violations+=("$file")
      fi
      ;;
    data/uploads/*)
      violations+=("$file")
      ;;
  esac
done < <(git diff --cached --name-only --diff-filter=ACMR)

if ((${#violations[@]} > 0)); then
  echo "Refusing to commit sensitive or local files:"
  printf '  %s\n' "${violations[@]}"
  exit 1
fi
