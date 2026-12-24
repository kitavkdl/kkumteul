#!/usr/bin/env bash
# 팔을 시드별로 나눠 돌린다: bash fallow/arms.sh <결과 폴더> [변형 이름]
set -euo pipefail
cd "$(dirname "$0")/.."
out=$1; mkdir -p "$out"; export OMP_NUM_THREADS=1 out
one() { read -r name seed extra <<<"$1"; .venv/bin/python -m fallow.run --out "$out/$name-$seed.npz" --seed "$seed" $extra; }
export -f one
jobs() { for s in 1001 1002 1003 1004; do for a in "$@"; do echo "${a%%:*} $s ${a#*:}"; done; done; }
go() { xargs -P 5 -d '\n' -I{} bash -c 'one "{}"'; }
if [ "${2:-}" = dislike ]; then
  jobs "dislike:--dislike 0.3 --watch 0 1" | go
  for s in 1001 1002 1003 1004; do echo "dislike-yoke $s --dislike 0.3 --can_punish False --yoke $out/dislike-$s.npz"; done | go
else
  jobs "main:--watch 0 1" "nopunish:--can_punish False" "bare:--mark False --pun_reward 0" "off:--voice off" "shuffle:--voice shuffle" | go
  for s in 1001 1002 1003 1004; do echo "yoke $s --can_punish False --yoke $out/main-$s.npz"; done | go
fi
