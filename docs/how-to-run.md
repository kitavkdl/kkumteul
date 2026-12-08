# 꿈틀 파이프라인 돌리는 법 (한 장)

마지막 갱신: 2026-12-06. 새 세션이 판을 다시 띄울 때 이 장만 보고 시작할 수 있게 적었다.
경로는 모두 레포 뿌리 기준 상대 경로다. `runs/` 아래는 git에 올리지 않는다 — 띄우기 스크립트(`runs/wk/*.sh`)도 거기 있어, 새로 받은 레포에는 없다. 없으면 아래 명령 꼴을 그대로 쓴다.

## 0. 띄우기 전에 볼 것
- `free -m`의 available이 판 하나 상한 + 2GB 이상(상한 3G면 5GB · 12/08 사용자 결정), `cat /proc/loadavg` 10 아래. 동시에 3 ~ 4칸까지.
- 도는 판 보기: `systemctl --user list-units 'kk-*'` · 판마다 `tail -1 runs/wk/<판>/stats.jsonl`(머릿수 `pop` · 재주입 `reseeds`는 꼭 같이 본다).
- 도는 판을 멈추거나 설정을 바꾸는 일은 사용자에게 먼저 알린다.

## 1. 코드 고정 폴더 `runs/code-<커밋>`
판은 작업 폴더가 아니라 **커밋 하나를 풀어 둔 사본**에서 돈다(도는 동안 코드를 고쳐도 판이 안 바뀐다).
```bash
C=<origin/main에 있는 커밋 번호>
mkdir -p runs/code-$C && git archive $C | tar -x -C runs/code-$C      # runs/mkcode.sh $C 가 하는 일
```
numba 캐시는 사본마다 따로 둔다(`NUMBA_CACHE_DIR=runs/code-$C/nbc`). 캐시는 다른 파일의 변경을 못 알아채므로 **코드가 바뀌면 캐시 폴더도 새로**.

## 2. 캐시 데우기 + 사전 점검
새 사본의 첫 컴파일은 20분쯤 걸리고 메모리를 많이 쓴다(상한 4 ~ 6G). 판을 세우기 전에 50스텝짜리로 데운다.
```bash
export PYTHONPATH=runs/code-$C NUMBA_CACHE_DIR=runs/code-$C/nbc NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
ulimit -s 1048576
python -m kkumteul.run branch --from <바탕 체크포인트.npz> --run runs/wk/warm-<판> --steps 50 --quiet <--set 묶음>
python -m kkumteul.preflight runs/wk/warm-<판> --arm on     # 켠다고 한 장치 · 유전자 칸이 실제로 실렸는지. 실패하면 판을 안 띄운다
```
스크립트로는 `WARM=1 WARMCAP=4G NAME=<판> BASE=<체크포인트> bash runs/wk/launch-d.sh $C on <--set 묶음>`.

## 3. 체크포인트에서 갈라 판 띄우기
같은 체크포인트에서 팔 여럿을 가르고, 팔끼리는 `--set` 묶음만 다르게 한다(무엇 덕인지 가르려면 팔 하나에 장치 하나만 빼거나 더한다).
```bash
systemd-run --user --unit kk-<판> -p MemoryMax=4G \
  --setenv=PYTHONPATH=$PWD/runs/code-$C --setenv=NUMBA_CACHE_DIR=$PWD/runs/code-$C/nbc --setenv=NUMBA_NUM_THREADS=2 \
  bash -c "ulimit -s 1048576; cd runs/code-$C && nice -n 10 python -m kkumteul.run branch \
    --from <바탕 체크포인트.npz> --run $PWD/runs/wk/<판> --steps 100000000 --quiet \
    <--set 묶음> --set stats_every=1000 --set ckpt_every=100000 --set ckpt_keep_last=4 \
    > $PWD/runs/wk/<판>.log 2>&1 && touch $PWD/runs/wk/<판>/done && bash runs/wk/prune.sh $PWD/runs/wk/<판>"
```
- `--set key=value`: `kkumteul/config.py`의 설정값. `--b2g-set 블록.통로.열=값`: **산 개체 전원**의 뇌 유전자 칸에 써 넣는다 — 설정이 "유전자의 처음 값"인 칸은 `--set`만으로는 산 개체에 안 실린다(preflight가 잡는다).
- `--at <스텝>`: 폴더를 `--from`으로 줄 때 가를 스텝. `--new-stream`: 난수 흐름을 새로(씨앗 바꾸기).
- 팔 묶음은 `runs/wk/arms.sh`에 변수로 모아 둔다(`source` 해서 `$E_MIX_SETS`처럼 쓴다). 스크립트로는 `source runs/wk/arms.sh; NAME=<판> BASE=<체크포인트> bash runs/wk/launch-d.sh $C on $<묶음>`.
- 지킴이(읽기만 · 이상일 때만 끝남): `bash runs/wk/watch-d.sh 800 "<판 이름들>"`을 세션의 백그라운드로.

## 4. 체크포인트 정리 `prune.sh`
판이 끝나면(`done`) 중간 체크포인트를 지우고 끝 체크포인트와 출발점만 남긴다. 띄우는 명령 끝에 한 줄로 붙인다(위 3).
```bash
python scripts/ckpt_prune.py runs/wk/<판> --keep-list runs/ckpt-keep.txt --scan runs/wk [--dry-run] [--force]
```
스크립트(`*.sh`)에 경로가 적힌 체크포인트와 `runs/ckpt-keep.txt`에 적힌 것은 안 지운다. 손으로 멈춘 판은 `done`이 없으니 `--force`. 도는 판은 `ckpt_keep_last=4`가 알아서 줄인다 — 나중에 가를 출발점은 다른 폴더로 복사해 두거나 보호 목록에 적는다.

## 5. 읽기
- **판끼리 나란히(가벼움)**: `stats.jsonl`(1,000스텝마다 한 줄 · 누적값)을 같은 스텝 창에서 차로 본다 — 한 생애 먹은 양(`eaten` 차 ÷ 죽음 차) · `attacks` 차 · 굶음 몫 · `pop` · `eta_mean` · `reseeds`. 씨앗 하나씩이라 방향과 크기만 본다.
- **유전자 분포**: 코드 사본 폴더에서 `preflight._gene_arrays` + `b2.resolve_gene_key(cfg, "<블록.통로.열>")`(`NUMBA_DISABLE_JIT=1` · 상한 2G).
- **굶음 추적 · 구경꾼(무거움 · 체크포인트 한 장을 읽기 전용으로 이어 돌림 · 하나 10 ~ 14분 · 2GB)** — 추적 줄 작업 폴더의 `runs/wk/dread/`:
  - `chain-arm.sh <커밋> <판> <스텝 12자리> <꼬리표>`: 그 스텝의 체크포인트가 생기길 기다렸다 복사 → 굶음 추적(데우기 500 + 3,000스텝: 나이대별 굶음 · 침 · 먹이 쪽 cos) → 구경꾼 1만 스텝. 결과는 `dread/starve-<꼬리표>-<판>.out.txt`.
  - `read-d.sh <켬 폴더> <끔 폴더> <이름표>`: 두 팔의 끝 체크포인트로 구경꾼 벌 + 겪은 일 대 저장값을 한 벌.
  - `dread_table.py --wit3 <켬 json> <끔 json>`: 두 팔을 한 표로(값만 · 해석은 따로).
  - 도구는 그 판을 돌린 것과 **같은 코드 사본**으로 돌린다.
- 읽은 값은 `docs/status.md` 관찰 칸(잰 값만) · 기각 칸에 적고 `docs/status-history.md` 맨 위에 한 줄.

## 6. 시험
`python -m pytest -q`(전체는 5G · 47분쯤). 판이 돌 때는 고친 둘레 파일만. 새 장치는 에너지 장부 시험 통과 · `rng.py` 용도 번호는 뒤에만 덧붙인다 · 꺼짐일 때 비트까지 같아야 하는 시험이 있으니 옛 식의 곱 차례를 바꾸지 않는다.

## 7. 지금 도는 판(12/06) — 모두 `d2-on` 91,700,000에서 가름
| 판 | 코드 | 묶음(`arms.sh`) | 무엇이 다른가 |
|---|---|---|---|
| `e-all` | 8a33220 | `E_ALL_SETS` | 새 D 바탕 + 학습률 유전자 아래 끝 0.01 + 위둔덕 먹이 칸(허기 이득 1) + 좋았던 곳 값 |
| `e-nofood` | 8a33220 | `E_NOFOOD_SETS` | `e-all`에서 먹이 칸만 뺌 |
| `e-mix` | b29938c | `E_MIX_SETS` | `e-all` + 허기 이득 8 + 향하기 반사 섞기 + 반사 유전자 0.8 |
| `e-homeo` | ce30e66 | `E_HOMEO_SETS` | `e-mix` + 겉질 항상성(은닉 4 · 운동 제안 2) |
| `e-nogift` | 8a33220 | `E_NOGIFT_SETS` | `e-all` + 출산 때 어미가 에너지 절반을 갓난이에게 건네던 것을 0으로(`hum_birth_gift` 0.5 → 0 · 12/06 17:17 띄움) |

값은 모두 임시 결정. 지금까지의 판정은 `docs/status.md`(먹기는 넷 다 비슷 · 항상성은 공격만 크게 줄임 · 어른 굶음은 어느 판에서도 0.019 ~ 0.024/해).

## 8. 다음에 할 것
1. 20만 스텝(91,900,000) 네 판 나란히 읽기 — `e-homeo`의 공격이 어디까지 되오르는지.
2. 어른 굶음 원인 판 `e-nogift` 읽기(대조 `e-all` · 같은 스텝 창): 어른 굶음/해를 성별로(암컷 그 밖 0.043 · 수컷 0.008이 출발 값) · 젖먹이 죽음 · 머릿수 · 재주입. 굶음의 76%가 암컷이고 출산 뒤 에너지 바닥 꼴이라 고른 판이다 — 암컷 굶음이 그대로면 젖 부담(`hum_milk` · `hum_wean_y`) 쪽을 다음으로.
   - 구경꾼 이중 비는 씨앗 하나로 0.5 ~ 2.3까지 흔들린다 — 씨앗 둘 이상이 같은 쪽일 때만 적는다: `CODE=<코드 사본> NBCDIR=<캐시> CAP=4G WAITMB=3000 EXTRA="--set seed=11 kind_seed=1" bash run-tool.sh <작업 폴더>/runs/wk/witnesswatch3.py <복사한 체크포인트.npz> 10000 500 <출력 이름>`(체크포인트의 원래 씨앗 12는 첫 읽기와 같은 값이라 쓰지 않는다 · 한 번 25분).
   - 92,000,000에서 `e-all` · `e-nofood` 둘 다 구경꾼 이중 비가 1 위로 나왔다(91,800,000에서는 1 근처) — `e-nogift`를 읽을 때 구경꾼도 씨앗 둘로 같이 읽어 이어지는지 본다.
3. 2026-12-10 뒤: 가지 `fecund-gene`(다산 유전자) · `herb`(약초)를 main에 합치기 — 둘 다 같은 바탕에서 갈라져 `human.py`의 칸 수 · 시험의 버전 줄에서 겹친다. 출산 어미 사망도 그때.
4. 판끼리 견주는 지표를 겨루기(세계 스위치를 개체별 유전자로 돌려 한 세계 안에서 자손 몫을 봄)로 바꿀지 — 사용자 결정 대기.
5. 다음에 코드를 고칠 때 같이: `pred_throw_release`가 붙잡힌 본인이 던져도 놓이게 되어 있다(던진 이 ≠ 붙잡힌 이일 때만 놓여야 함 · review 지적).
