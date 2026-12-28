#!/usr/bin/env bash
# Kiểm bản phát hành trước khi mở PR.   Chạy: bash check-release.sh
cd "$(dirname "$0")/skills/flyway-migration" || exit 1
fail=0
ok() { if [ "$1" = 0 ]; then echo "OK  $2"; else echo "SAI $2"; fail=1; fi; }
version=$(sed -n 's/^  version: *"\(.*\)"/\1/p' SKILL.md)
latest=$(sed -n 's/^## \([0-9.]*\) .*/\1/p' CHANGELOG.md | head -n 1)
printf '%s' "$version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$'; ok $? "version đúng dạng semver: $version"
grep -Eq '^  owner: *[^ ]+' SKILL.md; ok $? "có owner"
[ "$version" = "$latest" ]; ok $? "mục mới nhất trong CHANGELOG ($latest) khớp version"
[ -f "evals/$version.md" ]; ok $? "có kết quả đánh giá evals/$version.md"
case "$version" in
  1.0.0) label=v1 ;;
  1.1.0) label=v3 ;;
  *) label=none ;;
esac
[ "$(grep '^description:' SKILL.md)" = "$(grep '^description:' "../../../S04/skills/$label/flyway-migration/SKILL.md" 2>/dev/null)" ]
ok $? "description đúng bản đã đánh giá (S04 $label)"
exit $fail
