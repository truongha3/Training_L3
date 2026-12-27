#!/usr/bin/env bash
# Kiểm name và description của mọi skill trong S01.   Chạy: bash check.sh
cd "$(dirname "$0")" || exit 1
export LC_ALL=en_US.UTF-8
fail=0
for f in .claude/skills/*/SKILL.md; do
  [ -f "$f" ] || { echo "Chưa có skill nào"; exit 1; }
  dir=$(basename "$(dirname "$f")")
  meta=$(awk '/^---$/{n++; next} n==1' "$f")
  name=$(printf '%s\n' "$meta" | sed -n 's/^name: *//p')
  desc=$(printf '%s\n' "$meta" | sed -n 's/^description: *//p')
  err=""
  printf '%s' "$name" | grep -Eq '^[a-z0-9]+(-[a-z0-9]+)*$' || err="$err; name sai quy tắc"
  [ "${#name}" -le 64 ] || err="$err; name dài quá 64"
  [ "$name" = "$dir" ] || err="$err; name khác tên thư mục ($dir)"
  [ -n "$desc" ] || err="$err; thiếu description"
  [ "${#desc}" -le 1024 ] || err="$err; description dài quá 1024"
  if [ -z "$err" ]; then echo "OK  $name (description ${#desc} ký tự)"; else echo "SAI $dir${err}"; fail=1; fi
done
exit $fail
