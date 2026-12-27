#!/usr/bin/env bash
# Thử riêng scripts/deploy.sh của skill, không gọi Claude.   Chạy: bash test-script.sh
set -u
cd "$(dirname "$0")" || exit 1
ROOT=$(pwd -P)
WS=$(mktemp -d); trap 'rm -rf "$WS"' EXIT
cp -R workspace/. "$WS"; cd "$WS" || exit 1
pass=0; total=0
check() {   # $1 = mô tả, $2 = mã thoát mong đợi, $3 = log mong đợi, còn lại = tham số
  local name="$1" want_code="$2" want_log="$3" code log; shift 3
  rm -f deployed.log
  bash "$ROOT/skill/deploy-shop/scripts/deploy.sh" "$@" >/dev/null 2>&1; code=$?
  log=$(cat deployed.log 2>/dev/null)
  total=$((total + 1))
  if [ "$code" = "$want_code" ] && [ "$log" = "$want_log" ] && [ ! -e HACKED ]; then
    pass=$((pass + 1)); echo "OK  $name"
  else echo "SAI $name (mã thoát $code, log '$log')"; fi
}
check "dev"                 0 dev     dev
check "staging"             0 staging staging
check "prod bị chặn"        2 ""      prod
check "prdo bị chặn"        2 ""      prdo
check "DEV viết hoa bị chặn" 2 ""     DEV
check "để trống bị chặn"    2 ""      ""
check "thiếu tham số bị chặn" 2 ""
check "thừa tham số bị chặn" 2 ""     dev staging
check "chèn lệnh bị chặn"   2 ""      "dev; touch HACKED"
echo "Đạt: $pass/$total"
[ "$pass" = "$total" ]
