"""설정. 모든 값은 임시 결정(사용자 확인 전)이고 여기서만 바꾼다.

근거는 `reports/인공생명 1단계 구현 결정.md`와 각 티켓에 있다.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, fields


@dataclass
class Config:
    # --- 실행 ---
    seed: int = 1
    threads: int = 0              # 0이면 numba 기본값
    max_steps_per_sec: float = 0.0  # 0이면 제한 없음

    # --- 세계 (T08) ---
    world_w: float = 512.0        # 반대편으로 이어지는 세계(torus)
    world_h: float = 512.0
    cell: float = 8.0             # 이웃 탐색 격자 한 칸. world_w, world_h는 cell의 배수

    # --- 먹이 (T08) ---
    food_inflow: float = 9.0      # 스텝당 세계에 들어오는 먹이 에너지
    food_energy: float = 1.0      # 먹이 한 알의 에너지
    food_cap: int = 2000          # 먹이 알 수 상한(넘치는 유입은 버린다). 개체군 저장량보다 작게
    food_cap_replace: bool = False  # 상한에 닿으면 유입을 버리는 대신 가장 오래된 먹이를 새 먹이로 바꾼다
    food_radius: float = 0.5
    n_patches: int = 16           # 먹이가 뭉쳐 나는 자리 수
    patch_sigma: float = 18.0     # 자리 하나의 퍼짐
    patch_life: int = 20000       # 자리가 다른 곳으로 옮겨 가는 주기(스텝)
    food_uniform_frac: float = 0.15  # 자리와 무관하게 아무 데나 나는 비율

    # --- 개체 수 (T09) ---
    max_agents: int = 3000        # 배열 크기 = 계산 보호용 상한. 꽉 차면 출생이 막힌다.
                                  # 먹이 유입 ÷ 최소 소비(약 0.0031)보다 크게 잡아 평소에는 닿지 않게 한다
    init_agents: int = 400
    min_agents: int = 100         # 이 아래로 떨어지면 살아 있는 개체의 변이 복제본을 넣는다(횟수 기록)

    # --- 몸과 움직임 (T10) ---
    agent_radius: float = 1.0
    thrust_force: float = 0.1     # 추력 출력 1일 때 스텝당 가속
    back_frac: float = 0.5        # 뒤로 갈 때 힘 비율
    drag: float = 0.1             # 스텝마다 속도에 곱하는 (1 - drag)
    v_max: float = 1.0            # 속도 상한(터널링 방지: 반지름 이하)
    max_turn: float = 0.3         # 회전 출력 1일 때 스텝당 방향 변화(rad)
    collide_max_push: float = 0.5  # 겹침을 한 스텝에 밀어내는 거리 상한
    collide_mass: bool = False     # 켜면 겹친 두 몸이 몸무게(몸 크기 곱 — hum_growth)에 반비례해 밀린다(무거운 쪽이 덜 · 두 몸의 질량 × 거리가 같다). 끄면 반씩
    hit_stops_eat: bool = False    # 켜면 공격을 맞은 다음 스텝에는 먹지 못한다(흩어진 먹이 · 사체 · 고기 · 덤불 · 알)

    # --- 에너지 (T09, T10, T13) ---
    e_start: float = 2.0          # 처음·재주입 개체의 에너지
    e_max: float = 8.0            # 이 이상이면 더 먹지 않는다
    e_repro: float = 4.0          # 번식 문턱
    child_frac: float = 0.5       # 번식 때 부모 에너지 중 자식에게 가는 비율
    birth_scatter: float = 0.0    # 출생 흩뿌리기. 0이면 옛 동작(부모 곁 = 몸 지름 거리). 0보다 크면 부모에게서 이 반지름 안의
                                  # 고른 자리에, 세계 짧은 변의 절반 이상이면 세계 아무 데나 태어난다(친척이 곁에 몰리는 구조를 푸는 손잡이)
    birth_patch: bool = False     # 켜면 새끼가 부모 곁이 아니라 먹이 자리 가운데 하나(그 자리 퍼짐 안)에 태어난다. birth_bud_steps가 0이면
                                  # 새끼마다 따로 뽑은 자리(하나씩 흩뿌리기 — 대조 팔)
    birth_bud_steps: int = 0      # 무리째 퍼지기. 0보다 크면 부모와 가장 가까운 먹이 자리가 같고 같은 창(이 스텝 수)에 난 새끼들이
                                  # 모두 같은 먹이 자리로 간다(한 자리의 한 세대가 통째로 옮겨 간다). birth_patch가 켜져 있어야 한다
    birth_patch_p: float = 1.0    # birth_patch가 켜져 있을 때 새끼가 먹이 자리로 가는 확률(새끼마다 따로 뽑음). 1이면 모두(옛 동작),
                                  # 그보다 작으면 나머지는 부모 곁에 태어난다 — 피붙이와 남이 섞여 사는 마당을 만드는 손잡이
    birth_cost: float = 0.3       # 번식 때 사라지는 에너지
    basal_cost: float = 0.003     # 스텝당 기초 대사
    brain_cost: float = 0.006     # 스텝당 뉴런 유지비 = brain_cost * (활성 뉴런 수 / h_max). 최대 뇌가 기초 대사의 2배
    synapse_cost: float = 0.0006  # 스텝당 시냅스 유지비 = synapse_cost * (활성 시냅스 수 / 최대 시냅스 수)
    brain_activity_cost: float = 0.0  # 스텝당 활동 비용 = 이 값 * 평균 |활성| (기본은 끔)
    thrust_cost: float = 0.006    # 스텝당 이동 비용 = thrust_cost * |추력|. 전속이 기초 대사의 2배
    back_cost_mult: float = 1.5   # 뒤로 갈 때 이동 비용 배율
    turn_cost: float = 0.0005     # 스텝당 회전 비용 = turn_cost * |회전|
    max_age: int = 3000           # 최대 수명(스텝). 가득 찬 에너지로 굶기까지가 수명의 약 0.3배
    starve_off: bool = False      # 켜면 에너지가 0 이하여도 죽지 않는다(굶어 죽음·맞아서 바닥난 죽음 없음). 모자란 만큼은 명시적 주입으로 장부에 적고 0으로 둔다. 늙어 죽음은 그대로
    corpse_to_food: bool = True   # 늙어 죽으면 남은 에너지가 먹이로 남는다

    # --- 번식 (T09) ---
    repro_brain_controlled: bool = True  # 번식 출력이 0보다 클 때만 번식
    repro_min_age: int = 200

    # --- 감각 (T11) ---
    vision_sectors: int = 8       # 시야를 나눈 칸 수(낮은 해상도 = 흐릿함)
    vision_fov: float = 2.094     # 시야각(rad), 120도
    vision_fovea: float = 0.0     # 시야 칸을 사람 눈처럼 가르는 값 E2(rad · 기본 0 = 같은 폭의 칸 = 옛과 같다): 0보다 크면 칸 좌표 u = sign(a)·log(1 + |a|/E2) / log(1 + (fov/2)/E2)를 같은 폭으로 갈라 가운데 칸은 좁고 가장자리 칸은 넓다(겉질 확대 M ∝ 1/(E + E2) · 주변시 붐빔). 칸 수 · 배열 모양은 그대로라 옛 체크포인트에서 이어 돈다. 식은 visionmap.py. 사람 값 0.0471(2.7도 — 시력 과제의 E2 2.72도 · 범위 0.45(붐빔) ~ 3.3도(글자 알아보기) · V1 겉질 자체는 0.75 ~ 1.0도 · 과제마다 달라 임시): vision_fov 3.49(200도) · 8칸이면 한쪽 칸 경계가 4 · 14 · 39 · 100도쯤. 근거 docs/research/raw/2026-12-04-peripheral-vision-crowding.md
    vision_body_occ: bool = False  # 몸이 실제로 가리는 각만큼만 가린다(기본 끔 = 옛과 같다 · 옛 꼴은 시야 칸마다 개체 · 물건 가운데 가장 가까운 하나만 남아
                                   # 곁의 몸 하나가 칸 전체를 가렸다). 켜면 ㉠ 개체 칸과 물건 칸을 따로 남긴다 ㉡ 물건은 더 가까운 몸의 원반이 덮는 각에서만 안 보인다
                                   # (잔칸 256개의 깊이 비교) ㉢ 물건은 개체를 가리지 않는다 ㉣ 내가 안은 아기는 앞 가운데 한 칸에만 맺히고 아무것도 안 가린다
                                   # (옛 꼴은 거리 0이라 눈 전체를 채웠다) ㉤ 상구는 같은 칸의 먹이와 개체 가운데 두드러짐이 큰 쪽을 후보로 삼는다
    vision_range: float = 16.0
    vision_noise: float = 0.0     # 시야 값에 더하는 잡음 표준편차(기본은 끔: 흐릿함은 낮은 해상도로 만든다)
    energy_sense_noise: float = 0.0   # 제 에너지 감각 칸(에너지 ÷ e_repro, 0~2)에 더하는 잡음 표준편차. 기본은 끔(옛 동작).
                                      # 끼니 한 번이 그 칸을 0.25 올린다. 감각만 흔들고 에너지는 안 건드린다. 임시 결정
    smell_length: float = 12.0    # 냄새가 줄어드는 거리 척도
    smell_gain: float = 0.25
    n_spare_in: int = 13          # 2~4단계 입력 자리: 호르몬 4, 듣기 4, 혈연 1, 이웃이 먹음 1, 흔적 3

    # --- 뇌 (T12) ---
    h_max: int = 64               # 은닉 뉴런 최대 수(배열 크기)
    h_init: int = 16              # 처음 개체의 활성 뉴런 수
    h_min: int = 1
    n_spare_out: int = 6          # 2~4단계 출력 자리: 잠, 신호 2, 주기, 쌓기, 예비 1
    init_w_in: float = 0.1
    init_w_rec: float = 0.1
    init_w_out: float = 0.1
    init_bias_thrust: float = 1.0  # 처음에는 앞으로 가려는 쪽으로 기울여 둔다
    init_bias_repro: float = 1.0   # 처음에는 번식하려는 쪽으로 기울여 둔다

    # --- 변이 (T12) ---
    mutation_enabled: bool = True
    sigma_init: float = 0.02      # 가중치 변이 크기(유전자 자리는 있지만 기본은 고정)
    sigma_min: float = 0.003
    sigma_max: float = 0.2
    sigma_tau: float = 0.0        # 변이 크기 자체가 변하는 정도(log 정규). 0이면 고정
    p_hidden_change: float = 0.03  # 출생 때 활성 뉴런 수가 +-1 될 확률
    color_sigma: float = 0.02     # 색 유전자 변이(화면에서 계통을 구분하는 용도)

    # --- 2단계: 마음 (기본은 꺼짐) ---
    mind_enabled: bool = False    # 호르몬, 보상으로 조절되는 평생 학습, 호기심, 잠
    eta_init: float = 0.01        # 처음 개체의 학습률 유전자
    eta_max: float = 0.2
    alpha_init: float = 0.05      # 처음 개체의 뉴런별 가소성 유전자 표준편차
    trace_decay: float = 0.8      # 활동 흔적이 남는 정도(스텝마다 곱함)
    hebb_decay: float = 0.001     # 배운 것이 스텝마다 흐려지는 정도
    plast_cost: float = 0.002     # 스텝당 학습 비용 = plast_cost * (학습률 / eta_max) * (활성 뉴런 수 / h_max)
    eta_gene_floor: float = 0.0   # 학습률 유전자의 아래 끝(0 = 끔 · 옛과 같다). 켜면 태어날 때 유전자가 이 값 아래로 못 내려가고, 학습 비용도 max(유전자, 이 값)에 붙는다 — 가소성 없이 태어나는 사람은 없다. `brain2_ctx_eta_floor`와 같은 값으로 켠다(임시 결정)
    learn_off_frac: float = 0.0   # 평생 배움이 없는 개체의 몫(0 ~ 1 · 0 = 끔 · 옛과 비트까지 같다). 개체 id 해시로 정해 s.learn_off에 적고 스텝 끝에 배운 값을 갓난 값으로 되돌린다(learn_off.py). 타고난 회로 · 몸 · 진화 · 비용 규칙은 그대로. 유전 아님
    n_proto: int = 8              # 개체가 기억하는 감각 패턴 수
    proto_lr: float = 0.05        # 패턴이 새 경험 쪽으로 움직이는 정도
    link_cap: float = 20.0        # 패턴 사이 연결 세기 상한
    hormone_rate_hunger: float = 0.02
    hormone_rate_stress: float = 0.05
    hormone_rate_dopamine: float = 0.2
    hormone_rate_boredom: float = 0.01
    reward_baseline_rate: float = 0.05  # 기대 보상이 따라가는 속도
    fatigue_rate: float = 0.002   # 깨어 있을 때 스텝당 쌓이는 피로
    sleep_recover: float = 0.01   # 잘 때 스텝당 풀리는 피로
    sleep_min_fatigue: float = 0.3  # 이보다 덜 피곤하면 잠들 수 없다
    sleep_basal: float = 0.6      # 자는 동안 기초 대사 배율
    sleep_one: bool = False       # 몸의 잠 = 뇌 2.0 잠 스위치(켜면 피로는 잠을 켜고 끄지 않고 남아서 배움만 줄인다 · 꺼지면 옛 두 겹 그대로)
    sleep_forget: float = 0.01    # 자는 동안 약한 학습 흔적이 스텝마다 지워지는 정도
    sleep_keep: float = 0.3       # 이보다 센 학습 흔적은 자는 동안 지워지지 않는다
    perturb_sigma: float = 0.0    # 0보다 크면 학습 규칙이 노드 섭동으로 바뀐다: 은닉 뉴런이 움직임 출력(추력, 회전)으로
                                  # 보내는 값을 이 크기의 잡음으로 흔들고, 흔든 뒤 보상이 오면 그쪽으로 배운다.
                                  # 잠·번식·신호 출력은 흔들지 않는다. 0이면 헤브 학습(기본).
                                  # 실행 중에 0과 양수 사이를 넘나들면(각본 포함) 학습 흔적이 0에서 다시 시작한다

    # --- 3단계: 사회 (기본은 꺼짐) ---
    social_enabled: bool = False  # 신호 내기·듣기, 혈연 알아보기, 이웃이 먹는 것 보기, 에너지 주기
    hear_range: float = 24.0
    signal_cost: float = 0.0005   # 스텝당 신호 비용 = signal_cost * (|신호1| + |신호2|)
    give_rate: float = 0.02       # 주기 출력 1일 때 스텝당 건네는 에너지
    give_loss: float = 0.1        # 건네는 중에 사라지는 비율
    give_min_energy: float = 1.0  # 이보다 에너지가 적으면 주지 못한다

    # --- 먹이 종류 (기본은 꺼짐. 어느 단계 묶음에도 들어 있지 않다) ---
    food_kinds_enabled: bool = False  # 먹이가 두 종류이고 한쪽은 독이다. 어느 쪽이 독인지는 때때로 바뀐다
    kind_flip_period: int = 1500  # 이 스텝마다 어느 종류가 독인지 다시 정한다(무작위라 안 바뀔 때도 있다)
    kind_seed: int = -1           # 어느 종류가 독인지 정하는 씨앗. -1이면 seed. 겨루기 마당이 원래 세계의 독 순서를 잇게 할 때 쓴다
    kind_step0: int = 0           # 독 순서를 셀 때 스텝에 더하는 값(겨루기 마당이 체크포인트 스텝부터 이어 세게)
    poison: float = 1.0           # 독인 먹이를 먹으면 잃는 에너지(먹이 자체의 에너지도 사라진다)
    kind_ratio: float = 0.5       # 새로 나는 먹이 가운데 음수로 보이는 종류(종류 1)의 비율. 보통 먹이와 거름 먹이에 같이 쓴다

    # --- 다툼 (기본은 꺼짐. 어느 단계 묶음에도 들어 있지 않다) ---
    conflict_enabled: bool = False  # 공격: 닿은 이웃의 에너지를 깎고 일부를 얻는다(포식·처벌의 수단)
    attack_damage: float = 0.2    # 공격 출력 1일 때 스텝당 상대가 잃는 에너지
    attack_gain: float = 0.5      # 깎은 에너지 중 공격한 쪽이 얻는 비율(나머지는 사라진다)
    attack_cost: float = 0.02     # 공격 출력 1일 때 스텝당 드는 비용(빗나가도 든다)
    attack_team_steps: int = 0    # 함께 쳐야 먹히는 치기(0 = 끔, 옛 동작과 비트까지 같다). 켜면(창 W 스텝) 맞은 대상을 이 공격자가 아닌 다른 개체가
                                  # W스텝 안(같은 스텝 포함)에 마지막으로 쳤을 때만 피해가 다 들어가고, 아니면 피해가 attack_solo_frac배로 준다.
                                  # 얻는 몫(attack_gain)은 실제로 깎인 피해에 비례하고 비용은 그대로. norm_enabled 없이 conflict_enabled만 있으면 된다.
                                  # 생물학 근거: 침팬지·늑대·사자는 혼자서는 제압이 안 되는 상대를 여럿이 제압한다(Boesch 1994 · Wrangham의 연합 공격). 임시 결정
    aim_mode: str = "off"         # 손을 뻗는 행동(주기 · 치기 · 동물 치기 · 물건 들기 · 아기 안기)의 대상. off = 방향과 상관없이 닿는 가장 가까운 하나
                                  # (옛 동작과 비트까지 같다). on = 머리 방향 앞쪽 각(aim_fov) 안에서만, 상구가 주목한 개체가 있으면 그 개체, 없으면 머리 방향에
                                  # 가장 가까운 것. 치기 하나는 사람과 동물 가운데 하나만 맞힌다. norm_aim=marked의 조준도 대신한다.
                                  # measure = 동작은 off와 같고 on이면 누구였을지만 센다. 젖은 그대로(자동)
    aim_fov: float = 3.49         # 손이 닿는 앞쪽 각의 전체 크기(라디안, ±100° = 시야와 같게). (0, 2π]. 임시 결정
    aim_combo: bool = False       # 조합 행동 ① 누구 × ② 동작(docs/combo-action-design.md): 주기 · 치기마다 "어떤 이를 찾는가"의 무게로 앞쪽 후보를 점수 매겨 대상을 고른다.
                                  # 무게 = 타고난 값(개체마다 평균 0의 작은 무작위 · 대물림) + 작업 기억 칸 넷이 바꾸는 몫 + 살면서 배운 몫(도파민).
                                  # aim_mode=on · brain2_sc · brain2_amyg가 켜져 있어야 한다. 끄면 비트까지 같다
    aim_combo_eta: float = 0.05   # 배운 몫의 배움 속도. 임시 결정
    aim_combo_decay: float = 0.9  # 고른 흔적이 스텝마다 남는 몫 [0, 1). 임시 결정
    aim_combo_sd: float = 0.1     # 타고난 무게를 처음 뽑는 폭. 임시 결정
    aim_last: bool = False        # 조합 ④ "방금 그 상대": 마지막으로 고른 상대의 서명을 붙들고 ①의 9번째 특징으로 더한다. aim_combo · body_sig 필요
    aim_last_sim: float = 0.9     # 보이는 서명이 붙든 것과 이만큼(코사인) 닮아야 "그 이". 임시 결정
    aim_hand: bool = False        # 조합 ③ 무엇으로: 빈손 · 첫째 손 · 둘째 손을 골라 치고, 물건 손을 골라 주면 그 물건을 건넨다. aim_combo · carry_enabled 필요
    aim_grab: bool = False        # 붙잡기: 몸 출력 빈칸(BOUT_SPARE + 1)이 켜지면 빈 첫째 손으로 앞의 개체를 잡는다. aim_combo · body_enabled 필요
    aim_grab_cost: float = 0.02   # 잡고 있는 한 스텝의 에너지(출력 1일 때 · 장부 L_MOVE). 임시 결정
    body_walk_gain: float = 0.0   # 걷기 빠르기 출력(BOUT_WALK): m = 1 + 이 값 × 출력(−1 ~ 1). 추력의 힘 · 속도 상한 × m, 추력 비용 × m². 0 = 끔. [0, 0.5] · body_enabled 필요. 임시 결정
    hand_feels_infant: bool = False   # 손 감각 칸(carry_enabled)이 안은 아기도 느낀다(값 −1). 끄면 옛 동작(아기를 안아도 빈손 0). 임시 결정
    attack_solo_frac: float = 0.25  # 혼자 쳤을 때 피해에 곱하는 몫. [0, 1]. attack_team_steps가 0이면 안 쓴다. 임시 결정
    fight_extra: float = 0.0      # 맞공격 추가 손실(매-비둘기 판). 같은 스텝에 서로를 친 두 개체가 각자 이만큼 더 잃는다
                                  # (가진 것까지, L_LOST로 — 에너지는 안 생긴다). 0이면 꺼짐(옛 세계와 같은 해시).
                                  # 임시 결정. 지금 값(출력 1)에서 친 쪽 순이득 = 0.2 × 0.5 − 0.02 = 0.08, 맞은 쪽 −0.2,
                                  # 맞공격 각자 −0.12라 치기가 늘 이긴다(죄수의 딜레마). fight_extra > 0.08(친 쪽 이득)이면
                                  # 맞공격(−0.12 − x)이 맞고 물러서기(−0.2)보다 나빠져 매-비둘기가 되고, 매 비율 평형은
                                  # 0.08 ÷ x. 켤 값 제안 0.16(평형 매 비율 0.5) — 손셈은 결과 문서 "규범의 씨앗" 절
    fight_rule: str = "mutual"    # fight_extra가 걸리는 때. "mutual" = 위(같은 스텝에 서로 친 쌍, 공격의 0.5%만 걸림).
                                  # "hawk" = 맞은 쪽의 이번 스텝 뇌 공격 출력이 0 위(매)면 친 쪽·맞은 쪽이 각자 fight_extra를
                                  # × min(맞은 쪽 출력, 1) 더 잃는다(매끼리 싸움 비용). 임시 결정(출력 1 기준): 매-매 각자 −0.12 − 2x < 비둘기 −0.2 ⇔ x > 0.04,
                                  # 평형 매 비율 0.04 ÷ x, 켤 값 제안 0.08(→ 0.5). 결과 문서 "매-비둘기 판 다시 설계" 절

    # --- 혹독한 세계 장치 (기본은 꺼짐. 켜려면 확장 크기: preset=ext) ---
    season_enabled: bool = False  # 겨울: 해마다 해의 끝 winter_len 스텝 동안 풀이 줄고 기초 대사가 는다.
                                  # 해의 위상(sin, cos)이 입력 두 칸으로 들어온다.
                                  # 해 위상은 절대 스텝 기준이라, 각본이 중간에 켜면 겨울 중간에서 시작할 수 있다
    spoil_enabled: bool = False   # 부패: 난 지 spoil_after 스텝이 지난 먹이(사체 포함)가 스텝마다 spoil_rate 비율로 줄고,
                                  # spoil_min_frac * food_energy 아래로 내려가면 사라진다. 줄어든 에너지는 장부의 L_LOST로 간다.
                                  # 난 스텝(f_born)이 없던 옛 체크포인트는 0으로 채워 읽으므로, 켜자마자 모든 먹이가 오래된 것이 된다
    season_period: int = 4000     # 한 해의 길이(스텝). 임시 결정
    winter_len: int = 1200        # 겨울의 길이(해의 끝 이만큼). 해 길이의 3할. 임시 결정
    winter_mult: float = 0.3      # 겨울의 풀(먹이 유입) 배수. 겨울 밖은 해 평균이 1이 되도록 1보다 크게 잡힌다. 임시 결정
    autumn_len: int = 0           # 가을 열매철: 겨울 바로 앞 이만큼의 스텝 동안 풀이 autumn_mult배로 몰린다. 0이면 꺼짐.
                                  # 겨울이 켜져 있어야 한다. 해 평균 1은 그대로 지켜진다(나머지 철 배수가 그만큼 낮아진다)
    autumn_mult: float = 1.0      # 가을의 풀(먹이 유입) 배수. 1 이상. 지구의 가을 열매 몰림. 임시 결정
    winter_basal_mult: float = 1.5  # 겨울의 기초 대사 배수. 지구 온혈동물의 겨울/여름 1.0~1.5배
                                  # (docs/research/earth-references.md). 임시 결정
    spoil_after: int = 400        # 먹이가 난 뒤 이만큼 지나야 썩기 시작한다. 임시 결정
    spoil_rate: float = 0.00115   # 썩는 동안 스텝마다 줄어드는 비율(반감기 약 600스텝). 임시 결정
    spoil_min_frac: float = 0.05  # 남은 에너지가 food_energy의 이 비율 아래면 먹이가 사라진다. 임시 결정
    spoil_winter_mult: float = 0.2  # 겨울의 부패 속도 배수. 지구는 여름이 겨울보다 3~7배 빨리 썩는다
                                  # (docs/research/earth-references.md). 겨울이 꺼져 있으면 쓰이지 않는다. 임시 결정
    carry_enabled: bool = False   # 들기: 개체가 먹이 한 알을 들고 다니고 내려놓는다(물건 = 먹이 칸 하나, 손 하나).
                                  # 켜면 먹이 상한은 들판 알(든 적 없는 알, 사체 제외)만 센다.
                                  # 들판 아닌 물건이 max_agents칸을 채우면 들지 않은 것 가운데 가장 오래된 것이 밀려난다
    carry_cost_mult: float = 1.3  # 들고 있을 때 이동 비용 배수. 지구 참고값 없음. 임시 결정
    # ---- 도구(돌 · 막대기): 물리 성질만 준다 — 줍거나 쓰게 하는 행동 규칙 · 보상은 없다(들기 출력으로 집고 치기 출력으로 친다). 꺼져 있으면 옛과 비트까지 같다 ----
    tool_enabled: bool = False    # 켜면 씨앗이 정한 자리에 돌 tool_stone_n개 · 막대기 tool_stick_n개가 놓인다(없어지면 다시 놓인다). 에너지 0 · 못 먹고 · 안 썩고 ·
                                  # 먹이 상한에 안 걸리고 · 사라지지 않는다. 들 수 있다(손 하나 — 도구를 들면 먹이 · 아기를 못 든다). carry_enabled가 필요하다
    tool_stone_n: int = 0         # 세계에 놓는 돌의 수
    tool_stick_n: int = 0         # 세계에 놓는 막대기의 수
    tool_strike_mult: float = 1.3   # 돌이나 막대기를 쥔 채 치면 피해 배수(사람 대 사람 · 사람 대 동물). 출처: Brennan, Moore & Shepherd 2006, Injury Prevention 12:395
                                    # (영국 응급실 폭력 상해 약 24,660명 · 둔기의 상해 오즈비 1.35 대 주먹 · 95% CI 1.14 ~ 1.58 · 범위 1.0 ~ 2.0).
                                    # 돌 쥔 주먹 실측은 못 찾아 같은 값. 임시 결정
    tool_stick_reach: float = 1.0   # 막대기를 쥐면 치기의 닿는 거리에 더하는 값(세계 단위). 팔 0.44H · 막대 1.5 m → 팔 + 막대 = 팔의 약 3배.
                                    # 지금 닿는 거리 2 · agent_radius + 0.5의 팔 몫 0.5를 3배(+1.0). 건네기 · 들기의 닿는 거리는 그대로. 임시 결정
    tool_load: float = 0.05         # 도구를 들었을 때 이동 비용 곱 = 1 + (carry_cost_mult − 1) × 이 값(hum_infant_load와 같은 꼴 — 도구 몸무게 몫).
                                    # 근거: 짐이 몸무게 1% 늘 때 걷기 비용 약 1.1 ~ 1.3% 증가(Schertzer & Riemer 2014, Appl Ergon 45:1422 ·
                                    # Wall-Scheffler 2022, Evol Hum Sci 4:e36 · docs/research/raw/2026-12-05-hands-and-tools-physical-values.md). 임시 결정
    # ---- 도구 2단계: 둘째 손 · 던지기. 물리 성질만 — 줍기 · 던지기 · 쓰기를 끌어내는 행동 규칙 · 보상 · 반사는 없다. 꺼져 있으면 옛과 비트까지 같다 ----
    hand2_enabled: bool = False   # (뇌 2.0에서는 쥐기 명령이 쌓기 통로 CH_DEPOSIT를 빌리고 감각은 뇌 블록 빈칸 hand2_in — 거름 쌓기는 멈춘다) 켜면 둘째 손(a_held2)이 생긴다: 물건(먹이 알 · 돌 · 막대기)만 든다(아기는 첫째 손만 — 한 손에 아기, 다른 손에 돌).
                                  # 쥐기 명령은 몸 출력의 빈칸 BOUT_SPARE 첫 칸(> 0 쥠 · ≤ 0 놓음 · 첫째 손과 같은 규칙), 감각은 몸 입력의 빈칸 BIN_HELD2(먹이 1 · 돌 0.5 · 막대기 −0.5 · 빈손 0).
                                  # 이동 비용은 손마다 짐 몫의 초과분을 더하고(곱하지 않는다), 어느 손이든 도구를 쥐면 치기 피해 배수가 한 번 걸린다. carry_enabled · body_enabled가 필요하다
    throw_enabled: bool = False   # 켜면 도구(돌 · 막대기)를 쥔 손이 놓는 스텝에 그 개체의 치기 출력(근육이 덮어쓴 뒤 값) > 0이면 도구가 머리 방향 앞으로 날아간다(먹이 알은 안 날린다).
                                  # 던진 스텝에는 근접 치기를 하지 않는다(치기 한 번의 비용은 던질 때 한 번만). tool_enabled가 필요하다
    throw_range: float = 20.0     # 날아가는 거리 = 이 값 × min(1, 치기 출력)(세계 단위). 숙련자 돌 최대 사거리 25 ~ 35 m ≈ 키의 15 ~ 20배(Wilson 2016) ·
                                  # 이 세계에서 팔 0.44H ≈ 0.5단위 → H ≈ 1.14단위 → 17 ~ 23단위. 임시 결정
    throw_hit_near: float = 0.58  # 맞을 확률: 던진 자리에서 throw_range / 4 안의 후보(Milks 2019 창 던지기 5 m 58%를 돌에 빌림). 임시 결정
    throw_hit_far: float = 0.17   # 후보가 throw_range만큼 멀 때(같은 실험 20 m 17%). 둘 사이는 직선으로 잇는다(미숙련자는 절반쯤이라는 2차 자료). 임시 결정
    meat_spoil_mult: float = 3.0  # 고기는 부패 속도에 이 배수를 곱한다. 지구: 씨앗·견과 ≪ 과일 ≪ 고기
                                  # (DeVault et al. 2004 [2차]). 임시 결정
    prey_enabled: bool = False    # 큰 사냥감: 유입의 prey_inflow_frac 몫에서 태어나 먹이 자리를 떠돈다.
                                  # 켜면 먹이 상한은 들판 알만 센다. 실행 중에 끄면 산 사냥감은 사라지고(에너지는 장부의 L_LOST)
                                  # 쌓여 있던 사냥감 몫은 풀 몫으로 돌아간다
    max_animals: int = 64         # 동물 배열 크기(사냥감과 다른 동물이 함께 쓴다). 실행 중에 바꿀 수 없다
    n_prey: int = 4               # 산 사냥감 수의 상한. 드물게 두어 찾아다니게 한다. 임시 결정
    prey_hp: float = 20.0         # 사냥감 체력. 공격 피해 0.2/스텝으로 혼자 100스텝, 넷이면 25스텝에 쓰러진다. 임시 결정
    prey_regen: float = 0.05      # 쉰 뒤 스텝당 아무는 체력. 임시 결정
    prey_rest: int = 100          # 이만큼 맞지 않아야 아물기 시작한다(스텝). 임시 결정
    prey_strike: float = 0.12     # 사냥감 반격의 스텝당 총량. 그 스텝의 공격자 수로 나눠 각자 잃는다.
                                  # 혼자 100스텝이면 12 + 공격 비용 2 = 14로 얻는 것보다 크다. 임시 결정
    prey_sat_n: int = 4           # 한 스텝 피해는 공격자 이만큼의 몫까지만 쌓인다. 지구: 엘크 사냥 4마리에서 포화
                                  # (MacNulty et al. 2012, 2014). 임시 결정
    prey_meat: int = 24           # 쓰러지면 남기는 고기 알 수. 넷이 나누면 각 6(배를 채우는 양). 임시 결정
    prey_inflow_frac: float = 0.3  # 유입 가운데 사냥감 몫. 겨울에도 줄지 않아 사냥이 되면 겨울 먹이가 0.3배에서
                                  # 약 0.51배로 는다. 사냥감이 다 차 있으면 넘친 몫은 풀 배수를 곱해 풀로 간다. 임시 결정
    prey_bite: float = 0.0        # 물어뜯기: 친 개체가 입힌 피해(포화 뒤 몫)만큼 사냥감 몸 에너지의 이 비율을 곧바로 얻는다.
                                  # 뜯긴 몸은 아물 때 사냥감 몫(budget[2])에서 다시 찬다. 0이면 꺼짐(설계 일곱째 판). 임시 결정
    prey_life: int = 12000        # 사냥감 수명(스텝). 다하면 고기 없이 사라진다(장부의 L_LOST). 임시 결정
    prey_stay: int = 1500         # 한 먹이 자리에서 맴도는 스텝 수. 임시 결정
    prey_graze_speed: float = 0.1  # 맴돌 때 속도(v_max 배수). 임시 결정
    prey_travel_speed: float = 0.3  # 다른 먹이 자리로 옮겨 갈 때 속도(v_max 배수). 임시 결정
    prey_radius: float = 2.0      # 사냥감 반지름. 개체(1)보다 크다. 임시 결정, 개체 지름과 같은 크기
    prey_graze_r: float = 18.0    # 목적지에서 이 거리 안을 맴돈다. 임시 결정, 먹이 자리 퍼짐(patch_sigma)과 같은 크기
    prey_wander_turn: float = 0.3  # 맴돌 때 스텝마다 방향을 흔드는 폭(rad, ±이 값 안 균등).
                                  # 임시 결정, 개체의 한 스텝 최대 회전(max_turn)과 같은 크기
    # 때 맞춤이 값을 하는 자리(설계 docs/superpowers/specs/2026-11-29-sync-prey-design.md). 숫자는 모두 임시 결정
    sync_prey_enabled: bool = False   # 사냥감 곁에서 울린 개체는 같은 스텝에 같이 울린 곁의 남이 많을수록 사냥감 몸에서 더 얻는다.
                                      # 사회 장치(신호)와 사냥감이 켜져 있어야 한다. 공격·물어뜯기와 따로 켜고 끈다
    sync_channel: int = 0             # 울림을 보는 신호 채널(0 = 신호 1번 sig[:, 0], 1 = 신호 2번). 울림 = 지난 스텝 ≤ 0 → 이번 스텝 > 0
    sync_range: float = 16.0          # 가장 가까운 산 사냥감이 이 거리 안이면 그 사냥감의 곁이다
    sync_bite: float = 0.15           # 값이 1인 울림 하나가 사냥감 몸에서 얻는 에너지(개체의 빈 자리와 사냥감 몸을 넘지 않는다)
    sync_shape: str = "lin"           # 값의 꼴(곁 n명 가운데 k명 울림): lin (k−1)/(n−1) · f75 k ≥ max(2, ⌈0.75n⌉)이면 1 · s50 max(0, 2k/n − 1)
    sync_floor: float = 0.0           # 바닥 값 σ: 값을 σ + (1 − σ) × 값으로 바꾼다(곁에서 혼자 울려도 σ 몫은 얻는다)
    # 먹이사슬(사용자 12/02 19:13 · 19:16): 생산자(먹이 · 덤불) → 초식(사냥감 번식) → 우리 생물(잡식, 가운데) → 육식 포식자 두 종.
    # 모두 기본 꺼짐. 각 종은 자기 에너지(an_energy)로 먹고 · 대사를 치르고 · 문턱을 넘으면 둘로 나뉘고 · 바닥나면 굶어 죽는다(장부).
    # 숫자는 모두 임시 결정(짧은 판으로 맞춤 — animals.py 머리말 "먹이사슬")
    prey_breed: bool = False          # 초식 동물: 사냥감이 유입 몫에서 생기지 않고(그 몫은 풀로) 들판 먹이를 뜯어 먹고 번식한다. prey_enabled가 켜져 있어야 한다
    prey_breed_init: int = 24         # 산 초식 동물이 0이면 이만큼 들여온다(명시적 주입 L_INJECT — 처음과 사라졌을 때). 임시 결정
    prey_breed_e0: float = 8.0        # 들여온 한 마리의 몸 에너지. 임시 결정
    prey_breed_split: float = 16.0    # 몸이 이만큼이면 둘로 나뉜다(반씩). 임시 결정
    prey_breed_max: int = 60          # 산 초식 동물이 이만큼이면 더 나뉘지 않는다(배열 칸 지키기). 임시 결정
    prey_breed_basal: float = 0.004   # 스텝당 기초 대사(L_BASAL). 우리 생물 한 마리 쓰임(약 0.01)의 절반 아래. 임시 결정
    prey_breed_full: float = 24.0     # 몸이 이만큼이면 더 뜯지 않는다. 임시 결정
    prey_breed_reach: float = 3.5     # 중심 거리 이 안의 들판 먹이 한 알을 스텝마다 하나 뜯는다(덤불 · 사체 · 고기 · 더미 · 든 알은 안 먹는다). 임시 결정
    prey_breed_seek: float = 8.0      # 배가 덜 찼으면 이 안의 가장 가까운 들판 먹이 쪽으로 머리를 돌린다(0이면 안 찾는다). 임시 결정
    prey_grass: float = 0.0           # 풀: 세계 전체에서 스텝마다 자라는 양(에너지). 초식 동물만 뜯는다(사람은 풀을 못 삭인다) — 산 초식 동물이 똑같이 나눠 먹어 수가 늘면 한 마리 몫이 준다(버틸 수 ≈ prey_grass ÷ prey_breed_basal). 0이면 풀 없음(옛 동작). 임시 결정
    prey_grass_bite: float = 0.012    # 한 마리가 한 스텝에 뜯는 풀의 상한(기초 대사 0.004의 3배 — 넉넉해도 몸이 두 배 되는 데 1,000스텝). 임시 결정
    prey_breed_flee: float = 10.0     # 이 안에 포식자가 있으면 떠도는 걸음에 더해 옮겨 가는 속도로 달아난다(0이면 안 달아난다). 임시 결정
    predator_enabled: bool = False    # 육식 포식자(먹이 알 · 덤불은 못 먹고 우리 생물과 초식 동물만 사냥). 두 종은 마릿수 0이면 꺼진 것과 같다
    pred_solo_n: int = 4              # 혼자 다니는 빠른 종: 산 것이 0이면 이만큼 들여온다(L_INJECT). 0이면 이 종 없음. 임시 결정
    pred_solo_max: int = 14           # 이만큼이면 더 나뉘지 않는다. 10이면 포식이 사망의 약 10%, 14면 약 16%(짧은 판 t3 · t4). 임시 결정
    pred_solo_speed: float = 1.0      # 덮칠 때 속도(v_max 배수) — 우리 생물 최고 속도와 같다. 임시 결정
    pred_solo_hp: float = 10.0        # 체력. 붙잡힌 개체 혼자 붙잡힌 동안(8스텝) 다 치면 8 — 혼자로는 못 쓰러뜨린다. 임시 결정
    pred_solo_chase: int = 30         # 덮쳐 쫓는 최대 스텝(짧고 빠르다). 임시 결정
    pred_ambush_r: float = 6.0        # 혼자 다니는 종은 이 안에 들어온 것만 덮친다(그 밖은 숨어 기다린다). 임시 결정
    pred_pack_n: int = 6              # 무리로 다니는 종: 산 것이 0이면 한 무리로 이만큼 들여온다. 0이면 이 종 없음. 임시 결정
    pred_pack_max: int = 18           # 이만큼이면 더 나뉘지 않는다. 임시 결정
    pred_pack_speed: float = 0.75     # 쫓을 때 속도(v_max 배수) — 조금 느리다. 임시 결정
    pred_pack_hp: float = 6.0         # 체력. 임시 결정
    pred_pack_chase: int = 90         # 쫓는 최대 스텝(느리지만 오래). 임시 결정
    pred_pack_r: float = 24.0         # 이 안의 같은 종이 쫓는 대상을 함께 쫓고, 쉴 때는 이 두 배 안의 같은 종 쪽으로 모인다. 임시 결정
    pred_share_r: float = 8.0         # 무리 종의 사냥 몫은 잡은 자리 이 안의 같은 종이 나눠 먹는다. 임시 결정
    pred_wander_speed: float = 0.25   # 사냥하지 않을 때 걷는 속도(v_max 배수). 임시 결정
    pred_vision: float = 32.0         # 포식자가 먹이를 알아채는 거리(사방 — 냄새 · 소리). 우리 생물 시야(16)의 두 배. 16이면 512² 판에서 거의 못 만나 굶었다(짧은 판 t1). 임시 결정
    pred_radius: float = 1.5          # 포식자 반지름. 임시 결정
    pred_e0: float = 6.0              # 들여온 한 마리의 몸 에너지. 임시 결정
    pred_split: float = 10.0          # 몸이 이만큼이면 둘로 나뉜다. 임시 결정
    pred_full: float = 14.0           # 몸이 이만큼이면 사냥하지 않는다(배부름). 임시 결정
    pred_basal: float = 0.004         # 스텝당 기초 대사(L_BASAL). 임시 결정
    pred_eff: float = 0.8             # 잡은 몸 에너지 가운데 얻는 몫(나머지는 L_LOST). 임시 결정
    pred_grab: int = 8                # 닿으면 이만큼 붙잡은 뒤 죽인다. 그동안 붙잡힌 개체 아닌 남에게 한 번이라도 맞으면 놓친다(설계 ⑤). 임시 결정
    pred_eat: int = 40                # 잡은 뒤 먹으며 쉬는 스텝(사냥 안 함). 임시 결정
    pred_retreat: int = 60            # 놓친 뒤 물러나 쉬는 스텝. 임시 결정
    pred_giveup: int = 30             # 쫓다 그만둔 뒤 쉬는 스텝. 임시 결정
    pred_strike: float = 0.3          # 포식자 반격의 스텝당 총량(친 개체 수로 나눠 각자 잃는다 — 사냥감 반격 꼴). 임시 결정
    pred_regen: float = 0.02          # 쉰 뒤(prey_rest스텝 안 맞으면) 스텝당 아무는 체력. 임시 결정
    pred_meat: int = 6                # 쓰러지면 남기는 고기 알 수(몸 에너지를 나눈다). 임시 결정
    pred_carcass: int = 0             # 1이면 포식자가 잡아먹고 남긴 몫(1 − pred_eff)이 사라지지 않고 그 자리에 주검(사람) · 고기(초식 동물)로 남는다. 0 = 옛 동작(L_LOST)
    pred_mob_p: float = 0.0           # 함께 맞서기: 겨누거나 붙잡은 포식자가 한 번의 맞섬(pred_grab스텝) 동안 한 명에게 계속 맞을 때 물러날 확률. n명이면 1 − (1 − p)^n, 무리형은 n ÷ 곁(pred_share_r)의 무리 수. 0 = 꺼짐. 제안 0.5 — 사례(O'Connell 1988 · Boesch 1991)에서 어림 · 잰 값 아님 · 임시
    pred_throw_release: int = 0       # 1이면 던진 도구에 맞은 포식자도 붙잡은 것을 놓고 물러난다(가까이서 친 것과 같게 · 붙잡힌 이가 던져도 놓는다). 2면 붙잡힌 이가 아닌 다른 이가 던져 맞혔을 때만 놓는다(구하러 온 이 · review 지적). 0 = 옛 동작
    pred_life: int = 30000            # 포식자 수명(스텝, 다하면 L_LOST). 임시 결정
    pred_immig_p: float = 0.0         # 느린 유입: 0이면 한 종이 0마리인 스텝에 바로 들여온다(옛 동작). 0보다 크면 0마리인 스텝마다 이 확률로만(종마다 따로 · 스텝당). 임시 결정
    pred_human_hungry: float = -1.0   # 음수면 늘 사람(개체)도 겨눈다(옛 동작). 0 이상이면 새 대상을 고를 때 포식자 몸 에너지가 이 값 미만일 때만 사람이 후보(이어받기 포함). 임시 결정
    sig_hand_enabled: bool = False    # 손 신호 칸(측정 도구용): 도구가 스텝 사이에 hand_sig에 적은 값이 깬 개체의 신호 출력을 덮어쓴다
                                      # (신호 기록 직전 — 이웃이 듣는 값·신호 비용·울림 판정이 모두 손 값을 본다). 빈 칸(NaN)은 뇌 출력 그대로
    huddle_enabled: bool = False  # 뭉쳐 자기: 겨울에만 닿은(중심 거리 2 * agent_radius + 0.5 안) 다른 개체 수 n으로
                                  # 기초 대사를 min(huddle_cap, 1 - (1 + n) ** -huddle_exp)만큼 줄인다.
                                  # 붙어 있으면 생기는 물리 효과다. 겨울(season_enabled)이 켜져 있어야 한다
    huddle_cap: float = 0.4       # 줄이는 비율의 상한. 지구: 겨울 대사 6~53% 절약, 상한 0.3~0.5
                                  # (Gilbert et al. 2010 [2차]). 임시 결정
    huddle_exp: float = 0.33      # 머릿수 지수. 지구: 한 마리 대사가 대략 N^-0.33(Gilbert et al. 2010 [2차]).
                                  # 셋이 붙으면 약 0.37, 넷 이상은 상한에서 멈춘다. 임시 결정

    # --- 맛 기억 → 행동의 타고난 길(조건 맛 혐오 · 모두 0 = 꺼짐 = 옛과 비트까지 같다). 세기는 동물 자료를 본뜬 임시 결정: 한 번의 짝지음으로 그 먹이 섭취가
    # 크게 줄되(Garcia & Koelling 1966) 굶주림이 심하면 다시 먹는다. 좋은 기억에 더 끌리는 길은 넣지 않았다(조건 선호는 혐오보다 약하고, 잘 먹은 끼니가 모두 +1이라 먹이 전체의 이득이 돼 버린다)
    taste_act_sc: float = 0.0     # 상구: 먹이 칸의 두드러짐 −= 이 값 × 그 칸의 물든 시야 값(음수일 때만). 권장 0.7. taste_enabled · brain2_sc_food 필요
    taste_act_jaw: float = 0.0    # 턱: 입 앞 먹이의 기피 r = 이 값 × max(−맛 기억, 0). 턱 문턱이 θ + r(1 − θ)로 오르고 뇌줄기 섭식 반사는 에너지가 반사 문턱 × (1 − r)
                                  # 아래일 때만(막는 규칙이 아니다 — 센 턱 명령이나 굶주림이 이긴다). 권장 0.7. taste_enabled · 턱 문(body_jaw) 필요
    taste_act_nolike: float = 0.0 # 독 끼니의 좋아함(아편계 터짐)의 먹음 몫을 이 값만큼 깎는다(1 = 없앰). 아픔 길 · 편도체의 먹이 US · 먹음 감각은 그대로. 권장 1.0. brain2 필요
    # --- 맛 기억 (기본은 꺼짐. 켜려면 맛 블록 크기: preset=taste) ---
    taste_enabled: bool = False   # 개체마다 보이는 모양 둘(+로 보이는 먹이, -로 보이는 먹이)의 먹은 결과를 기억한다.
                                  # 기억으로 물든 시야 8칸과 기억 값 2칸이 확장 블록 뒤 맛 블록으로 들어온다.
                                  # 시야 칸 수가 8이어야 한다. 실행 중에 끄면 기억을 0으로 지운다
    taste_rate: float = 0.5       # 먹은 순간 기억이 결과(독 -1, 아니면 +1) 쪽으로 움직이는 비율.
                                  # 한 번이면 반, 두 번이면 3/4("한두 끼면 바뀐다"). 임시 결정
    taste_decay: float = 0.002    # 스텝마다 기억이 0 쪽으로 줄어드는 비율. 반감기 약 350스텝으로 독을 다시 정하는
                                  # 주기 1500의 4분의 1, 독이 실제로 바뀌는 평균 간격 약 3,000의 8분의 1.
                                  # 잊어야 피하던 모양을 다시 맛본다. 임시 결정
    taste_inherit: float = 0.0    # 자연 출생 때 새끼가 받는 기억 = taste_inherit * 부모 기억. 0이면 0에서 시작. 임시 결정
    # 맛 배움 속도 유전자 (기본은 꺼짐, 맛 기억이 켜져 있어야 한다. 설계 2026-11-07-individual-learning-design.md)
    taste_gene_enabled: bool = False  # 켜면 실제 배움 속도 = clamp(taste_rate + 개체의 taste_g, 0, 1).
                                      # taste_g는 물려받는 유전자(처음·옛 체크포인트는 0), 진화가 배움을 늘리고 줄일 수 있다
    taste_gene_sigma: float = 0.02    # 출생 때 taste_g에 더하는 변이 폭(선형 — 0 근처가 덫이 되지 않게). 30만 스텝(약 400세대)
                                      # 떠돌기만으로 약 0.4 퍼진다. 임시 결정
    taste_cost: float = 0.0005        # 스텝당 비용 = taste_cost × 실제 배움 속도(장치를 켰을 때만). 속도 0.5면 한 생(약 1,100스텝)
                                      # 약 0.28 — 끼니 한 번(1.0)의 4분의 1쯤, 독을 피한 이득(끼당 1.3 차이)보다 훨씬 작다. 임시 결정

    # 보고 배우기 (사회 학습, 기본은 꺼짐, 맛 기억이 켜져 있어야 한다. 설계 2026-11-07-social-learning-design.md)
    taste_field_only: bool = False    # 켜면 A · B 들판 먹이 끼니만 맛 기억과 끼니 기록(보고 배우기)에 적는다. 덤불 · 사체 · 고기 · 약초는 안 적는다. 끄면 옛 동작
    soc_taste_enabled: bool = False   # 켜면 가까이서 다른 개체의 끼니(어느 모양을 먹고 독이었나)를 보고 맛 기억이 조금 움직인다.
                                      # 속도는 개체마다 물려받는 유전자 soc_g(처음·옛 체크포인트는 0)
    soc_taste_mode: str = "outcome"   # outcome(결과를 보고 배움: 판정 대상), blind(눈가림 대조: 모양 칸을 동전으로 정함),
                                      # inert(끼니 기록·변이·비용은 있고 기억은 안 바뀜: 드리프트 기준선), what(결과는 늘 +1: 시험용)
    soc_rate: float = 0.05            # 보고 배울 때 기억이 결과 쪽으로 움직이는 비율의 바탕(직접 먹을 때 taste_rate보다 작다). 임시 결정
    soc_gene_sigma: float = 0.02      # 출생 때 soc_g에 더하는 변이 폭(taste_gene_sigma와 같은 꼴). 임시 결정
    soc_cost: float = 0.0005          # 스텝당 비용 = soc_cost × 보고 배우는 속도(장치를 켰을 때만, 뇌 유지비 칸에 더한다). 임시 결정
    soc_radius: float = 8.0           # 끼니를 볼 수 있는 거리. cell 이하여야 한다(이웃 격자 한 칸 안). 임시 결정

    # 부모의 학습 보조 투자 ("가르침" 후보, 기본은 모두 꺼짐. 설계 2026-11-26-parent-teaching-design.md)
    # 미숙기: 갓 태어난 새끼는 먹이를 덜 얻고 느리다. 연속으로 오른다(ramp = floor + (1 - floor) * min(1, a / juv_steps))
    juv_enabled: bool = False         # 켜면 미숙기의 효율·속도 상한·독 배수가 적용되고 곁 계수기·졸업표가 돈다
    juv_measure: bool = False         # 미숙기 동작은 안 바꾸고 곁 계수기·졸업표만 세는 읽기 전용 측정 모드
    juv_steps: int = 200              # 미숙기 길이(스텝). repro_min_age와 같게. 임시 결정
    juv_eat_floor: float = 0.5        # 나이 0의 들판 알 효율(얻는 에너지 = food_energy * ramp). (0, 1]. 임시 결정
    juv_move_floor: float = 0.3       # 나이 0의 속도 상한 비율(v_max * ramp). (0, 1]. 임시 결정
    juv_poison_mult: float = 1.0      # 미숙기 새끼가 독을 먹을 때 잃는 에너지 배수(1 이상). 기본은 안 건드림. 임시 결정
    juv_know_theta: float = 0.2       # "독 모양을 안다"의 문턱: 독 칸 기억이 -theta 이하. (0, 1]. 임시 결정
    juv_follow: float = 0.0           # 따름 반응(셋째 판 F1): 미숙기 새끼를 부모 쪽으로 끄는 세기 [0, 1]. 0이면 꺼짐. 임시 결정
    juv_follow_r: float = 3.0         # 부모와 이보다 멀 때만 끈다(먹는 반지름 1.5의 두 배). 임시 결정
    # 보여 주기: 어른이 끼니를 먹을 때 곁의 미숙기 관찰자가 보고 배우는 속도에 teach_gain * 강도를 더한다
    # (soc_taste_mode의 이름과 겹치지 않게 costonly·drift를 쓴다)
    teach_enabled: bool = False       # juv_enabled·soc_taste_enabled(outcome)·food_kinds_enabled가 필요하다
    teach_mode: str = "kin"           # kin(자기 새끼에게만: 판정 대상), costonly(비용만), any(아무 미숙기에게),
                                      # knower(독을 아는 부모만), drift(효과도 비용도 없음: 기준선)
    teach_gain: float = 0.5           # 강도 1일 때 관찰 속도에 더하는 몫. [0, 1]. 임시 결정
    teach_cost: float = 0.0005        # 스텝당 비용 = teach_cost * 강도(뇌 유지비 칸에 더한다). 임시 결정
    teach_cost_when: str = "near"     # near(곁에 미숙기가 있는 스텝마다), meal(boost가 붙는 끼니마다)
    teach_gene_sigma: float = 0.02    # 출생 때 show_g에 더하는 변이 폭. 임시 결정
    # 먹이 대주기(돌봄 대조): 미숙기 새끼에게 에너지를 건넨다
    feed_enabled: bool = False        # juv_enabled가 필요하다. 건네는 손실은 give_loss, 최소 에너지는 give_min_energy
    feed_rate: float = 0.02           # 강도 1일 때 스텝당 건네는 양의 바탕. 임시 결정
    feed_gene_sigma: float = 0.02     # 출생 때 feed_g에 더하는 변이 폭. 임시 결정

    # 규범의 씨앗: 가로채기와 벌주기 (기본은 모두 꺼짐·불활성. 설계 2026-11-26-norms-seed-design.md)
    # 켜려면 입력 크기 preset=norm_size(대조 갈래도 같은 크기). 값은 모두 임시 결정
    norm_measure: bool = False        # 세계 동작은 안 바꾸고 계수기만(가로챈 횟수·피해자·친족 비율·노출). conflict_enabled 필요
    norm_enabled: bool = False        # 표시와 벌 물리. conflict_enabled·social_enabled·norm_size·vision_sectors 8 필요
    norm_mode: str = "full"           # full(표시된 대상을 친 자발 공격은 벌) / inert(모든 공격이 가로채기, 위축·기억 갱신 없음)
                                      # / inert_sym(inert + 표시된 대상을 친 자발 공격은 친 쪽에 표시 안 붙음)
    norm_mark_src: str = "take"       # 표시가 붙는 원천: take(가로챔) / sig(신호 2번 출력 > norm_sig_theta) / none(잡음만)
    norm_mark_tau: int = 50           # 표시가 보이는 스텝(붙은 스텝 + τ). 평균 속도 0.15 × 50 ≈ 7.5 ≈ soc_radius
    norm_mark_noise: float = 0.0      # 개체 스텝마다 엉뚱한 표시가 붙는 확률. 정보량 기울기 칸에서 0.0005·0.002
    norm_sig_theta: float = 0.5       # sig 원천의 문턱(출력은 이미 tanh를 지난 값). 유병률 맞춤 관문에서 조정
    norm_pun_return: float = 0.1      # 벌의 집행자가 얻는 몫. = attack_cost ÷ attack_damage(한 번 맞힐 때 본전). [0, attack_gain]
    norm_aim: str = "marked"          # 자발 공격의 대상: marked(닿는 표시된 이웃이 있으면 그쪽) / nearest(가장 가까운 이웃)
    norm_inhibit: float = 0.8         # 위축: 가로채기 출력 × (1 − norm_inhibit × mem). 한 번 벌 받으면 0.2배. [0, 1)
    norm_mem_tau: int = 50            # 삼가기 기억이 스텝마다 1/τ씩 준다. 표시와 같은 시간 규모
    norm_mem_rate: float = 1.0        # 벌 받으면 mem += rate × (1 − mem). 맞은 본인은 한 번에 최대
    norm_mem_obs: float = 0.2         # 곁 이웃이 벌 받는 것을 보면 mem += obs × (1 − mem). soc_rate 0.05보다 큼(벌은 드문 사건)
    norm_mem_obs_mode: str = "outcome"    # outcome(본 벌로 배움) / blind(눈가림 대조) / off(보고 배우기 없음)
    norm_mem_inherit: float = 0.0     # 새끼의 mem 시작 몫. 줄일 후보(설계 약점 9). 구현 전(과제 19)이라 0만 허용
    norm_impulse: float = 0.0         # 떨리는 손: 개체마다 L스텝 구간이 충동 상태일 확률. 켤 때 0.015(맞은 피해 ≈ 수입의 14%).
                                      # norm_enabled 없이 conflict_enabled만으로 쓸 수 있다(끔·off 대조에도 위반이 있어야 한다)
    norm_impulse_len: int = 5         # 충동 구간 길이 L. 계산의 입력이 아니라 "상습 위반자" 모형의 가정이다. 대조 1·10
    norm_mix_period: int = 0          # 섞기: 이 주기마다 개체를 무작위 자리로 옮긴다(0이면 꺼짐). 켤 때 200
    norm_mix_frac: float = 0.2        # 섞기 때 옮기는 비율. 줄일 후보(설계 약점 9)
    norm_block_tag: int = -1          # 겨루기: 이 태그의 개체는 표시된 대상을 못 친다(비용도 안 든다). -1이면 꺼짐
    norm_block3_tag: int = -1         # 겨루기: 이 태그의 개체는 피해자가 자기가 아닌 표시된 대상만 못 친다. -1이면 꺼짐
    norm_loot_steps: int = 0          # 노획물 털이: 쳐서 얻은 에너지가 이 스텝 동안 "노획물"로 적혀 있고, 그동안 맞으면 친 쪽에게
                                      # 통째로 넘어간다(벌·가로채기·충동 모두, 손실 없이 — 에너지는 개체 사이를 옮겨 갈 뿐이다).
                                      # 창은 빈손에서 처음 얻은 스텝부터 센다. 0이면 꺼짐(옛 세계와 같은 해시). norm_enabled 필요
                                      # (노획물을 든 개체는 표시로 보인다 — 표시 원천 take). 임시 결정: 켤 때 norm_mark_tau와 같은 50
    norm_coal_steps: int = 0          # 연합 할인: 맞은 공격의 대상을 다른 개체가 이 스텝 안(같은 스텝 포함)에 마지막으로 쳤으면 "함께 침".
                                      # 함께 친 쪽은 공격 비용의 norm_coal_keep배만 내고, 이 공격으로 붙는 표시의 남은 수명도 그만큼만이다
                                      # (충동 공격도 포함). 0이면 꺼짐(옛 세계와 같은 해시). norm_enabled 필요. 난수 없음. 임시 결정
    norm_coal_keep: float = 0.5       # 함께 친 쪽이 내는 몫(비용·표시 남은 수명). [0, 1]. 1이면 계수(coal)만 세고 동작은 같다. 임시 결정
    norm_coal_on: str = "any"         # 함께 침으로 치는 대상: any(어떤 대상이든) / marked(맞은 순간 표시돼 있던 대상만)

    # --- 4단계: 판이 바뀌는 세계 (기본은 꺼짐) ---
    niche_enabled: bool = False   # 다닌 자리가 길이 되고, 쌓은 거름이 먹이를 끌어온다
    wear_rate: float = 0.002      # 지나갈 때 그 칸에 남는 흔적 = wear_rate * 속도.
                                  # 세계 평균이 포화의 0.1~0.2배에 머물게 잡았다(0.02면 세계 전체가 길이 된다)
    trail_decay: float = 0.0005   # 흔적이 스텝마다 흐려지는 정도
    trail_sat: float = 5.0        # 흔적이 이만큼 쌓이면 "다 닦인 길"
    path_bonus: float = 0.5       # 다 닦인 길에서 이동 비용이 줄어드는 비율
    deposit_rate: float = 0.01    # 쌓기 출력 1일 때 스텝당 땅에 넣는 에너지
    deposit_loss: float = 0.1     # 쌓는 중에 사라지는 비율
    soil_decay: float = 0.0002    # 거름이 스텝마다 사라지는 정도
    soil_ref: float = 50.0        # 세계 전체 거름이 이만큼이면 먹이 유입의 fert_frac이 거름 땅에 난다
    fert_frac: float = 0.5
    soil_use: float = 1.0         # 먹이 한 알이 날 때 그 칸에서 줄어드는 거름(1이면 넣은 만큼만 끌어온다)

    # --- 더미 (기본은 꺼짐. 읽는 법 docs/pile.md) ---
    # 켜면 쌓기(ACT_DEPOSIT) 출력이 거름 대신 그 자리의 먹이 더미(누구나 먹는다)를 쌓고, 더미는 천천히 썩는다. niche_enabled와 무관하게 돈다
    # (niche가 같이 켜져 있으면 쌓기의 거름 몫은 이 장치로 바뀐다). 숫자는 모두 임시 결정이다
    pile_enabled: bool = False
    pile_arm: str = "pile"        # pile = 본 장치 / scatter = ㉠ 더미 끔(쌓은 에너지가 무작위 자리의 보통 먹이로 돌아간다) /
                                  # move = ㉡ 더미가 무작위 칸에 놓인다(쌓은 자리와의 연결을 끊는다)
    pile_owner_random: bool = False   # ㉢ 측정용 주인 꼬리표를 쌓은 개체가 아닌 아무 산 개체로 적는다(세계의 움직임은 그대로)
    pile_rate: float = 0.05       # 쌓기 출력 1일 때 스텝당 내놓는 에너지. 임시 결정: deposit_rate 0.01로는 더미가 너무 작다 —
                                  # 20스텝 쌓으면 먹이 한 알(1.0) 가까이, 한 스텝 수입(약 0.01)의 수십 배
    pile_loss: float = 0.1        # 쌓는 중에 사라지는 비율(L_LOST). 임시 결정(deposit_loss와 같게)
    pile_decay: float = 0.002     # 더미가 스텝마다 썩는 비율(반감기 약 350스텝, L_LOST). 임시 결정
    pile_min_frac: float = 0.01   # 남은 에너지가 food_energy의 이 비율 아래면 더미가 사라진다. 임시 결정(한 번 쌓은 몫 0.045보다 작게)

    # --- 붙박이 열매 덤불 (기본은 꺼짐. 읽는 법 docs/bush.md) ---
    # 켜면 씨앗이 정한 자리에 사라지지 않는 덤불 칸(KIND_BUSH) bush_n개가 놓이고, 스텝마다 덤불마다 bush_regrow가 다시 자란다.
    # 곁에서 뜯는 개체 n마리는 스텝마다 bush_bite / n씩만 뜯는다(혼자면 통째로, 둘이면 반씩). 숫자는 모두 임시 결정이다
    bush_enabled: bool = False
    bush_arm: str = "bush"        # bush = 본 장치 / scatter = 대조 팔(덤불 칸을 안 놓고 같은 총에너지를 흩어진 보통 먹이 유입으로 넣는다)
    bush_n: int = 32              # 덤불 수. 임시 결정
    bush_regrow: float = 0.012    # 스텝마다 덤불 하나에 다시 자라는 양. 임시 결정(덤불 장치가 넣는 총에너지 = bush_n × bush_regrow)
    bush_cap: float = 4.0         # 덤불 하나에 들어갈 수 있는 상한. 넘는 몫은 흩어진 보통 먹이 유입으로 넘어간다. 임시 결정
    bush_reach: float = 3.0       # 덤불 중심에서 이 거리 안의 개체가 뜯는다(중심 거리). 임시 결정
    bush_bite: float = 0.03       # 스텝마다 덤불 하나에서 뜯을 수 있는 합계. 곁의 n마리가 나눠 bush_bite / n씩. 임시 결정
    bush_pick: float = 0.0        # 0 = 끔(곁의 n마리가 bush_bite / n씩). > 0이면 저마다 이 값 × 몸 크기까지 뜯고, 든 양이 모자란 스텝은 비례로 나눈다. 사람 기준 ≈ 0.032(bush.py 설명). 임시 결정
    bush_single: bool = False     # 켜면 덤불 하나에서 한 스텝에 한 마리만 뜯는다(차지한 개체 = 주인). 주인은 뜯을 수 있는 동안 자리를 지키고, 지난 스텝에 맞았으면 이번 스텝은 못 뜯고 자리를 잃는다.
    bush_tenure_steps: int = 0    # 0 = 끔. 켜면(bush_single과 함께) 덤불에 다시 자라는 양이 주인이 이어 지킨 스텝 수에 따라 bush_tenure_lo배 → 1배로 오른다(이 스텝 수에 다 참 · 주인이 바뀌면 처음부터). 덜 들어간 몫은 흩어진 먹이 유입으로 — 총에너지는 같다. 임시 결정
    bush_tenure_lo: float = 0.25  # 주인이 없거나 갓 차지한 덤불에 다시 자라는 몫(bush_regrow의 배수 · 0 ~ 1). 임시 결정
    bush_commons_knee: float = 0.0  # 0 = 끔. 켜면 덤불에 다시 자라는 양이 그 덤불에 남은 양에 따라 bush_commons_lo배(바닥남) → 1배(남은 양이 이 값 이상)로 오른다
                                  # — 바닥까지 뜯으면 덜 자라는 공유지. 덜 들어간 몫은 흩어진 먹이 유입으로(총에너지 같음 · 난수 안 씀). 임시 결정
    bush_commons_lo: float = 0.25  # 바닥난 덤불에 다시 자라는 몫(bush_regrow의 배수 · 0 ~ 1). 임시 결정
    bush_rotate: int = 0          # 0 = 끔. 켜면 이 스텝 수를 한 마디로 쳐서, 마디마다 덤불 bush_n곳 가운데 bush_rotate_open곳만 열려(다시 자람이 들어감) 있고 나머지는 그 마디 동안 다시 자람이 0이다
                                  # (든 양은 그대로 뜯을 수 있다). 안 들어간 몫은 흩어진 먹이 유입으로(총에너지 같음). 열릴 곳은 (seed, step // bush_rotate)만의 해시로 정해 난수 흐름을 안 쓴다. 임시 결정
    bush_rotate_open: int = 4     # 덤불 돌림이 켜져 있을 때 한 마디에 열리는 덤불 수(1 ~ bush_n). 임시 결정
    bush_twokey_steps: int = 0    # 0 = 끔(옛 동작과 비트까지 같다). W > 0이면 두 열쇠 덤불: 덤불마다 W스텝 안에(이번 스텝 포함) 뜯을 자격이 있던 서로 다른 개체가 둘 이상 있었어야 열리고,
                                  # 열리면 이번 스텝의 자격자들이 나눠 뜯는다(bush_single이 켜져 있어도 나눔 꼴 — 주인 규칙은 안 쓴다). 안 열리면 아무도 못 뜯고 든 양은 그대로다. 난수를 안 쓴다. 임시 결정
    bush_twokey_open: bool = False  # 짝 거절(두 열쇠와 함께만). 켜면 열쇠 "자격"이 곁에 있기가 아니라 '연다' 출력을 낸 개체다: 뜯을 수 있고(_can_bite) 쥐기 출력 act[ACT_CARRY] > 0
                                  # (쥐기 통로 CH_GRIP — 기저핵 문을 거친다 · 근육이 켜져 있으면 쥐기 힘이 문턱 이상). 상대는 안 고른다. 정족수 = W스텝 안에 연 서로 다른 개체 둘.
                                  # 열리면 이번 스텝에 연 개체끼리만 뜯는다. 끄면 옛 동작과 비트까지 같다. carry_enabled와는 같이 못 쓴다(쥐기가 물건도 든다). 임시 결정
    bush_twokey_first: float = 0.5  # 짝 거절: 둘 이상이 뜯을 때 "먼저 뜯는 쪽"(이번 스텝 쥐기 힘이 가장 센 개체 · 같으면 낮은 칸)의 몫. 나머지는 남은 몫을 똑같이 나눈다.
                                  # 0.5면 옛 나눔(모두 똑같이)과 같다. bush_twokey_open이 켜져 있을 때만 쓴다. 임시 결정(계획 0.7)
                                  # 주인이 없으면 뜯을 수 있는 개체 가운데 중심에 가장 가까운 개체가 차지한다. 덤불이 주는 총량은 같다. 임시 결정

    # --- 알 단속 (기본은 꺼짐. 읽는 법 kkumteul/egg.py) ---
    egg_steps: int = 0            # 0 = 끔(옛 동작과 비트까지 같다). N > 0이면 자연 출생한 새끼가 곧바로 움직이지 않고 알로 N스텝 지낸다(낳은 자리 = 어미 곁 · 감각 · 행동 없음 ·
                                  # 안 늙고 에너지를 안 씀). 치기 출력을 낸 개체가 곁의 알을 먹으면 알이 죽고 그 에너지가 통째로 옮겨진다. 알은 몸 시야에 표정 −1 · 어미의 서명으로 보인다.
                                  # conflict_enabled · body_enabled · body_sig · body_face가 켜져 있어야 한다. 임시 결정(50 = 번식 가능 나이 repro_min_age 200의 1/4쯤 — 알 시기가
                                  # 눈에 띌 만큼 길되 세대 간격을 크게 안 늘리는 값)

    # --- 대조 실행 (T14) ---
    passive: bool = False         # True면 자연 출생·사망을 끄고 기록된 사건을 무작위 개체에 적용

    # --- 몸 2.0 물결 1 (기본은 꺼짐. 설계 docs/body2.md) ---
    # 켜려면 입력·출력 크기 preset=body_size(대조 갈래도 같은 크기). 숫자는 모두 임시 결정이다.
    # 칸마다 스위치는 body_enabled가 켜져 있을 때만 뜻이 있다(꺼진 칸의 입력은 0, 출력은 안 읽는다)
    body_enabled: bool = False
    body_muscle: bool = True          # 근육 세 칸 식. 끄면 뇌 출력이 옛날처럼 그대로 행동이 된다(근육 상태·턱 문도 없음)
    body_jaw: bool = True             # 턱 문: 턱 근육이 문턱을 넘어야 먹는다(body_muscle이 켜져 있어야 뜻이 있다)
    body_gland: bool = True           # 분비·호르몬 수치·호르몬 효과 전부. 끄면 호르몬 수치는 0에 머문다
    body_reflex: bool = True          # 반사 항(감각 → 분비)
    body_pain: bool = True            # 통증 감각
    body_temp: bool = True            # 온도 감각(적응한 기준과의 차)과 반사의 추위
    body_balance: bool = True         # 평형(제 회전·속도 변화)
    body_proprio: bool = True         # 고유감각(근육 지친 몫·온몸의 힘)
    body_clock: bool = True           # 시간 감각(끼니·아픔 뒤 시간)
    body_da_learn: bool = True        # 도파민으로 배우기(body_gate). 임시 — 뇌 설계가 나오면 갈아 끼운다. 마음(mind_enabled)이 있을 때만
    # 근육 세 칸 식: 지치는 속도 F · 회복 R(끝없이 온 힘을 쓰면 남는 힘 ≈ R ÷ (F + R)), 켜짐·꺼짐 속도 L_on · L_off
    body_f_leg: float = 0.004         # 다리·돌기·쥐기. 33% — 물고기의 지속 속도 ÷ 돌진 속도쯤
    body_r_leg: float = 0.002
    body_f_jaw: float = 0.001         # 턱. 67% — 씹는 근육은 잘 안 지침
    body_r_jaw: float = 0.002
    body_f_strike: float = 0.05       # 치기. 9% — 빠른 근육: 몇 번 세게 치면 지침
    body_r_strike: float = 0.005
    body_f_voice: float = 0.004       # 소리
    body_r_voice: float = 0.004
    body_l_on: float = 0.7
    body_l_off: float = 0.5
    body_l_on_na: float = 0.3         # 노르아드레날린이 켜지는 빠르기를 (1 + 이 값 × 수치)배로(1까지)
    body_rest_sleep: float = 3.0      # 자는 동안 회복 R의 배수
    body_f_cort: float = 0.5          # 코르티솔이 F를 (1 − 이 값 × 수치)배로(근육이 덜 지침)
    body_force_floor: float = 0.05    # 치기·쥐기는 힘이 이 아래면 0
    body_gain_leg_da: float = 0.3     # 다리 힘 이득: 1 + 이 값 × 도파민 + 아래 값 × 노르아드레날린
    body_gain_leg_na: float = 0.3
    body_gain_strike_na: float = 0.3  # 치기 힘 이득: 1 + 이 값 × 노르아드레날린
    body_strike_5ht: float = 0.8      # 치는 명령 × (1 − 이 값 × 세로토닌)
    body_strike_cort: float = 0.8     # × (1 − 이 값 × 코르티솔) — 진 자 효과
    body_horm_brain: bool = False     # 켜면 세로토닌 · 코르티솔이 치는 명령에 직접 곱해지지 않고(위 두 줄의 곱을 끈다) 뇌의 치기 통로 문턱으로만 닿는다: 문턱 += −ln(1 − 값 × 호르몬) ÷ 문 기울기(두 호르몬의 합 · 값은 위 두 줄 그대로). 문이 닫힌 쪽에서는 옛 곱과 같은 크기이고, 센 충동은 문 겨루기에서 이겨 낼 수 있다. brain2_enabled 필요 · 끄면 옛과 같다
    body_repro_cort: float = 1.0      # 번식 명령 −= 이 값 × 코르티솔
    body_jaw_theta: float = 0.3       # 턱 힘(일하는 몫)이 이 문턱을 넘어야 먹는다
    body_jaw_bias: float = 1.5        # 턱 출력의 처음 편향(늘 물고 있는 쪽에서 출발 — 옛 뇌가 굶지 않게)
    body_jaw_reflex: float = 0.0      # 뇌줄기 섭식 반사(0 = 꺼짐 = 옛과 같다): 깬 개체의 에너지가 이 값 × 저장 상한 아래(= 배가 차지 않음)이고 뇌의 턱 출력이 음수(닫기 명령)가 아니면, 뇌의 턱 명령이 문턱에 못 미쳐도 턱 문이 열린다(문은 먹이가 닿았을 때만 읽히므로 '닿은 먹이 × 배 안 참 → 씹기'와 같다). 근거: 대뇌를 떼어 낸 쥐도 입에 닿은 먹이를 삼키고 위가 차면 멈춘다 — 다만 오래 굶은 것(몸 저장량)에는 먹는 양을 안 늘리므로 사람 쪽 값은 높은 쪽(0.9 ~ 1.0 = 배부르지 않으면 늘)이다(Grill & Norgren 1978 · Grill & Kaplan 2002). 배운 맛 기피는 대뇌가 있어야 선다(같은 1978 논문) = 앞뇌는 이 반사를 누를 수 있다 → 턱 출력 음수면 반사 없음. 값은 임시
    # 값(모두 에너지 장부에 적는다)
    body_cost_jaw: float = 0.0003     # 턱 활성 × 이 값(장부의 이동 칸)
    body_cost_grip: float = 0.0003    # 쥐기 활성 × 이 값(장부의 이동 칸)
    body_cost_gland: float = 0.0005   # 분비량 × 이 값(샘마다, 장부의 뇌 칸)
    body_arousal_na: float = 0.5      # 각성의 값 = (이 값 × 노르아드레날린 + 아래 값 × 코르티솔) × 기초 대사(장부의 기초 칸)
    body_arousal_cort: float = 0.3
    # 호르몬 수치: 수치 += 오름 × 분비량 × (1 − 수치) − 내림 × 수치
    body_up_da: float = 0.5
    body_dn_da: float = 0.3
    body_up_5ht: float = 0.1
    body_dn_5ht: float = 0.02
    body_up_na: float = 0.5
    body_dn_na: float = 0.2
    body_up_oxt: float = 0.05
    body_dn_oxt: float = 0.02
    body_up_cort: float = 0.02
    body_dn_cort: float = 0.005
    body_oxt_cort: float = 2.0        # 옥시토신이 코르티솔 내림을 (1 + 이 값 × 수치)배로
    body_oxt_social: float = 1.0      # 옥시토신이 사회 입력(닮음·듣기)에 (1 + 이 값 × 수치)를 곱함
    # 감각
    body_pain_decay: float = 0.1      # 통증은 스텝마다 이만큼씩 가라앉는다
    body_pain_hit: float = 1.0        # 맞으면 통증 += 이 값 × (1 − 통증)
    body_pain_poison: float = 0.5     # 독을 먹으면 통증 += 이 값 × (1 − 통증)
    body_temp_rate: float = 0.01      # 온도 적응 기준이 따라가는 빠르기
    body_since_scale: float = 200.0   # 시간 감각 = tanh(지난 스텝 ÷ 이 값)
    # 도파민으로 배우기(body_gate): mod = tanh(이득 × (도파민 − 깔린 평균))
    body_da_gain: float = 2.0
    body_da_rate: float = 0.02        # 깔린 평균이 따라가는 빠르기
    # 반사(유전): 처음 값 — 통증 → 코르티솔·노르아드레날린, 먹음 → 도파민·세로토닌, 닿음 → 옥시토신. 변이로 바뀐다
    body_reflex_pain_cort: float = 2.0
    body_reflex_pain_na: float = 2.0
    body_reflex_eat_da: float = 1.5
    body_reflex_eat_5ht: float = 0.5
    body_reflex_touch_oxt: float = 0.3
    body_reflex_sigma: float = 0.05   # 출생 때 반사 칸마다 정규 변이
    body_reflex_clip: float = 3.0     # 반사 값은 ±이 값에서 자른다

    # --- 몸 2.0 물결 1.5: 몸 쪽 감각 다섯 (모두 기본 꺼짐. body_enabled가 켜져 있을 때만 뜻이 있다) ---
    # 개체별 세계 상태 배열에만 쓰고 뇌 입력(obs)에는 넣지 않는다(뇌 배선은 뇌 2.0이 한다). 비용도 에너지 이동도 없다. 숫자는 모두 임시 결정이다
    body_sig: bool = False            # 무늬 서명(유전되는 8차원 · 평생 고정)과 방위 칸마다 가장 가까운 개체의 서명을 보는 것
    body_dir: bool = False            # 닿음 · 아픔의 방위(시야 S칸 + 시야 밖 1칸)
    body_orient_hit: bool = False     # 향하기 반사(기본 꺼짐 = 옛과 같다 · body_dir가 필요하다): 시야 밖(옆 · 뒤)에서 맞으면 그 스텝 끝에 몸 방향을 맞은 쪽으로 돌린다(맞은 방위가 시야 가운데 칸의 한가운데에 오게). 다음 스텝의 눈이 때린 것을 보고, 맞은 방위 칸(hit_in)도 그 칸에 적힌다 — 뇌가 아픔을 보이는 개체에 묶을 수 있다. 근거: 아픈 자극 쪽으로 머리 · 몸을 돌리는 향하기 반응은 타고난 것(상구가 살갗 감각도 받는다)이고, 한 스텝은 사람 시간으로 2.6일쯤이라 뒤에서 맞고도 누가 쳤는지 모르는 일은 드물다. 꺼져 있으면 시야 밖에서 맞은 아픔은 어느 개체에도 안 묶인다(잰 값: 맞은 일의 58 ~ 65%). 무엇을 할지는 정하지 않는다(다가갈지 · 물러날지 · 칠지는 뇌 몫)
    body_pain_cry: float = 0.0        # 아픔 소리(기본 0 = 꺼짐 = 옛과 같다): 이번 스텝에 맞은 산 개체가 이 확률로 소리를 낸다(뇌를 안 거치는 타고난 발성 · 비용 없음 · 난수 용도 S_BODY_CRY). 사람 값 0.65(아픈 자극에 소리를 낸 비율 — 신생아 채혈 · Maitre 2017 · 어른이 맞을 때의 값은 못 찾음 = 임시). 소리만으로는 아무 일도 없고 body_orient_cry가 듣는 쪽 반사다. 근거: docs/research/raw/2026-12-04-orienting-reflex-and-visual-field.md 2절
    body_cry_range: float = 0.0       # 아픔 소리가 들리는 반경(0 = hear_range를 쓴다). 사람: 외침은 트인 땅 100 m 안팎(Titze 2018) — 세계 길이의 미터 축척이 없어 임시로 말소리 반경과 같게 둔다
    body_face_ecc: float = 0.0        # 표정이 읽히는 이심각 한계(rad · 기본 0 = 어느 칸에서나 = 옛과 같다): 0보다 크면 칸의 가운데 각이 이 값 안인 칸에서만 see_face가 채워진다(서명 · 가까움은 그대로). 사람 값 0.262(15도 — 표정 고르기는 15도에서 크게 줄고 30도면 거의 못 함 · 얼굴이 누구인지는 16도쯤에서 80% 아래 · 넉넉히 잡으면 0.524 = 30도 · 임시). 근거 docs/research/raw/2026-12-04-peripheral-vision-crowding.md · 2026-12-04-orienting-reflex-and-visual-field.md
    body_orient_cry: bool = False     # 소리 쪽 향하기 반사(기본 꺼짐 = 옛과 같다 · body_pain_cry > 0이 필요하다): 반경 안에서 난 아픔 소리 가운데 가장 가까운 것이 시야 밖(옆 · 뒤)이면 그 스텝 끝에 몸 방향을 소리 쪽으로 돌린다(소리 난 자리가 시야 가운데 칸의 한가운데에 오게 — body_orient_hit와 같은 꼴). 이번 스텝에 저도 맞은 개체는 안 돈다(제 아픔이 먼저다). 근거: 갑작스런 소리 쪽으로 머리를 돌리는 정향 반사는 태어날 때부터 있다(위둔덕 · 같은 문서 1절). 한 스텝은 사람 시간으로 2.6일쯤이라 습관화는 넣지 않는다
    body_face: bool = False           # 표정 색(통증 · 두려움 · 공격 각성 — 남이 본다)
    body_amount: bool = False         # 통증의 양(맞아 잃은 에너지에 비례해 아프다)
    body_own: bool = False            # 에너지 변화 · 든 것의 값 · 든 것의 값 변화
    body_see_hit: bool = False        # 곁 개체의 최근 침이 보인다: 개체마다 "최근 침" 흔적(남을 친 스텝에 1, 스텝마다 body_see_hit_decay만큼 줄어듦)을 두고,
                                      # 시야 칸(see_slot)에 보이는 개체의 흔적 × 가까움 가운데 가장 큰 값 하나를 뇌 입력 몸 블록 칸 BIN_SEE_HIT에 넣는다(conflict_enabled 필요).
                                      # 몸 블록의 남김 칸을 쓰므로 입력 크기는 안 바뀐다. 끄면 옛 동작과 비트까지 같다. 임시 결정
    body_see_hit_decay: float = 0.05  # 최근 침 흔적이 한 스텝에 줄어드는 몫(0.05면 반감 약 14스텝). 임시 결정
    body_sig_init: float = 0.5        # 처음 무리의 서명 유전자 = 이 값 × 표준 정규(±1에서 자름)
    body_sig_sigma: float = 0.05      # 출생 때 서명 유전자 칸마다 정규 변이
    body_sig_noise0: float = 0.15     # 처음 무리의 발생 잡음 크기
    body_sig_noise_sigma: float = 0.02    # 출생 때 발생 잡음 크기의 변이
    body_sig_noise_max: float = 0.5   # 발생 잡음 크기의 상한(하한은 0)
    body_sig_blur: float = 0.3        # 멀리 볼수록 서명이 흐려진다: 보이는 서명 += 이 값 × (1 − 가까움) × 표준 정규
    body_pain_ref: float = 0.2        # body_amount: 맞은 몫 = body_pain_hit × min(1, 잃은 에너지 ÷ 이 값) — 온 힘의 공격 한 번에 잃는 양
    body_face_up: float = 0.7         # 표정이 목표보다 낮을 때 한 스텝에 따라잡는 몫
    body_face_decay: float = 0.2      # 표정이 목표보다 높을 때 한 스텝에 가라앉는 몫(천천히 — 몇 스텝 이어지는지는 몸이 정한다)
    body_face_na: float = 1.0         # 두려움 목표 = 이 값 × 노르아드레날린 + 아래 값 × 코르티솔(0~1로 자름)
    body_face_cort: float = 0.5

    # --- 뇌 2.0 "가" 단계 (기본은 꺼짐. 설계 docs/superpowers/specs/2026-11-30-brain-design.md) ---
    # 켜려면 입력·출력 크기 preset=brain2_size(대조 갈래도 같은 크기)에 mind_enabled·body_enabled가 필요하다. 숫자는 모두 임시 결정이다.
    # 아래 스위치는 brain2_enabled가 켜져 있을 때만 뜻이 있다(병변 실험용). 모두 끄면 행동이 몸 2.0 세계와 같다
    brain2_enabled: bool = False
    brain2_stem: bool = True          # 뇌간·시상하부: 충동 · 타고난 보상 · 공격 각성
    brain2_nm: bool = True            # 조절물질 핵: 터짐 일곱 · 깔린 수치
    brain2_thal: bool = True          # 시상: 적응 · 이득 · 정규화 · 문
    brain2_critic: bool = True        # 기저핵의 비평가(δ)
    brain2_gate: bool = True          # 기저핵의 Go/NoGo 문(배움 포함)
    brain2_stn: bool = True           # 시상밑핵: 가까운 선택 앞의 잠깐 멈춤
    brain2_clock: bool = True         # 사건 시계(미세 자극)
    brain2_wm: bool = True            # 작업 기억 칸(앞이마)
    brain2_sleep: bool = True         # 잠 스위치
    # 충동(설계 4.1): D = (Σ 무게 × 모자람^n)^(1/m)
    brain2_drive_n: float = 4.0
    brain2_drive_m: float = 3.0
    brain2_setpoint_energy: float = 1.0   # 에너지 설정점(번식 문턱의 몫). 다른 충동의 설정점은 0
    brain2_w_energy: float = 1.0          # 충동 무게 넷: 에너지 · 피로 · 체온 · 상처
    brain2_w_fatigue: float = 0.3
    brain2_w_temp: float = 0.3
    brain2_w_hurt: float = 0.5
    brain2_hurt_decay: float = 0.0    # 0 = 끔(옛: 독의 아픔 충동은 한 스텝만 선다). 0보다 크면 충동이 읽는 독 아픔이 스텝마다 이 몫씩 가라앉는다. 맞은 아픔은 안 섞인다. 통증과 같은 빠르기는 0.1(body_pain_decay) · 1은 옛과 같다
    # 타고난 보상(4.1)
    brain2_w_pain: float = 1.0
    brain2_w_tonic: float = 0.1
    brain2_w_like: float = 1.0
    brain2_w_nov: float = 0.0         # 낯섦 보상 r_n = 이 값 × 해마의 낯섦(유전자 처음 값). 0이면 없음(해마 스위치 brain2_hipp가 꺼져 있으면 낯섦도 0)
    # 잠(4.3): 압력 S의 쌓임·가라앉음 시간 상수, 잠드는 문턱과 깨는 문턱, 압력에 더하는 것들, 일주기·하위 주기
    brain2_sleep_tau_w: float = 200.0
    brain2_sleep_tau_s: float = 40.0
    brain2_sleep_on: float = 0.7
    brain2_sleep_off: float = 0.2
    brain2_sleep_a_c: float = 0.0     # 일주기 몫(이 단계에서는 안 씀)
    brain2_sleep_a_n: float = 0.5
    brain2_sleep_a_p: float = 1.0
    brain2_sleep_a_h: float = 0.5
    brain2_sleep_period: float = 400.0    # 일주기 T
    brain2_sleep_cycle: float = 10.0      # 잠 안의 하위 주기 T_u
    brain2_sleep_wake_pain: float = 0.5   # 이 통증 이상이면 잠든 개체가 바로 깨고 깬 개체는 잠들지 않는다(큰 자극 — 설계 4.3)
    brain2_sleep_bias: float = 0.3        # 겉질의 잠 출력(−1 ~ 1)이 졸림 Z에 더하는 기울임의 크기(뜻대로 눕기는 기울임일 뿐 — 설계 4.3)
    brain2_sleep_cortex: float = 0.0      # 수면 압력이 겉질 활동에 기대는 몫(0 = 늘 1배 · 1 = 설계 4.3의 0.5 + 0.5 × 활동). 기본은 조각 2의 꼴
    # 조절물질 핵(4.4): 터짐의 원천 · 사그라듦 · 깔린 수치. 유전자 기본값(효과의 세기 1 · 깔림의 치우침 0)은 아래 둘
    brain2_nm_gain: float = 1.0           # 조절물질마다 효과의 세기(유전자 처음 값). 터짐 · 뇌가 갖는 깔림(아세틸콜린 · 아편계)에 곱한다
    brain2_nm_bias: float = 0.0           # 깔린 수치의 치우침(유전자 처음 값)
    brain2_nm_na_pain: float = 2.0        # 통증 오름 → 노르아드레날린 터짐 = tanh(이 값 × 오름분)
    brain2_nm_opi_ate: float = 4.0        # 먹어 얻은 에너지(번식 문턱의 몫) → 아편계 터짐 = tanh(이 값 × ate + 아래 값 × 닿음)
    brain2_nm_opi_touch: float = 0.5
    brain2_nm_burst_decay: float = 0.4    # 터짐이 앞 스텝 값의 이 몫으로 가라앉는다(한두 스텝짜리 터짐)
    brain2_nm_opi_tau: float = 20.0       # 깔린 아편계가 터짐을 따라가는 시간 상수(스텝)
    brain2_nm_ach_awake: float = 0.6      # 깔린 아세틸콜린: 깸 · 느린파 잠 · REM(낯섦이 없는 이 단계의 바탕값 — 해마가 오면 깸에 낯섦을 더한다)
    brain2_nm_ach_sws: float = 0.1
    brain2_nm_ach_rem: float = 0.9
    brain2_nm_rbar_tau: float = 100.0     # 보상 빠르기 r̄의 시간 상수(깔린 도파민 · Niv 2007)
    brain2_nm_rbar_life: float = 2000.0   # r̄의 "제 평생 평균"의 시간 상수(ρ의 기준 — 바깥 상수를 건네지 않는다)
    brain2_nm_stress_tau: float = 200.0   # 통증 · 굶주림의 느린 스트레스 적분(코르티솔 기울임)의 시간 상수
    brain2_nm_drive_gain: float = 0.5     # 몸의 분비샘에 더할 기울임(뇌 안 신호 → 분비)의 세기
    # 지속 상태(4.5): 공격 각성 A의 샘 시간 상수 · 오름 세기 · 기준
    brain2_persist_tau: float = 50.0
    brain2_persist_gain: float = 0.5
    brain2_persist_base: float = 0.0
    # 시상(5.1): 묶음마다 적응 ρ · 길든 몫 κ · 정규화 섞는 몫 · 문 편향 · 바닥. 새 개체와 넘어온 개체(옛 세계의 뇌)의 처음 값이 다르다
    brain2_thal_rho: float = 0.1
    brain2_thal_kappa: float = 0.7
    brain2_thal_kappa_mig: float = 0.0
    brain2_thal_norm: float = 1.0
    brain2_thal_norm_mig: float = 0.0
    brain2_thal_sigma: float = 0.5        # 나눗셈 정규화의 σ_m
    brain2_thal_bias: float = 2.2
    brain2_thal_bias_mig: float = 6.0     # 문이 거의 늘 열려 옛 뇌의 입력이 그대로 지난다(σ(6) ≈ 0.9975)
    brain2_thal_floor: float = 0.2        # 잠들었을 때 문의 바닥 몫
    brain2_thal_na_dishab: float = 1.0    # 노르아드레날린 터짐이 κ를 낮추는 세기
    brain2_thal_gain_taste: float = 0.5   # 이득 행렬 가운데 0이 아닌 것: 허기 × 맛 · 냄새 묶음
    brain2_thal_ach: float = 2.0          # 아세틸콜린이 문을 여는 세기 c(깬 값 0.6 → 편향에 +1.2). 넘어온 개체(편향 6)가 한 칸도 안 달라지게 1e-3 안으로 여는 값
    brain2_thal_pain_close: float = 2.0   # 아편계 · 노르아드레날린 터짐이 통증 문을 닫는 세기(통증 문은 주의가 아니라 이 둘이 닫는다 — 설계 5.1)
    # 입력(6.0): 기저핵 입력 x̂의 잡음 · 사건 시계(가우스 바탕 수·폭·빠르기·잡음)와 작업 기억 칸의 빠르기
    brain2_x_sigma: float = 0.5
    brain2_clk_bases: int = 6
    brain2_clk_width: float = 0.12
    brain2_clk_noise: float = 0.05
    brain2_wm_rate0: float = 0.7          # 작업 기억 칸 넷의 시계 빠르기
    brain2_wm_rate1: float = 0.8
    brain2_wm_rate2: float = 0.9
    brain2_wm_rate3: float = 0.95
    brain2_clk_rate_rew: float = 0.8      # 보상 통로 넷의 시계 빠르기
    # 비평가(6.1)
    brain2_critic_alpha: float = 0.1
    brain2_critic_gamma: float = 0.9
    brain2_critic_gamma_max: float = 0.98     # 세로토닌이 올려도 γ는 이 값을 넘지 않는다
    brain2_critic_lambda: float = 0.5
    brain2_critic_kappa_neg: float = 0.5      # 음수 δ의 폭
    brain2_critic_scale_tau: float = 2000.0   # 보상 눈금의 시간 상수(스텝)
    brain2_critic_scale_floor: float = 0.05
    # 도파민 기준선(깔린 발화): 문의 배움과 터짐이 읽는 δ̃ = δ ÷ 눈금 − 기준선. 기준선은 δ ÷ 눈금을 tau 스텝으로 따라가되 한 스텝의 차를 ±clip으로 자른다
    # (보상 없는 스텝마다 서는 잔 음수 −(1 − γ)V는 기준선이 삼키고, 짧고 큰 터짐 · 빠짐만 남는다). tau 0 = 기준선 없음. 임시 결정
    brain2_da_base_tau: float = 200.0
    brain2_da_base_clip: float = 1.0
    # 문(6.2)
    brain2_gate_g0: float = 1.0           # Go · NoGo 가중치의 처음 값
    brain2_gate_n0: float = 1.0
    brain2_gate_alpha_g: float = 0.1
    brain2_gate_alpha_n: float = 0.1
    brain2_gate_slope: float = 4.0
    brain2_gate_tau_ch: float = 2.0
    brain2_gate_kappa: float = 0.5
    brain2_gate_k_rho: float = 2.0
    brain2_gate_k_stn: float = 0.5
    brain2_gate_tau_stn: float = 1.5
    brain2_gate_width: float = 0.5        # 시상밑핵 갈등의 폭
    brain2_gate_k_w: float = 1.0          # 버팀(세로토닌 × 기대 값)의 세기
    brain2_k_h: float = 0.4               # 제 문 되먹임(활성에 더함: A_c += k_h × (2 × 앞 스텝의 문 − 1)). 시제품: 같은 값의 두 선택이 평균 6스텝에 갈림(설계 6.2)
    brain2_gate_theta: float = -0.55      # 타고난 문턱: 새 개체도 거의 열린 채(g ≈ 0.9 — 포화가 아닌 자리) 태어난다. 조금 닫힌 채(0.21 · g ≈ 0.3) 태어나 "배워서 여는" 꼴은
                                          # 세계에서 굶는다(턱 · 다리 출력이 0.3배라 못 먹고, 못 먹으니 문을 열 보상이 없다 — 작은 세계 5,000스텝 20 ~ 42 대 body 267). 임시 결정
    brain2_gate_theta_mig: float = -0.55  # 넘어온 개체(g ≈ 0.9)
    brain2_gate_theta_pfc: float = 0.74   # 앞이마 통로의 문턱(g ≈ 0.05)
    brain2_gate_pfc_burst: float = 1.5    # 터짐이 앞이마 문턱을 내리는 세기
    brain2_gate_explore: float = 0.03     # 탐색 잡음 = 이 값 + 아래 값 × 깔린 노르아드레날린
    brain2_gate_explore_na: float = 0.3
    brain2_gate_fear: float = 1.0         # 두려움이 앞뒤 · 돌기 통로의 문턱을 올리는 세기(굳기 — 이 단계의 두려움은 0이라 뜻이 없다)
    brain2_gate_attack: float = 1.0       # 공격 각성 A가 치기 통로의 문턱을 내리는 세기
    brain2_gate_da_clip: float = 20.0     # 문의 배움이 읽는 도파민 신호 = clip(δ̃, ±이 값) — 거의 선형. 작게 자르면(3 · tanh) 드문 보상이 눌려 먹이를 부르는 문이 닫히는 쪽으로 샌다(조각 6 실측)
    brain2_gate_elig_floor: float = 0.1   # 배움의 적격 흔적 e = max(문, 이 값) × x̂ ÷ ‖x̂‖². 0이면 닫힌 문은 아무것도 못 배워 영영 닫힌 채 굳는다(설계 시험 · 조각 6 실측)
    brain2_gate_elig_act: float = 0.0     # 적격 흔적에 "그 통로로 실제 한 일"을 곱하는 몫 k: e_c × [(1 − k) + k × min(앞 스텝의 제안 크기 u_c, 1)]. 0 = 옛 꼴(문 값만 — 열린 통로가 모두 같은 공 · 벌을 받는다 · 차례 21 실측:
                                          # 세계에서 운동 통로 열둘의 문이 0.965 ~ 0.975로 한 덩어리). 1 = 한 통로만 배운다(겉질 → 선조체의 "한 일" 사본 — 3인자 규칙의 뒤 항). 임시 결정
    brain2_gate_req: float = 0.0          # 기저핵 겨루기를 "겉질이 청한 통로끼리만": 딴 통로의 활성 A'에 그 통로의 앞 스텝 제안 크기 u(0 ~ 1)를 곱한 평균을 이 몫만큼 섞는다. 0 = 옛 꼴(청하지 않은 통로의 활성도 딴 통로를 누른다 —
                                          # 12/04 실측: 뒤 통로(제안 0.03)의 활성이 배고픈 맥락에서 2.0으로 올라 앞 통로의 문을 0.67 → 0.30으로 닫는다). 1 = 청한 통로끼리만(Gurney · Prescott · Redgrave 2001: 통로의 현저성은 겉질 입력에서 온다). 임시 결정
    brain2_gate_pfc_learn: bool = False   # 앞이마 통로(작업 기억 칸 넷)의 문도 Go/NoGo · 깔린 도파민 · 되먹임으로 셈하는가. 꺼짐 = 조각 5의 타고난 꼴(터짐이 문턱을 내려 연다) 그대로. 켠 판은 "다" 단계에서 본다
    # 작업 기억(7.3): 읽기 가중치의 개체별 표준편차 · 잊힘 d₀ · 도파민 벗어남의 세기 · 도파민 최적
    brain2_wm_sigma: float = 0.5
    brain2_wm_d0: float = 0.02
    brain2_wm_k: float = 1.0
    brain2_wm_da_opt: float = 0.5
    brain2_wm_closed: float = 0.2         # 앞이마 문 값이 이 아래면 새 값이 안 들어온다(닫힌 문 g ≈ 0.05가 스텝마다 5%씩 새면 10스텝 뒤 절반만 남는다)
    brain2_wm_da_weight: float = 0.2      # 도파민 터짐(|δ|)이 앞이마 문을 여는 세기: NA 터짐 1당 이만큼. 0.5부터는 다 배운 뒤의 잔 오차(±0.04)가 칸을 덮어써 시계가 흔들리고 틈 4를 못 잇는다(조각 5 실측)
    brain2_clk_open: float = 0.3          # 칸 쓰기 몫이 이 위면 "칸이 새로 쓰였다" — 그 칸의 사건 시계가 다시 선다
    brain2_clk_event: float = 0.05        # 보상 통로(먹이 · 아픔 · 뺏김 · 닿음) 값의 오름분이 이 위인 스텝이 사건(설계 6.0)
    # 값(10절): 모두 에너지 장부의 뇌 칸에 적는다. 0이면 뇌 2.0의 값은 없다(넘어오는 순간 값이 같게)
    brain2_cost_rest: float = 0.0
    brain2_cost_act: float = 0.0
    brain2_cost_plast: float = 0.0
    # 펼침 층(서명 구역) + 편도체(설계 8.0 · 8.1 — "나" 단계 조각 8). 켜려면 body_sig · body_dir · body_face · body_amount가 필요하다. 숫자는 모두 임시 결정이다
    brain2_amyg: bool = False             # 펼침 층 + 편도체 스위치(기본 꺼짐 — 꺼지면 두려움은 늘 0이고 뇌는 조각 7 그대로)
    brain2_amyg_near: float = 0.1         # 방위 칸의 가까움이 이 이하면 그 칸의 개체는 단서가 아니다(볼 대상이 없으면 아무 칸도 안 켠다)
    brain2_amyg_frac: float = 0.05        # 서명 구역(160칸)에서 개체 하나가 켜는 몫(5% = 8칸)
    brain2_amyg_fan: int = 6              # 서명 구역 칸마다 받는 입력 수(서명 8차원 가운데 · 부호 섞임)
    brain2_amyg_neigh: float = 0.5        # 주목 칸의 양옆 방위 칸의 개체가 단서에 드는 세기(주목 대상은 1)
    brain2_amyg_ctx_frac: float = 0.10    # 맥락 층(64칸)이 켜는 몫
    brain2_amyg_ctx_fan: int = 5          # 맥락 층 칸마다 받는 입력 수
    brain2_amyg_ctx_tau: float = 50.0     # 맥락 입력의 느린 평균 시간 상수(스텝)
    brain2_amyg_ctx_life_tau: float = 2000.0   # 맥락 입력의 "제 평생 평균"(처음엔 지금까지의 평균 — 설계 16절 끝: 맥락 부호의 겹침을 줄인다)
    brain2_amyg_ctx_gain: float = 4.0     # 맥락 입력(느린 평균 − 평생 평균)의 이득. 맥락 부호는 이 입력 + 칸마다 고정된 치우침으로 고른다
    brain2_amyg_ctx_bias: float = 0.3     # 맥락 칸마다 고정된 치우침의 크기(입력이 거의 0일 때 맥락 부호가 흔들리지 않게 한다)
    brain2_amyg_trace: float = 0.5        # 단서 흔적: z̄ ← max(z, 이 값 × z̄)(갈아 끼우는 꼴 — 더해 쌓으면 이어지는 단서가 2배까지 자란다)
    brain2_amyg_trace_min: float = 0.1    # 흔적이 이 아래면 0(1 ~ 3스텝)
    brain2_amyg_wmax: float = 0.25        # 연합 가중치 w의 칸마다 위 끝(켜진 칸 8개면 w · z ≤ 2)
    brain2_amyg_w_leak: float = 1e-5      # w가 스텝마다 새는 몫(평생에 걸쳐 아주 느리게)
    brain2_amyg_e_leak: float = 0.002     # 소거의 억제 가중치가 스텝마다 새는 몫(쉬면 저절로 되살아난다)
    brain2_amyg_refr: int = 2             # US가 온 뒤 이 스텝 동안은 "안 왔다"를 세지 않는다(통로마다 따로 — 흔적 길이)
    brain2_amyg_face_on: float = 0.1      # 보이는 표정의 통증 색이 이 이상이면 그 개체는 "남의 아픔"의 US를 실은 개체다(그 통로의 단서에서 뺀다)
    brain2_amyg_na: float = 2.0           # 두려움의 오름분 → 노르아드레날린 터짐 = tanh(이 값 × 오름분). 0이면 안 잇는다
    brain2_amyg_us_w: float = 1.0         # US 통로 무게(유전자 처음 값): 아픔 · 먹이 · 뺏김 · 닿음
    brain2_amyg_us_w_other: float = 1.0   # "남의 아픔" 통로 무게(유전자 처음 값 — 0이면 남의 일에 무관심)
    brain2_amyg_scale_pain: float = 1.0   # US 눈금(유전자 처음 값): 몸이 겪은 양 ÷ 눈금을 [0, 1]로 묶는다. 아픔 = 맞은 몫(pain_new[0])
    brain2_amyg_scale_food: float = 0.2   # 먹이 = 지난 스텝에 먹어 얻은 에너지 ÷ 번식 문턱
    brain2_amyg_scale_lost: float = 1.0   # 뺏김(소뇌 조각에서 쓴다 — 지금은 원천이 0)
    brain2_amyg_scale_touch: float = 1.0  # 다정한 닿음 = 맞지 않은 닿음
    brain2_amyg_scale_other: float = 1.0  # 남의 아픔 = 보이는 표정의 통증 색이 켜진 몫
    brain2_amyg_alpha: float = 0.6        # 배움 빠르기(유전자 처음 값): 아픔 · 뺏김 · 남의 아픔 통로 — 한 번에 0.60 · 세 번에 0.92
    brain2_amyg_alpha_soft: float = 0.3   # 먹이 · 닿음 통로
    brain2_amyg_alpha_e: float = 0.15     # 소거 빠르기 α_e(유전자 처음 값 — 배우기는 한두 번, 소거는 수십 번)
    brain2_amyg_alpha_r: float = 0.5      # US가 다시 오면 억제를 푸는 빠르기 α_r
    brain2_amyg_eta: float = 0.3          # 연합 가능성이 놀람 |ε|를 따라가는 몫 η
    brain2_amyg_floor: float = 0.2        # 연합 가능성의 바닥(늘 보던 이웃이 처음 쳤을 때 영영 못 배우지 않게)
    brain2_amyg_out_attract: float = 0.0  # 끌림이 통로 문턱을 올리는 세기(유전자 처음 값 — 두려움 쪽은 brain2_gate_fear를 앞뒤 · 돌기 통로에 쓴다)
    brain2_amyg_out_strike: float = 0.0   # 두려움이 치기 통로의 문턱을 올리는 세기(유전자 처음 값 — 0이면 "치기를 삼가라"는 식이 없다 · 양수면 두려운 상대 곁에서 삼가는 꼴로 태어난다 · 음수면 먼저 친다). 실험용 · 임시 결정
    # 해마(설계 8.2 — "나" 단계 조각 10): 개체 칸(CA2) · 사건 칸 · 낯섦 → 아세틸콜린. 켜려면 brain2_amyg가 필요하다. 숫자는 모두 임시 결정이다
    brain2_hipp: bool = False             # 해마 스위치(기본 꺼짐 — 꺼지면 뇌는 조각 8 그대로, 비트까지 같다)
    brain2_hipp_theta: float = 0.5        # 사건 칸 쓰기 문턱(유전자 처음 값): 노르아드레날린 터짐 + 낯섦 × gate_nov + 편도체 놀람 > 이 값
    brain2_hipp_gate_nov: float = 0.6     # 쓰기 문에서 낯섦(0 ~ 1)의 몫(낯섦만으로 열리려면 theta ÷ 이 값 이상 낯설어야 한다)
    brain2_hipp_s_nov: float = 0.3        # 사건 칸 처음 세기 = min(1, 이 값 × 낯섦 + 노르아드레날린 터짐 + 놀람) — 감정이 실린 기억이 오래 가고 낯섦뿐인 기억은 먼저 덮인다
    brain2_hipp_refr: int = 4             # 노르아드레날린 터짐 · 놀람이 약한(합 0.3 미만) 쓰기는 앞 쓰기에서 이 스텝 이상 지나야 한다(낯설어서 스텝마다 쓰이지 않게)
    brain2_hipp_oxt_floor: float = 0.0    # 개체 칸 쓰기 곱 = 이 값 + (1 − 이 값) × 옥시토신(유전자 처음 값 · 0이면 옥시토신 0에서 아무것도 안 쌓인다 — 설계 그대로). 세계에서 닿음 반사만으론 옥시토신이 낮아 쓰는 판은 0.3쯤을 줄 것
    brain2_hipp_ca_gain: float = 0.5      # 개체 칸 값의 한 번 쓰기 크기: 값 += 이 값 × 옥시토신 곱 × Σ(US 부호 × US 크기 × 몫) — [−1, 1]로 묶음(유전자 처음 값)
    brain2_hipp_fam_gain: float = 0.1     # 낯익음 += 이 값 × 옥시토신 곱 × 몫 × (1 − 낯익음)(스텝마다 · 유전자 처음 값)
    brain2_hipp_ca2_match: float = 0.5    # 같은 개체로 치는 선: 개체 서명 부호(켜진 8칸)의 겹침이 이 이상
    brain2_hipp_ca2_near: float = 0.3     # 가까움이 이 이상인 개체만 개체 칸에 새로 쓴다(맞은 방위 · 닿은 방위의 개체는 늘 쓴다 — 멀리 흐리게 보이는 개체로 칸이 안 돌게)
    brain2_hipp_ca2_tau: float = 4000.0   # 개체 칸 세기의 샘 시간 상수(스텝) — 읽는 값 = 값 × 세기
    brain2_hipp_ev_tau: float = 5000.0    # 사건 칸 세기의 샘 시간 상수(스텝)
    brain2_hipp_ev_full: float = 0.8      # 사건 칸 닮음이 이 이상이면 낯설지 않다(낯섦 = 1 − min(1, 닮음 최댓값 ÷ 이 값))
    brain2_hipp_ev_sharp: float = 8.0     # 떠올리기 겨루기의 날카로움: 가중 = exp(이 값 × (닮음 − 닮음 최댓값))
    brain2_hipp_ev_min: float = 0.3       # 닮음 최댓값이 이 아래면 아무것도 안 떠오른다(떠올린 값 0)
    brain2_hipp_ev_merge: float = 0.8     # 쓸 때 닮음 최댓값이 이 이상이면 가장 약한 칸이 아니라 그 칸을 덮는다(같은 일이 칸을 다 채우지 않게)
    brain2_hipp_w_cortex: float = 0.5     # 사건 칸 열쇠 셋(서명 · 맥락 · 겉질) 가운데 겉질 8칸 닮음의 무게(맥락은 1)
    brain2_hipp_w_sig: float = 3.0        # 서명 부호(보이는 개체)의 무게 — 같은 곳에서 처음 보는 개체도 낯선 일이어야 한다(맥락이 같다고 닮은 일이 되지 않게)
    brain2_hipp_xbar_tau: float = 200.0   # 기저핵 입력 x̂의 느린 평균 시간 상수(스텝) — 두드러진 12칸 = x̂ − 이 평균이 큰 칸
    brain2_hipp_nov_tau: float = 20.0     # 낯섦의 느린 평균 시간 상수(스텝) — 아세틸콜린 깔림이 읽는다
    brain2_hipp_ach_nov: float = 0.4      # 깬 동안 깔린 아세틸콜린에 더하는 몫 = 이 값 × 낯섦의 느린 평균(잠잘 때는 안 더함)
    brain2_hipp_fear_press: float = 0.5   # 옥시토신 × 낯익음이 두려움 F를 누르는 세기: F × (1 − 이 값 × 옥시토신 × 주목 개체의 낯익음)
    brain2_hipp_us_pain: float = -1.0     # 개체 칸 값에 US가 싣는 부호(유전자 처음 값): 아픔은 −(쳤다)
    brain2_hipp_us_food: float = 1.0      # 먹이는 +(곁에서 먹었다 · 줬다)
    brain2_hipp_us_lost: float = -1.0     # 뺏김은 −(소뇌 조각에서 원천이 생긴다 — 지금은 US가 0)
    brain2_hipp_us_touch: float = 1.0     # 다정한 닿음은 +
    brain2_hipp_us_other: float = -0.5    # 남의 아픔: 표정에 통증 색이 없는 곁 개체에게 −
    brain2_hipp_out_strike: float = 0.0   # 개체 칸의 꺼림(= −값, 0 ~ 1) → 치기 통로 문턱(유전자 처음 값 · 양수면 값이 −인 개체 앞에서 치기를 삼감 · 음수면 더 침 — 실험 팔용)
    brain2_hipp_out_fwd: float = 0.0      # 꺼림 → 앞 통로 문턱(양수면 값이 −인 개체에게 다가가기를 삼감)
    brain2_hipp_out_like_fwd: float = 0.0   # 호감(= +값) → 앞 통로 문턱(음수면 값이 +인 개체에게 다가감)
    brain2_hipp_out_fam_strike: float = 0.0   # 낯익음 → 치기 통로 문턱(양수면 낯익은 개체는 덜 침)
    brain2_hipp_aver_free: bool = False   # 꺼림 쪽 쓰기를 옥시토신 곱에서 뗀다(기본 꺼짐 = 옛과 비트까지 같다): 개체 칸 값의 −쪽 몫(맞음 · 남의 아픔)과 맞은 개체 칸의 세기를 곱 1로 쓴다. +쪽 몫과 낯익음은 그대로 옥시토신 곱. 근거: 나쁜 사회 기억을 쓰는 데 옥시토신이 꼭 있어야 한다는 자료가 없다(패배 기억 굳히기는 각성 · 편도체 길 — Gray 외 2015 · docs/research/raw/2026-12-04-negativity-weight.md 4절). 크기는 아픔 US가 이미 싣는다. 꺼져 있으면 옥시토신이 낮은 개체는 맞은 일도 그 곱만큼만 적는다(잰 값: 맞은 스텝의 쓰기 곱 가운데값 0.43)
    brain2_hipp_out_lock: bool = False    # 해마 출력 유전자(hp_out — 위 넷이 처음 값인 칸)의 변이를 묶는다(σ 0 — 처음 값 그대로 대물림). 기본 꺼짐(꺼지면 옛과 비트까지 같다). 뇌 회로 묶음을 끈 대조 팔에서 진화를 켠 채 이 출력이 0에서 떠돌지 않게 하려는 것
    # 상구(시개 — 설계 5.2 · "나" 단계 조각 9): 방위 칸마다 두드러짐 · 겨루기 + 되돌아오기 억제 · 향하기 반사. 켜려면 brain2_amyg가 필요하다. 숫자는 모두 임시 결정이다
    brain2_sc: bool = False               # 상구 스위치(기본 꺼짐 — 꺼지면 주목 칸은 조각 8의 임시 대역(가장 가까운 것 + 맞은 · 닿은 방위 +1) 그대로, 비트까지 같다)
    brain2_sc_w_near: float = 1.0         # 두드러짐의 타고난 무게(유전자 처음 값): 가까움(가까움이 brain2_amyg_near 위인 칸만)
    brain2_sc_w_move: float = 1.0         # 움직임 = 앞 스텝과 그 방위 칸 가까움의 바뀜 |Δ가까움|(새로 나타난 것도 바뀜이다)
    brain2_sc_w_hurt: float = 1.5         # 맞은 방위(아픔이 들어온 방위)
    brain2_sc_w_touch: float = 1.0        # 닿은 방위
    brain2_sc_w_face: float = 0.8         # 남의 표정의 통증 색(보이는 개체가 아파 보임)
    brain2_sc_w_amyg: float = 1.0         # 편도체 값: 그 칸 개체의 서명에 선 두려움 · 끌림의 크기(min(1, 두려움 + 끌림))
    brain2_sc_w_hipp: float = 0.5         # 해마 개체 칸의 |값| × 세기(꺼림 · 호감 어느 쪽이든 크면 눈에 띈다). 해마가 꺼져 있으면 0
    brain2_sc_w_nov: float = 0.2          # 해마의 낯섦: 개체 칸에 없는(또는 낯익지 않은) 개체일수록 눈에 띈다(1 − 낯익음 × 세기)
    brain2_sc_w_cortex: float = 0.0       # 겉질 → 상구(sc_top): 작업 기억이 바꾸는 몫(G_COMBO의 CG_M × 작업 기억, 두 동작 평균) × (유전자 + 이 값)을 방위 칸 두드러짐에 더한다. 다음 스텝의 상구가 읽는다. 0 = 끔(옛과 같다). aim_combo 필요. 임시 결정
    brain2_sc_gaze: float = 0.0           # 시선 출력(BOUT_GAZE · 날값 −1 오른 ~ +1 왼)이 가리키는 방위 칸 두드러짐에 이 크기까지 더한다. 0 = 끔. brain2_sc 필요. 임시 결정
    brain2_sc_inh_pen: float = 0.3        # 되돌아오기 억제의 감점 크기(유전자 처음 값): 방금 본 칸은 이만큼 깎인다. 0이면 한 칸에 머문다 · 아픔 · 닿음이 들어온 방위는 감점을 뚫는다
    brain2_sc_inh_tau: float = 8.0        # 감점이 가라앉는 시간 상수(스텝 · 유전자 처음 값): 매 스텝 감점 × exp(−1 ÷ 이 값)
    brain2_sc_orient: float = 0.2         # 향하기 반사의 세기(유전자 처음 값): 돌기 명령에 더하는 기울임 = 이 값 × sin(이긴 칸의 방위) × min(1, 이긴 칸의 두드러짐). 0이면 반사 없음
    brain2_sc_food: bool = False          # 상구가 먹이도 본다: 켜면 먹이가 그 방위에서 가장 가까운 것인 칸(가까움이 brain2_amyg_near 위)도 후보가 되고 두드러짐 = brain2_sc_w_near × 가까움 × (1 + brain2_sc_hunger_gain × 허기). 이긴 칸이 먹이 칸이어도 향하기 반사(brain2_sc_orient)가 그 방위로 돌린다 — 도는 것만이고 추력은 안 건드린다. 위둔덕이 시야의 두드러진 것으로 시선 · 몸을 돌리는 반사. 끄면 옛과 비트까지 같다. brain2_sc가 켜져 있어야 닿는다
    brain2_sc_food_edible: bool = False   # 상구의 먹이 후보에서 돌 · 막대 · 빈 덤불(든 양 0)을 뺀다(기본 끔 = 옛과 같다 — 옛 꼴은 먹이 시야 칸의 |값|을 그대로 읽어
                                          # 돌(0.5 × 가까움) · 막대 · 빈 덤불도 먹이로 쳤다). 겉질이 보는 시야 값은 안 바뀐다. brain2_sc_food가 켜져 있을 때만 뜻이 있다
    brain2_sc_food_value: bool = False    # 먹이 칸에도 "값" 항을 준다: 두드러짐 += brain2_sc_w_amyg(유전자) × min(1, 허기). 개체 칸은 편도체의 두려움 · 끌림(0 ~ 1)이 같은 무게로 더해지는데 먹이 칸에는 가까움 한 항뿐이라 배고파도 못 이겼다. 배부르면 0이다(허기가 먹이의 끌림을 키우는 시상하부 → 편도체 · 위둔덕의 길). 도는 것만이고 추력은 안 건드린다. brain2_sc_food가 켜져 있어야 닿는다 · 끄면 옛과 같다
    brain2_sc_hunger_gain: float = 0.0    # 먹이 칸 두드러짐에 곱하는 (1 + 이 값 × 허기) — 허기 = max(에너지 설정점 − 에너지 ÷ 번식 문턱, 0)(stem_step의 굶주림과 같은 식). 배고픈 동물의 먹이 쪽 시선이 더 센 감각 이득(허기가 냄새 · 맛을 키우는 시상 이득과 같은 결). 0 = 곱 1 · brain2_sc_food가 꺼져 있으면 아무 일도 없다. 켬 값은 임시 결정
    brain2_sc_orient_mix: bool = False    # 향하기 반사를 돌기 명령에 더하지 않고 섞는다: 돌기 = (1 − w) × 문을 지난 명령 + w × sin(이긴 칸의 방위), w = min(1, brain2_sc_orient 유전자 × min(1, 이긴 칸의 두드러짐)). 근거: 상구는 향하기의 마지막 공통 길이고 겉질은 그 위에서 겨룬다. 더하는 꼴에서는 겉질 제안이 ±1로 꽉 차 있어(잰 값: 깬 개체의 90% 이상 |제안| ≥ 0.999) 반사가 방향을 바꾼 몫이 1.3%였다. 꺼짐 = 옛과 같다(더하기). 추력엔 안 닿는다
    brain2_sc_sound: bool = False         # 소리의 방위가 상구에 닿는다: 새로 커진 소리(신호 · 낱말)와 아픔 소리의 방위가 두드러짐 + w_move × 크기 × (1 − 거리 ÷ 반경). 시야 밖에서 이기면 그쪽 가장자리 칸으로 향한다. 켜면 body_orient_cry의 곧바로 돌리기는 꺼진다(돌지는 운동 길이 정한다). brain2_sc_orient_mix와 같이 켜야 뜻이 있다(더하는 꼴은 효과 1.3%). 갑작스런 소리 쪽 정향은 위둔덕의 타고난 길. 끄면 옛과 같다
    brain2_sc_hit_out: bool = False       # 시야 밖(옆 · 뒤)에서 맞은 쪽이 상구의 후보가 된다(w_hurt · 감점 없음). 켜면 body_orient_hit의 곧바로 돌리기는 꺼진다. body_dir가 필요하다. brain2_sc_orient_mix와 같이 켜야 뜻이 있다. 끄면 옛과 같다
    brain2_hit_hold: int = 0              # 0 = 끔. 시야 밖에서 맞은 아픔이 이 스텝 수까지 남는다: 그 안에 맞은 쪽이 시야에 들어오고 누가 보이면 그 개체 하나에만 아픔을 한 번 더 묶는다(편도체). 사람 가벼운 타박 통증 5~7일 ≈ 2스텝(임시 결정). brain2_sc_hit_out이 필요하다
    # 되돌려 틀기(잠 — 설계 9 · "나" 단계 조각 11): 느린파 잠마다 해마 사건 칸 하나를 비평가 · Go/NoGo 문에 다시 틀어 준다. 켜려면 해마 brain2_hipp와 잠 brain2_sleep이 필요하다. 숫자는 모두 임시 결정이다
    brain2_replay: bool = False           # 되돌려 틀기 스위치(기본 꺼짐 — 꺼지면 앞 조각(상구) 코드와 비트까지 같다). 켜면 자는 동안 운동 통로의 명령도 0으로 둔다
    brain2_replay_rem: bool = False       # REM의 소거 쪽 배움 스위치(기본 꺼짐 · 켜려면 brain2_replay): 아팠던 사건의 맥락에서 편도체의 아픔 억제만 키운다(세기 brain2_replay_rem_alpha · 읽는 자리 RPO_REM = REM 스텝 수)
    brain2_replay_n: int = 1              # 느린파 잠 한 스텝에 되돌려 트는 사건 칸 수(1 = 옛 꼴 · 최대 8 = 사건 칸 수). 해마 잔물결(sharp-wave ripple)의 재생은 겪은 때보다 약 10 ~ 20배 압축된다(Nádasdy 1999 · Lee & Wilson 2002 · Davidson 2009) — 이 세계 한 스텝 안의 횟수로 옮긴 값은 임시 결정(제안 8)
    brain2_replay_pe: float = 0.0         # 칸 고르기 가중 = 세기 × (|값| + 이 값 × |값 − 비평가의 예측|): 놀람(예측 오차)이 큰 사건을 더 자주 튼다(0 = 옛 꼴 — 세기 × |값|만). 보상 · 새로움 뒤 재생이 는다(Singer & Frank 2009 · Ambrose 2016) · 얻을 것이 큰 사건이 먼저(Mattar & Daw 2018). 몫 1.0은 임시 결정
    brain2_place_val: float = 0.0         # 조건 장소 선호(해마 → 측좌핵 · VTA): 좋았던 곳(위치 어림의 pl_out)에 가까울수록 떠올린 값에 (이 값 × 그 사건의 보상 × exp(−거리 ÷ 폭))을 더한다 — 이어짐 지도의 값과 같은 길(유전자 sr_gain)로 비평가의 V에만 닿는다. 타고난 보상 r · 에너지 · 운동에는 안 닿는다(다가갈 때 δ > 0 · 가도 보상이 없으면 배우는 가중치가 지운다). 0 = 옛 꼴. brain2_place · brain2_sr이 켜져 있어야 닿는다. 켬 값 1.0은 임시 결정(해마 CA1 · 복측 해마 → 측좌핵이 장소 – 보상 기억을 싣는다: Trouche 2019 · LeGates 2018)
    brain2_place_val_sigma: float = 27.0  # 가까움의 폭(뇌 단위) — 임시 결정: 팔 설정의 장소 장 폭(brain2_place_ctx_sigma = 27)과 같게
    brain2_replay_alpha_c: float = 0.05   # 비평가의 되돌려 틀기 빠르기(유전자 처음 값 · 깬 때 brain2_critic_alpha 0.1보다 작게): v += 이 값 × δ × 조각 ÷ (1e-3 + ‖조각‖²)
    brain2_replay_alpha_g: float = 0.3    # 문(Go/NoGo)의 되돌려 틀기 빠르기(유전자 처음 값): 깬 때의 α_G · α_N에 곱하는 몫
    brain2_replay_drain: float = 0.03     # 튼 칸의 세기가 한 번에 주는 몫(해마 → 겉질로 옮겨 감)
    brain2_replay_min: float = 0.02       # 가중(세기 × |값|)이 이 아래인 칸은 안 튼다
    brain2_replay_pain: float = 1.0       # 칸의 값 = min(보상, −이 값 × 아픔)(아픔이 있는 칸만) — 가중과 목표 보상이 읽는다
    # 소뇌(설계 8.3 — "나" 단계 조각 12가): 내 움직임의 결과(평형 · 닿음 · 아픔 · 고유감각 · 시야의 흐름 · 에너지 변화)를 예측하고, 빗나간 만큼을 "남이 만든 감각"으로 가른다. 켜려면 brain2_amyg가 필요하다. 숫자는 모두 임시 결정이다
    brain2_cb: bool = False               # 소뇌 스위치(기본 꺼짐 — 꺼지면 앞 조각(되돌려 틀기) 코드와 비트까지 같다)
    brain2_cb_frac: float = 0.1           # 과립 칸(128) 가운데 켜지는 몫(가장 센 약 10%)
    brain2_cb_fan: int = 10               # 과립 칸 하나가 받는 입력 수(성긴 투사 · 1 ~ 16)
    brain2_cb_eta: float = 0.5            # 푸르키네 출력의 배움 빠르기 η: W += η · ε · z ÷ ‖z‖² (같은 부호가 되풀이되면 한 번에 오차의 η배만큼 맞춘다)
    brain2_cb_leak: float = 1e-4          # 배운 것이 스텝마다 새는 몫(수동 감쇠 — Raymond & Medina 2018)
    brain2_cb_rs_tau: float = 200.0       # 칸마다 |ε|의 "최근 크기"(놀람의 분모)를 따라가는 시간 상수(스텝)
    brain2_cb_floor: float = 0.05         # 놀람 = |ε| ÷ (최근 크기 + 이 값): 작은 오차가 몇 배로 커 보이지 않게 하는 바닥
    brain2_cb_surp_on: float = 1.5        # 놀람(제곱평균 제곱근)이 이 위인 만큼이 노르아드레날린 터짐을 일으킨다
    brain2_cb_na: float = 0.5             # 놀람의 문턱 위 몫 → 노르아드레날린 터짐 = tanh(이 값 × 몫). 0이면 안 잇는다
    brain2_cb_lost_gain: float = 20.0     # 에너지 변화(÷ 번식 문턱)에 곱해 "맞은 공격 한 번 ≈ 1"의 눈금으로 옮긴다(공격 한 번 ≈ 0.2 ÷ e_repro 4 = 0.05 → 1). 뺏김 US · 놀람이 이 눈금을 읽는다
    brain2_cb_lost_min: float = 0.1       # 예측 못 한 에너지 줄어듦이 이 아래면 뺏김이 아니다(잔물결 거름 · 눈금은 위와 같다)
    brain2_cb_lost_k: float = 2.0         # 뺏김의 문턱에 더하는 몫: 에너지 칸의 최근 |ε| 크기 × 이 값(에너지가 평소 예측 못 하게 흔들리는 만큼은 뺏김이 아니다)
    brain2_cb_lost_pain: float = 0.0      # 뺏김이 서려면 남이 만든 아픔(맞은 몫)도 이 값 이상이어야 한다. 0 = 닿음만(설계 글 그대로). 0.1쯤이면 서로 몸을 밀치는 닿음(맞은 아픔이 없다)이 뺏김으로 안 읽힌다
    brain2_cb_touch_on: float = 0.3       # 뺏김은 남이 만든 닿음(y − ŷ의 닿음)이 이 위인 스텝에서만 선다
    brain2_cb_use_pain: float = 1.0       # 유전자 처음 값: 편도체가 읽는 아픔에서 소뇌가 예측한 몫을 빼는 정도(0 = 안 뺌 · 1 = 남이 만든 몫만 읽는다)
    brain2_cb_use_touch: float = 1.0      # 유전자 처음 값: 닿음 US에 대해서도 같게
    # 사회 예측(설계 8.4 — "나" 단계 조각 13): 주목 대상의 다음 움직임 · 표정을 예측하고 빗나간 크기를 "기대 위반"으로 낸다. 켜려면 brain2_amyg가 필요하다(서명 부호 · 몸 쪽 감각). 숫자는 모두 임시 결정이다
    brain2_soc: bool = False              # 사회 예측 스위치(기본 꺼짐 — 꺼지면 앞 조각(소뇌) 코드와 비트까지 같다)
    brain2_soc_frac: float = 0.1          # 과립 칸(192) 가운데 켜지는 몫(가장 센 약 10%)
    brain2_soc_fan: int = 6               # 과립 칸 하나가 받는 움직임 · 표정 · 거리 쪽 입력 수(성긴 투사 · 1 ~ 13)
    brain2_soc_fan_sig: int = 12          # 과립 칸 하나가 받는 서명 부호(160칸 가운데 켜진 8칸) 쪽 입력 수(0 ~ 24 — 0이면 서명이 예측에 안 쓰인다)
    brain2_soc_sig_gain: float = 1.5      # 서명 부호 입력의 세기(0이면 서명을 예측에 안 쓰는 대조 팔 — 개체를 가리는 몫을 가른다)
    brain2_soc_eta: float = 0.5           # 푸르키네 출력의 배움 빠르기 η: W += η · ε · z ÷ ‖z‖² (소뇌와 같은 정규화 델타 규칙)
    brain2_soc_leak: float = 1e-4         # 배운 것이 스텝마다 새는 몫
    brain2_soc_rs_tau: float = 200.0      # 칸마다 |ε|의 "최근 크기"(기대 위반의 분모)를 따라가는 시간 상수(스텝 — 오차를 센 스텝만 센다)
    brain2_soc_floor: float = 0.05        # 기대 위반 = |ε| ÷ (최근 크기 + 이 값)
    brain2_soc_on: float = 1.5            # 기대 위반(제곱평균 제곱근)이 이 위인 만큼이 터짐 · 문턱 신호가 된다
    brain2_soc_na: float = 0.5            # 기대 위반의 문턱 위 몫 → 노르아드레날린 터짐 = tanh(이 값 × 몫). 0이면 안 잇는다
    brain2_soc_same: float = 0.5          # 앞 스텝 주목 대상의 서명 부호가 이 몫 이상 이번에도 켜져 있으면 "같은 개체"(멀리 보이면 서명에 잡음이 끼어 켜진 칸 몇 개가 바뀐다)
    brain2_soc_track: bool = True         # 대상의 위치를 "주목 칸 하나"가 아니라 그 개체가 걸친(서명 부호가 같은) 방위 칸 모두의 평균으로 잰다. 끄면 설계 글 그대로(주목 칸의 방위) — 시선이 같은 개체가 걸친 이웃 칸 사이를 오가면 개체가 안 움직였는데도 방위가 바뀐 "가짜 움직임"이 선다(작은 세계 실측)
    brain2_soc_trace: float = 0.5         # 행동에 잇는 기대 위반 신호가 스텝마다 가라앉는 몫(1이면 안 가라앉음 · 0이면 선 스텝에만). 시선이 한 칸에 오래 안 머물러 한 스텝짜리 신호는 문에 닿기 전에 끝나므로 짧게 이어 준다
    brain2_soc_out_strike: float = 0.0    # 기대 위반(0 ~ 1) → 치기 통로 문턱(유전자 처음 값 · 0이면 남이 평소와 달라도 무심 · 음수면 평소와 다른 개체를 더 침 · 양수면 덜 침 — 실험 팔용)
    brain2_soc_out_fwd: float = 0.0       # 기대 위반 → 앞 통로 문턱(양수면 평소와 다른 개체를 피함 · 음수면 다가감)
    brain2_soc_assoc: float = 0.0         # 유전자 처음 값: 기대 위반이 편도체의 연합 가능성(그 순간 켜진 단서의 주의)을 키우는 무게(0이면 안 잇는다)
    # 위치 어림 · 이어짐 지도(설계 8.2 해마의 나머지 — "나" 단계 조각 12나). 둘 다 해마 brain2_hipp가 있어야 쓴다. 숫자는 모두 임시 결정이다
    brain2_place: bool = False            # 위치 어림(경로 적분) 스위치(기본 꺼짐 — 꺼지면 앞 조각(사회 예측) 코드와 비트까지 같다)
    brain2_place_step: float = 1.0        # 뇌가 어림하는 "추력 1 한 스텝에 나아가는 거리"(뇌 단위 — 세계의 실제 거리를 뇌는 모른다. 타고난 어림)
    brain2_place_turn: float = 0.3        # 뇌가 어림하는 "돌기 1 한 스텝에 도는 각(rad)"(타고난 어림 — 세계의 max_turn과 같은 크기로 둔 임시 값)
    brain2_place_noise_dist: float = 0.05 # 거리 잡음의 크기: 나아간 거리 × (1 + 이 값 × 정규 난수)(잡음이 명령 크기에 비례 — 실제로 움직인 거리는 뇌가 모른다)
    brain2_place_noise_turn: float = 0.05 # 방향 잡음: 도는 각 += 이 값 × |돌기 명령| × 정규 난수 (rad)
    brain2_place_mark: float = 0.8        # 표지: 떠올린 사건 칸의 닮음 최댓값이 이 이상이면 위치 어림을 그 사건의 위치 쪽으로 당긴다
    brain2_place_pull: float = 0.3        # 표지를 본 스텝마다 위치 어림을 사건의 위치 쪽으로 당기는 몫(0 = 안 당김)
    brain2_place_sig_only: bool = True    # 표지는 서명 부호(보이는 개체)가 같이 닮을 때만 센다(끄면 맥락 · 겉질 열쇠만 닮아도 표지 — 개체가 안 보이는 때의 "아무 일 없음" 사건이 어디서나 닮아 위치 어림을 그 자리로 끌어당긴다)
    brain2_place_good_min: float = 0.05   # "좋았던 곳" = 사건 칸의 보상이 이 이상인 칸(그 가운데 세기 × 보상이 가장 큰 칸이 방향의 목표)
    brain2_place_ctx: float = 0.0         # 위치 어림이 맥락 층(편도체의 맥락 부호)에 더하는 세기(설계 8.1 "느린 감각(위치 어림 …)" — 0이면 안 이음. 맥락이 장소를 따라 바뀌어 소거가 장소마다 따로 선다)
    brain2_place_ctx_sigma: float = 4.0   # 맥락 칸마다 고정된 "선호하는 자리"(해시)의 장 폭(뇌 단위)
    brain2_place_ctx_range: float = 12.0  # 선호하는 자리가 흩어진 범위(± 뇌 단위)
    brain2_sr: bool = False               # 이어짐 지도(후속 표상) 스위치(기본 꺼짐 — 꺼지면 앞 조각 코드와 비트까지 같다)
    brain2_sr_alpha: float = 0.2          # 이어짐 지도의 배움 빠르기 α_M: M[앞] += α_M × (한 칸 표시 + γ_M × M[지금] − M[앞])
    brain2_sr_gamma: float = 0.9          # 이어짐 지도의 할인 γ_M
    brain2_sr_min: float = 0.6            # 가장 닮은 칸이 "지금 있는 일"로 치려면 닮음이 이 이상(해마의 떠올리기 선 brain2_hipp_ev_min보다 높다 — 약한 닮음이 거짓 이어짐을 만들지 않게)
    brain2_sr_hold: int = 8               # 알아보는 칸이 없는 스텝이 이 수 이하로 이어지면 앞 칸에서 이어진 것으로 본다(0 = 한 스텝만 놓쳐도 이어짐이 끊긴다)
    brain2_sr_gain: float = 0.0           # 유전자 처음 값: 이어짐 지도가 떠올린 값(Σ M × 칸의 보상)이 비평가의 V에 더해지는 무게(0이면 읽는 자리에만 — 비평가는 모른다)
    # 겉질 보강(설계 7절 — "다" 단계 조각 14): 세 겹 가중치 · 억제 풀 · 조절물질 이득 · 작업 기억 → 겉질 이득 · 가지치기. 스위치 다섯은 모두 기본 꺼짐이고,
    # 하나도 안 켜면 겉질은 옛 커널(stages.think_plastic)이 그대로 돌아 앞 조각 코드와 비트까지 같다. 하나라도 켜면 겉질 한 스텝을 brain2_ctx가 맡는다. 숫자는 모두 임시 결정이다
    brain2_ctx_w3: bool = False           # 세 겹 가중치(w = w_gen + w_fast + w_slow)와 그 배움 스위치. 켜는 순간 옛 평생 몫을 w_fast = alpha ⊙ Hin으로 옮긴다(넘어온 순간의 가중치가 같다)
    brain2_ctx_inh: bool = False          # 억제 풀(나눗셈 정규화) 스위치: h = f(a ÷ (1 + g_I × 평균|h(앞 스텝)|))
    brain2_ctx_nm: bool = False           # 조절물질 이득 스위치: 이득 × (1 + g_n × 노르아드레날린 터짐) · 감각 입력 항 × (1 + c_a · ACh) · 되먹임 항 × (1 − c_r · ACh)
    brain2_ctx_wmg: bool = False          # 작업 기억 → 겉질 뉴런의 이득 스위치: 이득ᵢ = 1 + Σⱼ Mᵢⱼ · mⱼ (M은 유전 · 개체마다 뽑는다)
    brain2_ctx_prune: bool = False        # 가지치기(발달) 스위치. 켜려면 brain2_ctx_w3과 시냅스 유지비(synapse_cost > 0)가 필요하다
    brain2_ctx_homeo: float = 0.0         # 항상성(시냅스 스케일링 — Turrigiano 2008: 뉴런은 드는 시냅스 전체를 같은 몫으로 줄여 제 활동을 움직이는 범위에 둔다). 은닉 뉴런으로 드는 타고난 가중치의 크기 ‖w_gen‖₂가 이 예산을 넘으면 활성 전 값 × (예산 ÷ 크기). 0 = 꺼짐(옛과 비트까지 같다). 겉질 보강 스위치(brain2_ctx_*)가 하나라도 켜져 있어야 돈다. 잰 값(12/06): ‖w_gen‖₂ 가운데 값 53 · 은닉 81%가 꽉 참. 예산 값은 임시 결정
    brain2_ctx_homeo_out: float = 0.0     # 같은 항상성을 운동 제안 층에: ‖Wout[o]‖₂가 이 예산을 넘으면 tanh 앞 값 × (예산 ÷ 크기). 0 = 꺼짐. 잰 값(12/06): 가운데 값 5.1 · 95% 21 · 깬 개체 90% 이상에서 돌기 제안이 ±1. 임시 결정
    brain2_ctx_mig: float = 0.0           # 넘어온 개체(옛 체크포인트 · 꺼진 세계에서 켠 개체)의 이득 유전자 · M · 가지치기 몫 = 새 개체 처음 값 × 이 몫. 0이면 옛 신경망과 같게 넘어온다(설계 10절) · 1이면 새 개체와 같게(분기 실험 팔용)
    brain2_ctx_g_inh: float = 1.0         # 유전자 처음 값(새 개체): 억제 풀의 세기 g_I(0이면 옛 신경망과 같다)
    brain2_ctx_g_na: float = 0.5          # 유전자 처음 값: 노르아드레날린 터짐이 겉질 이득을 올리는 세기 g_n
    brain2_ctx_ach_in: float = 0.3        # 유전자 처음 값: 아세틸콜린이 감각 입력 항을 키우는 세기 c_a
    brain2_ctx_ach_rec: float = 0.3       # 유전자 처음 값: 아세틸콜린이 되먹임 항을 줄이는 세기 c_r(항은 0 아래로 안 내려간다)
    brain2_ctx_wm_sigma: float = 0.3      # 새 개체의 작업 기억 → 이득 무게 M(은닉 × 칸 4)을 뽑는 폭 N(0, 이 값)
    brain2_ctx_gain_max: float = 3.0      # 작업 기억이 주는 뉴런별 이득 1 + Σ M · m의 위 끝(아래 끝은 0 — 이득은 음수가 안 된다)
    brain2_ctx_eta_hebb: float = 0.02     # 유전자 처음 값: 빠른 겹 헤브 − Oja 항의 걸음 = eta(개체의 학습률 유전자) × (1 − 피로) × 이 값 × 아세틸콜린 × 나이 문
    brain2_ctx_eta_da: float = 0.05       # 유전자 처음 값: 빠른 겹 도파민 항의 걸음 = eta × (1 − 피로) × 이 값 × 도파민 터짐 × 한 스텝 적격 흔적(앞 × 뒤 활동 흔적의 곱). 옛 평생 몫의 눈금(alpha_init 0.05)에 맞춘 값
    brain2_ctx_eta_floor: float = 0.0     # 세 겹 배움이 쓰는 학습률의 아래 끝: 걸음의 eta = max(개체의 학습률 유전자, 이 값). 0이면 유전자 그대로(학습률 유전자가 0으로 진화한 세계에서 세 겹을 켜 볼 때 준다 — 임시 결정)
    brain2_ctx_age_k: float = 2.0         # 유전자 처음 값: 나이 문 = 1 + 이 값 × exp(−나이 ÷ τ_c)(어릴 때 빨리 배우는 결정적 시기)
    brain2_ctx_age_tau: float = 300.0     # 유전자 처음 값: 나이 문의 시간 상수 τ_c(스텝)
    brain2_ctx_gate_min: float = 0.3      # 빠른 겹의 배움 문(아세틸콜린 × 나이 문 + |도파민 터짐|)이 이 아래인 스텝은 건너뛴다(그 동안의 샘은 다음 배움 스텝에 한꺼번에 건다)
    brain2_ctx_fast_tau: float = 300.0    # 빠른 겹이 새는 시간 상수(스텝 — "수백 스텝에 샘")
    brain2_ctx_fast_cap: float = 0.2      # |w_fast|의 위 끝 = 이 값 × (|w_gen| + brain2_ctx_cap_floor × 그 뉴런으로 드는 |w_gen|의 평균)
    brain2_ctx_slow_cap: float = 0.25     # |w_slow|의 위 끝 = 이 값 × (같은 눈금) — 굳은 겹이 타고난 가중치를 이 몫 넘게 못 바꾼다(번짐 막기 · 시험 18)
    brain2_ctx_cap_floor: float = 0.25    # 위 끝 눈금에 더하는 뉴런 평균의 몫(0이면 w_gen이 0인 시냅스는 평생 0 — 설계 글 그대로의 "그 시냅스의 |w_gen|")
    brain2_ctx_fast_budget: float = 0.05  # 뉴런 하나로 드는 Σ|w_fast|의 예산 = 이 값 × ‖그 뉴런의 w_gen‖₂ — 넘으면 그 뉴런의 빠른 겹을 한꺼번에 줄인다(시냅스 스케일링 · Turrigiano 2008). 시냅스마다의 위 끝만으로는 같은 쪽으로 쌓인 작은 변화의 합을 못 막는다(시험 18 실측)
    brain2_ctx_slow_budget: float = 0.03  # 뉴런 하나로 드는 Σ|w_slow|의 예산 = 이 값 × ‖w_gen‖₂
    brain2_ctx_tag: float = 3.0           # 꼬리표: |w_fast|가 "제 뉴런의 빠른 겹 예산 ÷ 그 뉴런으로 드는 시냅스 수"(고르게 나눈 몫)의 이 배를 넘은 시냅스만 잠에서 옮겨진다
    brain2_ctx_consolidate: float = 0.1   # 느린파 잠 한 스텝에 꼬리표 붙은 w_fast가 w_slow로 옮겨지는 몫 × (그날 터짐이 쌓인 몫 0 ~ 1)
    brain2_ctx_burst_ref: float = 100.0   # 깨어 있는 동안 쌓인 |도파민 터짐| + 노르아드레날린 터짐의 합이 이 값이면 옮기는 몫이 1(포획의 재료 — Frey & Morris 1997). 도파민 터짐은 보상 눈금의 하한 탓에 스텝마다 크게 서므로(먹이 방 실측: 깬 하루 240스텝에 합 200 넘음) 값이 크다
    brain2_ctx_burst_drain: float = 0.02  # 느린파 잠 한 스텝마다 쌓인 터짐(재료)이 닳는 몫
    brain2_ctx_slow_leak: float = 1e-4    # 굳은 겹이 느린파 잠 한 스텝마다 새는 몫("아주 느리게 샌다" — 깨어 있는 동안에는 w_slow를 한 칸도 안 만진다)
    brain2_ctx_sleep_forget: float = 0.02 # 느린파 잠 한 스텝마다 꼬리표 없는 w_fast가 지워지는 몫(시냅스 내림 — 약한 것은 지우고 센 것만 남긴다)
    brain2_ctx_prune_frac: float = 0.3    # 유전자 처음 값(새 개체): 어린 시기에 자르는 시냅스의 몫(0 ~ 0.9 · 넘어온 개체는 × brain2_ctx_mig)
    brain2_ctx_prune_end: float = 400.0   # 유전자 처음 값: 가지치기가 끝나는 나이(스텝) — 이 나이까지 brain2_ctx_prune_rounds번에 나눠 자른다
    # ---- 뇌 2.0 조각 15: 말 부위(낱말 표 lexicon.py · 설계 "말 부위" 절). 영어 낱말 24개를 뜻과 1:1로 짝지어 준다 — 쓰임은 뇌가 정한다. 숫자는 모두 임시 결정 ----
    brain2_lang: bool = False             # 말 부위 스위치(기본 꺼짐 — 꺼지면 앞 조각(겉질 보강) 코드와 비트까지 같다)
    lang_say_tie: float = 1.0             # 타고난 짝(말하는 쪽): z_k에 lang_say_tie × 유전 이득 × m_k가 든다. 0이면 이 짝만 끈다(대조 팔 — 겉질 가중치만으로 낱말을 고른다)
    lang_hear_tie: float = 1.0            # 타고난 짝(듣는 쪽): 떠올림의 세기에 곱한다. 0이면 이 짝만 끈다(대조 팔 — 낱말이 무엇인지는 뇌 입력으로 여전히 들어온다)
    lang_gate_thr: float = 0.1            # 문을 지난 목소리 명령(목소리 통로 1 — 입 고리에서 턱과 다툰다)의 |값|이 이 위일 때만 낱말을 낸다(갓 만든 작은 세계의 명령 크기는 중앙값 0.07 · 90% 0.16 — 0.1이면 개체-스텝의 약 1/3이 말한다)
    lang_z_min: float = 0.05              # 가장 큰 z가 이 아래면 문이 열려도 말이 없다(참인 낱말도 겉질의 밀기도 없을 때)
    lang_cost: float = 0.0005             # 말 한 번의 에너지 값(옛 신호 비용 signal_cost × |신호| 1과 같은 크기 — 장부의 같은 칸으로 나간다)
    lang_adapt: float = 1.0               # 낸 낱말의 적응이 오르는 크기: 타고난 짝의 몫 ÷ (1 + 적응)(0이면 같은 낱말만 되풀이할 수 있다)
    lang_adapt_decay: float = 0.7         # 적응이 스텝마다 남는 몫
    lang_evoke: float = 0.15              # 떠올림의 세기: 들은 낱말의 뜻 칸에 lang_hear_tie × 믿음 × 이 값을 얹는다(진짜 감각은 0 ~ 1 — 훨씬 작게)
    lang_push: float = 0.3                # no · yes가 운동 통로 문턱을 미는 크기(× 믿음 — 두려움이 앞뒤 통로를 닫는 세기 brain2_gate_fear 1.0보다 작게)
    lang_turn: float = 0.2                # come · away가 돌기 명령에 더하는 기울임 = 이 값 × 믿음 × sin(말한 쪽 방위)(상구의 향하기 반사 brain2_sc_orient와 같은 크기)
    lang_turn_food: float = 0.0           # 0 = 끔(옛 동작). 0보다 크면 food · bush를 들은 개체도 돌기 명령에 이 값 × 믿음 × sin(말한 쪽 방위)를 더한다(말한 쪽으로 — come과 같은 길). 임시 결정
    lang_da: float = 0.0                  # good · bad가 듣는 쪽 도파민 터짐에 더하는 크기(× 믿음). 기본 0 = 뇌 입력 칸에만 얹는다. 0보다 크면 말이 진짜 보상 · 벌 신호가 된다(실험 팔)
    lang_trust: float = 1.0               # 유전자 처음 값: 믿음(낱말마다 — 떠올림에 곱한다. 0으로 진화하면 그 낱말에 귀를 닫는다)
    lang_dir_gain: float = 0.0            # 유전자 처음 값: 말한 쪽 방향(cos · sin × 가까움)이 뇌 블록 입력 2칸에 실리는 이득
    lang_w_sigma: float = 0.2             # 말 부위 유전 가중치(겉질 → 낱말 · 낱말 → 뇌 입력)의 변이 폭 σ(변이 = σ × max(|값|, 0.1) × N(0, 1) — 0에서 한 세대에 0.02씩)
    lang_eta: float = 0.0                 # 평생 배움(3인자 꼴): 직전에 낸 낱말의 줄 W[k, ·] += 이 값 × 도파민 신호 × 흔적 × 그때의 겉질. 0이면 끔(기본)
    lang_elig: float = 0.5                # 평생 배움의 적격 흔적이 스텝마다 남는 몫(듣는 쪽 평생 배움의 들은 낱말 흔적도 같은 몫으로 줄어든다)
    lang_hear_eta: float = 0.0            # 듣는 쪽 평생 배움: 들은 낱말 k의 줄 V[k, j] += 이 값 × 흔적 × (m_j − V[k, j])(m = 듣는 쪽 제 감각의 "참인 정도"). 0이면 배움도 배운 떠올림도 없다(기본 — 옛 동작과 비트까지 같다). 0 ~ 1
    lang_hear_learn: float = 1.0          # 배운 떠올림의 세기: 낱말 k를 들으면 낱말 j의 뜻 칸(감각 칸 쪽 효과)에 이 값 × 믿음 × lang_evoke × V[k, j]를 얹는다(lang_hear_tie는 곱하지 않는다). lang_hear_eta > 0일 때만 쓰인다
    lang_hear_contrast: float = 0.0       # 듣는 쪽 평생 배움의 배경 대비(Rescorla 1968 우연성): 0이면 끔(기본 — 옛 동작과 비트까지 같다). 켜면(0 초과) 배움 목표가 m_j − 이 값 × mbar_j(mbar = 개체 자신의 평소 m 이동 평균)가 되어 V가 [−1, 1]이 되고, 소리가 배경보다 더 예고하는 것만 배운다. 0 ~ 1
    lang_hear_bar_rate: float = 0.01      # 평소 m의 이동 평균 mbar_j의 스텝당 걸음(mbar_j += 이 값 × (m_j − mbar_j)). lang_hear_contrast > 0일 때만 쓰인다. 0 ~ 1
    lang_hear_reward: float = 0.0         # 듣는 쪽 보상 배움(Roth–Erev): 0이면 끔(기본 — 옛 동작과 비트까지 같다). 켜면(0 초과) 개체마다 평생 표 Q[낱말 k, 행동 a](유전 아님 · 태어날 때 0 · [−1, 1])가 생기고, 낱말 k를 들은 스텝에 한 행동 a의 흔적 e[k, a]가 서서 Q[k, a] += 이 값 × r × e[k, a]가 된다(r = 먹어서 들어온 양 ÷ 번식 문턱 − 개체 자신의 평소 이득 이동 평균 — 득이 날 때만 오르고 손해면 내린다). 0 ~ 100
    lang_hear_reward_win: float = 20.0    # 보상 배움의 흔적 창(스텝): 흔적이 스텝마다 (1 − 1/이 값)씩 남는다. 1 ~ 1000
    lang_hear_reward_gain: float = 1.0    # 배운 Q의 쓰임: 낱말 k를 들으면 기저핵 문의 통로 a 문턱 θ_a를 이 값 × 믿음 × Q[k, a]만큼 낮춘다(Q > 0이면 열리기 쉬움 · 믿음은 들은 낱말의 믿음 유전자 — lang_hear_tie는 곱하지 않는다). 0이면 배우기만 하고 안 쓴다(배운 쓰임만 끄는 대조). lang_hear_reward > 0일 때만 쓰인다. 0 ~ 10
    lang_hear_reward_act: float = 0.3     # 낱말을 들은 스텝에 통로 a의 문 지난 명령(0 ~ 1)이 이 값 이상이면 "a를 했다"(흔적을 세운다). lang_hear_reward > 0일 때만 쓰인다. 0 ~ 1
    lang_hear_reward_bar: float = 0.01    # 평소 이득 이동 평균의 스텝당 걸음(개체마다 0에서 시작 — 처음 100스텝쯤은 배경이 덜 쌓였다). lang_hear_reward > 0일 때만 쓰인다. 0 ~ 1
    # 말 부위 둘째 묶음(남 · 지난 일 · 앞일 · 약속을 말할 재료 — 말로 된 규칙 · 벌의 바탕). 넷 다 기본 꺼짐(옛 동작과 비트까지 같다). 켤 때의 숫자는 모두 임시 결정이다
    lang_third: bool = False              # 3인칭: hit · give · eat · pain의 "참인 정도" m을 제 것 대신 시야 안 가장 가까운 남의 것으로(그 개체가 지난 스텝에 쳤다 · 줬다 · 이번 스텝 먹은 것이 들어왔다 · 아프다). 시야는 몸의 see_slot이라 body_sig 또는 body_face가 필요하다
    lang_m_tau: float = 0.0               # 지난 일: 0이면 끔. 1 이상이면 사건 낱말 hit · give · eat · pain의 m을 지난 이 스텝 수의 지수 이동평균(걸음 1/tau)으로("아까 쳤다"). 평균이라 한 번 친 일은 m ≈ 1/tau로 작다 — 임시 결정으로 5 ~ 20을 권한다. 1 ~ 1000
    lang_intent: bool = False             # 앞일: eat · hit · go · stop · give의 m을 이번 스텝 일어난 일 대신 기저핵 문을 지나기 전 겉질의 제안 크기(통로 턱 · 치기 · 앞 · 1 − 앞뒤 가운데 큰 것 · 주기)로(예고 · 위협 · 약속)
    lang_self_bind: int = 0               # 제 말 묶기: 0이면 끔. N > 0이면 제가 낸 낱말을 N스텝 동안 제 떠올림(듣는 쪽 떠올림 길 — 방향이 없는 칸 효과 · 문턱 밀기 · 도파민만)에도 얹는다(약한 약속). 임시 결정으로 5 ~ 20. 0 ~ 1000
    lang_log_every: int = 20000           # talk 기록의 창: 이 스텝마다 lang_log_len 스텝 동안 낸 말을 실행 폴더의 talk.tsv에 적는다(0이면 안 적는다)
    lang_log_len: int = 20
    brain2_ctx_prune_rounds: int = 4      # 자르는 횟수(1 ~ 16)
    brain2_ctx_prune_ratio: float = 0.3   # 다음 번에 자르는 몫 ÷ 앞 번에 자른 몫(1보다 작으면 줄어드는 빠르기 — 생쥐 겉질 40% → 11%는 약 0.28, Navlakha 2015)
    brain2_ctx_use_tau: float = 100.0     # 시냅스 쓰임(|앞 × 뒤|)의 느린 평균의 시간 상수(스텝 · 가지치기가 끝나면 더 안 잰다)

    # ---- 뇌 타고난 회로(brain-innate): 두려움 방향 · 문 자격 흔적 · 놀람 되살림 · 새끼 먹이기 처음 값. 모두 기본 꺼짐 = 옛 비트 ----
    brain2_fear_dir: bool = False         # 두려움에 방향(물러나기): 편도체가 켜져 있어야 한다. 위협의 방위(주목 칸의 cos · sin × 가까움)로 위협 쪽 통로는 문턱을 올리고(닫음) 반대쪽은 내린다(엶):
                                          # 앞 위협 → 앞 닫고 뒤 열기 · 왼 위협 → 왼쪽 돌기 닫고 오른쪽 돌기 열기. 문턱 += 유전자(am_flee) × 두려움 × 방위 성분. 꺼짐 = 두려움이 앞뒤 · 돌기를 한꺼번에 닫기만(얼어붙기)
    brain2_fear_flee: float = 1.0         # 물러나기 세기 유전자(am_flee)의 처음 값(brain2_fear_dir가 켜져 있을 때만 들어간다 · 꺼지면 0). 임시 결정 · 두려움 → 앞뒤 · 돌기 기본(brain2_gate_fear 1.0)과 같은 크기 — 실제 동물의 타고난 도피 반응
    brain2_gate_elig_lambda: float = 0.0  # 문(기저핵) 배움의 자격 흔적을 여러 스텝으로: e ← λ·e + (지금 꼴의 한 스텝 값). 0 = 옛 동작(한 스텝짜리) · 켬 팔 0.8 임시 결정(선조체 도파민 시간 창 0.3 ~ 2초 — Yagishita 2014).
                                          # 주의: 합이 1/(1 − λ)배까지 커지므로(같은 입력이 이어질 때 λ = 0.8이면 5배) 배움 빠르기 유전자(GT_ALPHA_G · N)의 실효 크기가 같이 오른다. 0 ~ 0.99
    brain2_amyg_ph_now: float = 0.0       # 놀람이 연합 가능성을 바로 되살림(Pearce-Hall의 한 스텝 지연을 줄임): 예상 밖 US(오차 ε > 0)를 배울 때 그 단서의 연합 가능성을 max(옛 값, 이 몫 × min(ε, 1))로 쓴다.
                                          # 0 = 옛 동작(연합 가능성은 배운 뒤에야 갱신 — 아는 이웃의 첫 침은 바닥 brain2_amyg_floor 몫만 배운다). 0 ~ 1. 임시 결정 0.5
    feed_g_init: float = 0.0              # 새로 만드는 개체(처음 무리 · 빈 세계 채우기)의 먹이 대주기 유전자(feed_g) 처음 값. 0 = 옛 동작(아무도 안 건넴). feed_enabled가 켜져 있을 때만 들어간다. 0 ~ 1. 임시 결정 · 산 개체는 갈래 때 --b2g-set feed_g=값

    # ---- 무뎌짐(습관화): 같은 동작 · 좋은 맛 · 감각이 짧은 사이에 되풀이되면 덜 끌리고, 쉬거나 딴 일을 하면 돌아온다. 모두 기본 꺼짐(0) = 옛 비트 ----
    brain2_hab_act: float = 0.0           # 동작 무뎌짐: 통로 문턱 += 이 값 × 무뎌짐 h_c × (1 − min(충동 D, 1)). h_c는 그 동작을 할수록(문 × 제안) 오르고 쉬면 내린다. 몸의 모자람이 크면 덜 듣는다. 켬 0.5 임시 결정. 0 ~ 5
    brain2_hab_like: float = 0.0          # 좋아함 무뎌짐(감각 특정 물림 — Rolls 1981): 좋아함 보상 r_l × (1 − 이 값 × h_l × (1 − min(D, 1))). 켬 0.5 임시 결정. 0 ~ 1
    brain2_thal_kappa_floor: float = 0.0  # 시상 감각 습관화의 세기 κ(유전자)의 아래 끝 — 감각 습관화는 사람이 타고난다. 통증 묶음에는 안 씌운다(통각은 잘 안 길든다). 켬 0.7(새 개체 설계값). 0 ~ 1
    brain2_hab_tau_up: float = 20.0       # 동작 무뎌짐이 쌓이는 시간(스텝). 임시 결정 — 뇌 시계의 하루 = brain2_sleep_period
    brain2_hab_tau_rec: float = 60.0      # 무뎌짐이 돌아오는 시간(스텝 · 동작 · 좋아함). 임시 결정
    brain2_thal_kappa_need: float = 0.0   # 감각 습관화의 아래 끝을 몸의 모자람이 푸는 몫: κ 아래 끝 × (1 − 이 값 × min(충동 D, 1)). 배고프거나 다치면 감각에 덜 길든다. 0 = 안 푼다(옛 꼴). 0 ~ 1
    # ---- 흐린 기억: 닮은 일은 덮지 않고 섞여 공통 패턴이 되고, 약해지면 덜 두드러진 칸부터 지워진다. 아주 놀란 일은 안 섞고 따로 또렷이 남는다. 새 저장 칸은 없다. 값은 임시 결정
    brain2_hipp_blur: float = 0.0         # 0 = 끔(옛 꼴 — 닮음 brain2_hipp_ev_merge 이상이면 덮어쓴다). 0보다 크면 사건 칸 닮음이 이 이상일 때 섞는다(켬 0.5). 0 ~ 1
    brain2_hipp_blur_vivid: float = 0.8   # 노르아드레날린 터짐 + 놀람이 이 이상인 일은 안 섞는다 · 세기가 이 이상인 칸에는 평범한 일이 안 섞인다
    brain2_hipp_blur_ref: float = 0.5     # 사건 칸 세기가 이 아래로 내려가면 세부가 지워지기 시작한다
    brain2_hipp_blur_lo: float = 0.5      # 아주 약해진 칸에 남는 몫(열쇠 부분마다 · x̂ 조각). 1이면 안 지워진다
    brain2_replay_ctx: float = 0.0        # 복기가 겉질 패턴도 가르친다(느린파 잠): 튼 사건의 겉질 칸끼리 되먹임 빠른 겹 += 이 값 × 두 칸 활동의 부호 곱 × 시냅스 위 끝 → 같은 스텝의 "옮기기"가 굳은 겹으로 가져간다. 켜려면 brain2_replay · brain2_ctx_w3. 0 = 끔(켬 0.1 임시 결정). 0 ~ 1
    brain2_replay_rem_alpha: float = 0.05  # REM(brain2_replay_rem) 한 스텝에, 아팠던 사건의 맥락 칸에서 편도체의 아픔 억제(소거)가 자라는 몫(남은 틈의). 두려움 가중치는 그대로 — 감정의 날만 무뎌진다. 임시 결정. 0 ~ 1

    # --- 기록 ---
    stats_every: int = 5000
    frame_every: int = 500        # 드문 프레임(전체 흐름용)
    clip_every: int = 200000      # 이 주기로 한 스텝씩 촘촘히 녹화한다(행동을 눈으로 보는 용도)
    clip_len: int = 400           # 촘촘히 녹화하는 길이(스텝)
    frames_per_segment: int = 500
    frame_ring_segments: int = 40  # 최근 이만큼만 남긴다
    keyframe_every: int = 200000   # 드문 프레임은 계속 남긴다
    ckpt_every: int = 1000000
    ckpt_keep_last: int = 12
    ckpt_keep_every: int = 50000000  # 이 배수 스텝의 체크포인트는 지우지 않는다
    event_segment_steps: int = 2000000  # 출생·사망 기록 파일을 이 스텝 수마다 새로 연다
    event_keep_segments: int = 0   # 최근 이만큼의 기록 파일만 남긴다(0이면 전부 남김)
    min_free_gb: float = 2.0       # 디스크 여유가 이보다 적으면 저장하고 멈춘다

    # --- 떨어진 여러 지역(덤불과 함께 · 기본은 꺼짐. 읽는 법 bush.py 머리말) ---
    bush_regions: int = 0          # 0 = 끔(옛 동작 · 상태 해시까지 같다). K > 0이면 덤불 k를 지역 k % K의 원 안에 몰아 놓는다(지역 중심 = 세계를 고른 격자로 나눈 칸 가운데).
                                   # 지역 사이는 덤불이 없는 빈 땅 — 무리마다 역사가 갈라지되 건너가기(이주)는 된다. 옛 체크포인트에서 켜면 덤불 곁 개체를 덤불과 같이 한 번 옮긴다. 임시 결정
    bush_region_r: float = 48.0    # 지역 반지름. 지역 가장자리 사이(중심 간격 − 2 × 이 값)가 시야 · 듣기 거리보다 멀어야 한다(검사한다). 임시 결정
    bush_region_food: bool = True  # 켜면(지역이 켜져 있을 때만) 흩어진 보통 먹이도 지역 안에서만 난다 — 빈 땅을 건너는 길에 먹이가 거의 없다. 임시 결정

    # ---- 새 변이 모형(mut_model) ----
    # 켜면(1) 뇌 2.0 유전자는 "칸마다 확률 μ로 일어나고 크기는 칸의 고정 눈금 × 라플라스"인 더하기 꼴 변이를 받는다(옛 식 v ← v + σ·max(|v|, 0.1)·N은 로그 값이
    # 세대마다 −σ²/2씩 내려가는 곱셈 떠돌기라 선택이 안 붙잡는 칸이 0으로 닳는다). 옛 유전체 가중치도 칸마다 확률 μ로만 변이한다. 0이면 옛 코드 길 그대로(비트까지 같음).
    mut_model: int = 0                # 0 옛 식 · 1 새 식
    hidden_inherit: int = 0           # 유성생식에서 새끼의 뇌 크기(활성 뉴런 수): 0 두 부모 가운데 큰 쪽(옛 — 세대마다 위쪽으로 밀린다) · 1 한쪽 부모의 크기를 반반으로(편향 없음). 그 뒤의 ±1 변이(p_hidden_change)는 그대로
    mut_rate: float = 0.05            # 칸 하나가 출생마다 변이할 확률 μ(뜨거운 자리 · 부모 배율을 곱하기 전). 임시 결정
    mut_size: float = 0.03            # 변이 크기 = mut_size × 블록 σ 비율(옛 σ ÷ 0.1) × 칸의 눈금 s_c × 라플라스(0, 1). 임시 결정: 형질 표현형 표준편차를 눈금의 10%쯤으로 보면 환경 분산 ≈ 0.01·눈금²,
                                      # 변이 분산은 그 10⁻³ ~ 10⁻²(Lynch 1988) → 10⁻⁵ ~ 10⁻⁴·눈금². 세대당 변이 분산 μ·2·mut_size² = 0.05·2·0.03² ≈ 10⁻⁴(위 끝). 효과 크기 분포는 두꺼운 꼬리(추정)
    mut_hot_frac: float = 0.02        # 뜨거운 자리: 칸의 이 몫은 변이율 × mut_hot_mult. 어느 칸인지는 칸 번호의 해시로 고정(세계 씨앗과 무관 — 같은 자리가 늘 뜨거움). 0이면 꺼짐. 임시 결정(사람 CpG: 게놈 약 2%가 새 점 변이의 약 17%)
    mut_hot_mult: float = 10.0        # 뜨거운 칸의 변이율 배율. 임시 결정
    mut_base_m: float = 1.0           # 어미(또는 무성 부모) 쪽 변이율의 바탕 배율. 임시 결정
    mut_base_f: float = 3.0           # 아비 쪽 바탕 배율(유성생식이 합쳐진 뒤에만 쓰임 — 사람의 새 변이는 아비 쪽이 3 ~ 4배). 임시 결정
    mut_age_slope: float = 0.6        # 부모 나이 배율 1 + 기울기 × max(0, 나이 − repro_min_age)/repro_min_age — 어미(무성 부모). 임시 · 추정(Jónsson 2017의 상대 기울기 ≈ 0.6)
    mut_age_slope_f: float = 0.9      # 같은 식의 아비 쪽 기울기(Kong 2012 · Jónsson 2017: 아비 쪽 새 변이가 나이에 비례해 늘어 16 ~ 20년에 두 배 ≈ 0.9). 임시 · 추정
    mut_lof_bias: float = 0.0         # 기능 상실 쪽 쏠림: 변이가 일어났을 때 이 확률로 부호를 "0 쪽"(|v|가 줄어드는 쪽)으로 고정. 0이면 꺼짐(첫 판에서는 끈다 — 지어만 둠)

    # --- 유성생식 · 성선택 · 유전적 부동 (evo-sex 묶음 · 기본은 모두 꺼짐 = 옛 비트. 설계 밑그림 docs/superpowers/specs/2026-11-05-sex-design.md) ---
    sex_enabled: bool = False      # 암수(출생 때 반반)와 짝짓기: 암컷이 범위 안 수컷과만 낳는다. 수컷은 혼자 못 낳는다. 한 벌 유전체(우성 · 열성 없음 — 한계). brain_repro 필요
    mate_range: float = 16.0       # 짝 후보를 찾는 거리(시야와 같게). 후보가 모자라 머릿수가 떨어지면 24 · 32로 넓힌다. 임시 결정(설계 문서 셈: 수컷 200마리 · 512x512에서 반경 16 안 기대 0.6마리)
    mate_n: int = 3                # 후보 수: 범위 안 가까운 수컷 이만큼 가운데서 고른다(지구 2~4마리, Janetos 1980). 임시 결정
    male_min_energy: float = 1.0   # 수컷이 짝 후보가 되는 최소 에너지. 임시 결정
    male_cost: float = 0.02        # 수컷이 짝짓기 한 번에 내는 에너지(장부 L_BIRTH) — 암컷 번식 한 번의 0.1~1%(Hayward & Gillooly 2011). 임시 결정
    cross_rate: float = 0.01       # 섞기: 뇌 2.0 유전자 블록(= 염색체) 안에서 칸 경계마다 부모를 바꿀 확률 — 블록 하나에 교차 약 한 번(사람 염색체 팔 하나에 1~2번). 임시 결정
    orn_enabled: bool = False      # 장식 유전자 orn(암수 모두 물려받고 수컷만 드러냄 · 유지비 orn_cost x orn^2). sex_enabled 필요
    orn_condition: bool = False    # 켜면 보이는 장식 = orn x clip(먹이 찾기 실력 / orn_ref, 0, 1)(값비싼 정직한 신호). 꺼짐이 기본 — 조건과 상관없는 장식(피셔식 폭주)이 먼저. 정직해지는지는 관찰거리
    orn_ref: float = 0.013         # 실력(평생 먹은 양 / max(나이, 200)) 기준 = 맛보기에서 잰 성체(나이 >= repro_min_age) 중앙값 0.0129(PC 끝 체크포인트, 평균 0.0150). 임시 결정
    orn_cost: float = 0.0003       # 수컷만 스텝당 orn_cost x orn^2(장부 L_BASAL) = 장식 1이면 기초 대사(0.003)의 10%. 임시 결정
    mate_consent: bool = False     # 켜면 수컷도 제 뇌의 번식 출력(act의 번식 > 0 — 암컷이 잉태 때 쓰는 것과 같은 출력)이 있어야 짝 후보가 된다. 끄면 옛과 같다(수컷의 뜻을 안 묻는다). 뇌가 번식을 정하는 세계(repro_brain)에서만 닿는다. sex_enabled 필요
    mate_touch: bool = False       # 켜면 짝 후보를 mate_range가 아니라 닿는 거리(2 × agent_radius + hum_touch_r) 안에서만 찾는다. 끄면 옛과 같다 · sex_enabled 필요. 태어남이 크게 줄 수 있다(재기 전)
    mate_choice_sc: bool = False   # 켜면 암컷의 고르기를 뇌가 한다: 상구가 주목한 개체가 후보면 그 개체, 아니면 머리 방향과 각이 가장 작은 후보(난수 없음). mate_choice(선호 유전자)보다 앞선다. 끄면 옛과 같다 · sex_enabled · brain2_sc 필요
    repro_gate_min: float = 0.0    # 0보다 크면 낳는 쪽(mate_consent면 수컷도)의 기저핵 번식 통로 문이 이 값 이상이어야 한다(명령 = 문 × 겉질 제안이라 지금의 "번식 출력 > 0" 판정에는 문이 안 닿는다). 0 = 끔(옛과 같다) · brain2_enabled 필요. 켬 값은 임시 결정 — 문 값 분포를 본 뒤 정한다
    mate_oxt: float = 0.0          # 짝짓기 때 두 쪽의 옥시토신이 오른다: 수치 += 이 값 × (1 − 수치)(Carmichael 1987 — 절정 때 분비). 해마의 개체 기억은 옥시토신이 높을수록 세게 적힌다 — 알아보게 하는 재료일 뿐 곁에 머물거나 돌보게 하지 않는다. 0 = 끔(옛과 같다) · sex_enabled · body_enabled 필요. 켬 값은 임시 결정
    mate_choice: int = 0           # 0 = 암컷이 후보 가운데 늘 균등 무작위(대조) · 1 = 선호 유전자(pref_orn x 보이는 장식 + pref_voice x 목소리 자취)의 softmax(온도 1). 뇌가 아니라 유전자가 고른다. sex_enabled 필요
    contest_enabled: bool = False  # 수컷이 수컷에게 맞으면 hit_step에 적고 contest_lockout 스텝 동안 짝 후보에서 빠진다(공격은 conflict_enabled가 켠 것을 그대로 씀). sex_enabled · conflict_enabled 필요
    contest_lockout: int = 50      # 맞은 수컷이 짝 후보에서 빠지는 스텝 수. 임시 결정
    sex_gene_sigma: float = 0.05   # orn · pref_orn · pref_voice의 더하기 변이 크기(orn은 0 아래로 자름). 임시 결정
    sex_init_sigma: float = 0.3    # 켤 때 · 새로 만드는 개체의 처음 값: orn = |N(0, s)| · 선호 = N(0, s)(0에서 시작하면 선호가 생길 수 없다). 임시 결정
    voice_halflife: float = 100.0  # 목소리 · 말 자취 voice_tr(지수 이동 평균)의 반감 스텝. 임시 결정
    neutral_n: int = 0             # 중립 표지 유전자 수(0 = 없음 — 배열도 난수도 없다). 아무 형질에도 안 쓰이고 물려받고 섞이고 변이한다: 유전적 부동을 재는 것만(보정 장치 없음)
    neutral_sigma: float = 0.05    # 중립 표지의 더하기 변이 크기(처음 값은 N(0, 1)). 임시 결정

    # ---- 인간 재료 — 뼈대(hum-base) ----
    # 사람의 몸 · 뇌라는 재료와 환경만 준다(특정 행동을 끌어내는 장치는 넣지 않는다). 설계 runs/wk/plan-human.md.
    # 꺼져 있으면 옛과 비트까지 같다. 켜져도 아래 시험 칸이 모두 1이고 단계 함수가 비어 있으면 꺼진 세계와 같다.
    # 설정은 P_*를 늘리지 않고 따로 둔 묶음 hum_p(kernels.HU_* · pack_human_params)에 싣는다. 뒤 장치는 아래 묶음에 제 칸을 덧붙인다.
    human_enabled: bool = False    # 켜면 스텝 머리에서 곱 칸 셋(hm_met · hm_spd · hm_frc)을 1로 되돌리고 human_env → human_horm → human_body 단계 함수를 차례로 부른다
    hum_test_met: float = 1.0      # 시험용: 기초대사 곱 칸에 곱한다(human_enabled일 때만). 기본 1 = 영향 없음. 시험 전용
    hum_test_spd: float = 1.0      # 시험용: 속도 상한 곱 칸에 곱한다(human_enabled일 때만). 시험 전용
    hum_test_brn: float = 1.0      # 시험용: 뇌 값 곱 칸에 곱한다(human_enabled일 때만). 시험 전용
    hum_test_frc: float = 1.0      # 시험용: 힘(추력 · 치기 피해) 곱 칸에 곱한다(human_enabled일 때만). 시험 전용
    # ---- 인간 재료 — 몸(hum-body가 이 아래에 덧붙인다 · hum_p 칸 10 ~ 39) ----
    # 몸 묶음(hum-body · human_body.py). 장치마다 하위 스위치(기본 꺼짐) · human_enabled도 켜져야 돈다. 나이는 모두 "사람 나이(년)" — human.years로 스텝에 옮긴다(1년 = max_age ÷ 85 스텝).
    # 값의 출처는 plan-human.md 표 · 확인 수준은 [V] 원문 직접 · [2차] 인용만 · [미확인 · 임시]. 숫자는 임시 결정(사용자가 뒤집으면 여기만 고친다).
    hum_growth: bool = False       # B. 몸 자람: 몸 크기 m(나이) → 기초대사 곱 · 힘 곱 · 뇌 값 나이 곡선(hm_brn)
    hum_m0: float = 0.06           # 갓난 몸 크기(어른 = 1) = 3.4 kg ÷ 60 kg. 임시
    hum_adult_y: float = 18.0      # 몸 크기가 어른 1.0에 닿는 나이(년). 임시
    hum_met_exp: float = 1.0       # 기초대사 ∝ m^exp. 1.0 = 4세(몸무게 어른의 27%)에 뇌 뺀 쉬는 대사가 어른의 약 24%(Kuzawa 2014에서 셈 · [V] 값에서 유도). 임시
    hum_brn_newborn: float = 0.3   # 뇌 값 곱(어른 = 1): 갓난. 신생아 뇌 몫 52 ~ 60% — Kuzawa 2014 PNAS [V]. 임시 맞춤
    hum_brn_peak_y: float = 4.5    # 뇌 값 봉우리 나이(년): 4.2 ~ 4.4세 뇌 몫 봉우리 66% — Kuzawa 2014 [V]
    hum_brn_peak: float = 1.87     # 봉우리의 뇌 값 곱(이때 뇌가 쓰는 절대량이 어른의 약 1.9배 — Kuzawa 2014 [V])
    hum_sick_size: bool = False    # 병의 굶주림(감염 약함 · 치명률 곱)을 제 몸 크기 기준으로 잰다: 분모 e_repro × max(몸 크기, hum_store_floor) — 저장 상한과 같은 눈금.
                                   # 꺼짐 = 옛(갓난이를 어른 기준으로 재어 배가 차 있어도 굶주린 것으로 셌다). 어른은 같다. hum_growth가 필요하다
    hum_path_size: bool = False    # B(하위): 닦인 길의 이동 비용 환급(path_bonus)도 몸 크기를 따른다 — 이동 값과 같은 규칙. 꺼짐 = 옛(몸 크기 0.5 아래의 아이는 길에서 낸 값보다 더 돌려받는다)
    hum_voice_size: bool = False   # B(하위): 소리 값(signal_cost · lang_cost)도 몸 크기를 따른다 — 이동 · 턱 · 쥐기 값과 같은 규칙. 꺼짐 = 옛(갓난이가 어른 값을 낸다: 갓난이 소모의 절반이었다 · 12/07 측정). 사람 아기의 울음은 대사를 13%쯤만 올린다 [2차 · 원문 미확인]
    hum_growth_store: bool = False  # B(하위): 에너지 저장 상한 = e_max × max(m, hum_store_floor). 먹기 · 덤불 뜯기 · 사냥감 먹기의 "배부름" 문턱에 걸린다(상한을 넘으면 더 안 먹음 · 이미 가진 에너지는 안 깎는다)
    hum_store_floor: float = 0.15  # 저장 상한 바닥(어른 대비). 임시
    hum_fertile: bool = False      # C. 번식 창: 사춘기 앞 · 폐경 뒤 번식력 0(암컷), 사이에서 확률. 수컷은 사춘기부터 평생. 낳는 쪽 문턱(process_births)과 짝 후보(_find_mates)가 읽는다
    hum_puberty_y: float = 14.0    # 사춘기(년). 초경 12 ~ 18세 — Walker 2006 [2차] · 첫 번식 19.7세 — Kaplan 2000 [V]. 임시(가운데쯤). repro_min_age도 이 값 근처(≈ 1,976스텝)로 맞춰 쓴다
    hum_fert_decline_y: float = 32.0  # 번식력이 줄기 시작하는 나이(년). 임시
    hum_subfec_y: float = 0.0      # 사춘기 불임기(년): 초경(hum_puberty_y) 뒤 이 기간에 걸쳐 암컷 번식력이 hum_subfec_lo → 1로 곧게 오른다. 0이면 끔(사춘기에 0 → 1 계단 · 옛 동작). 사람 값 5 — 초경 5년째 배란 주기 약 75%(다 자란 값 약 80%) · 초경 → 첫 번식 간격 중앙 약 4년(Walker 2006 [V · 2차])
    hum_subfec_lo: float = 0.15    # 초경 때 번식력(다 자란 값에 견준 몫). 사람 값: 초경 뒤 처음 7 ~ 10주기의 배란 주기 10 ~ 13% ÷ 다 자란 값 80% ≈ 0.15(기초체온 연구 [2차] — 황체기 부족을 무배란으로 셌을 수 있다는 반론 있음)
    hum_menopause_y: float = 47.0  # 번식력 0이 되는 나이(년). 마지막 번식 평균 39.0세 — Kaplan 2000 [V]와 맞게 서서히 · 폐경 나이 자체는 [미확인 · 임시]
    hum_senesce: bool = False      # D. 노화: 몸의 쇠퇴만(힘 · 상처 낫는 속도). 사망은 hum_sen_h0 > 0일 때만 직접
    hum_sen_start_y: float = 40.0  # 쇠퇴가 시작되는 나이(년). 40세부터 사망률 지수 — Gurven & Kaplan 2007 [V]
    hum_sen_rate: float = 0.125    # 시작 뒤 10년마다 줄어드는 몫. 근 파워 10년마다 10 ~ 15% — Mitchell 2012 [2차]
    hum_sen_late_y: float = 70.0   # 이 나이 뒤는 더 빨리 줄어든다(년). 임시
    hum_sen_rate_late: float = 0.3  # 그 뒤 10년마다 줄어드는 몫. 임시
    hum_sen_floor: float = 0.2     # 쇠퇴 곱의 바닥. 임시
    hum_sen_h0: float = 0.0        # 직접 사망 위험: h = h0 × 2^((나이년 − 40) ÷ doubling)을 스텝마다. 0 = 안 씀(기본). 맛보기에서 나이별 사망이 수렵채집 곡선과 크게 어긋날 때만
    hum_sen_doubling_y: float = 8.1  # 사망률이 두 배 되는 햇수 — Gurven & Kaplan 2007 [V]
    hum_muscle: bool = False       # E. 근육량(암수 공통 · 성차는 hm_T뿐)
    hum_musc_lo: float = 0.8       # 안 쓸 때 목표 근육(어른 평균 = 1). 임시
    hum_musc_use: float = 0.5      # 쓰임 u(0 ~ 1)에 따른 목표 증가. 임시
    hum_musc_T: float = 0.7        # 테스토스테론의 근육 효과 계수 a. 목표 × (1 + a × sat(hm_T)) · 어른 수컷 hm_T ≈ 1 · 암컷 ≈ 0.07 기준 평형 근육 남/여 비 ≈ 1.56(Janssen 2000 [V] 1.57배). 임시 맞춤
    hum_musc_T_half: float = 1.0   # sat(T) = T(1 + k) ÷ (T + k)의 k. 크면 거의 선형. (명세 값 a = 0.57 · k = 0.045로는 비가 1.15뿐이라 a · k를 다시 맞췄다 — 보고 참고)
    hum_musc_tau_y: float = 0.5    # 근육이 목표를 따라가는 시상수(년). 임시
    hum_musc_starve: float = 0.15  # 에너지가 e_max의 이 몫 아래이면 목표 × 0.7(굶으면 근육이 빠짐) · 상처 낫는 속도도 절반. 임시
    hum_musc_cost: float = 0.25    # 유지비: hm_met × (1 + cost × (근육 − 1)). 근육은 쉬는 대사의 20 ~ 25% — Elia 1992 [2차] · Wang 2010 [V]
    hum_wound: bool = False        # H. 부상 · 회복: hm_wound(0 ~ 1) · 뇌 입력 BIN_INJURY
    hum_wound_gain: float = 2.0    # 맞아 잃은 에너지 ÷ e_max × 이 값만큼 쌓인다(상한 1). 임시
    hum_wound_heal_y: float = 0.25  # 한 번에 1이 쌓였다 다 낫는 데 걸리는 시간(년 · 곧게). 회복 시간 [미확인 · 임시]
    hum_wound_spd: float = 0.5     # 속도 상한 · 힘이 줄어드는 몫(× hm_wound). 임시 · 미확인
    hum_walk_exp: float = 1.0      # 걷는 힘이 힘 곱(hm_frc = 몸 크기 × 근육 × 늙음 × 상처 × 영양)을 따르는 지수. 1 = 정비례(옛 · 비트까지 같다). 사람 값은 1/6쯤: 걷는 빠르기 ∝ √다리 길이 ≈ 몸무게^0.17(아이 2 ~ 6세의 Froude 수가 같다) · 여/남 0.90 ~ 0.99(Bohannon & Andrews 2011 · 23,111명) · 5 ~ 6세/어른 0.82(Voss 2020) · 근력은 약한 쪽 문턱 아래에서만 빠르기를 깎는다(Buchner 1996). 치기 피해는 힘 곱 그대로 — 임시
    hum_wound_met: float = 0.2     # 상처로 늘어나는 대사(× hm_wound). 임시 · 미확인
    # ---- 인간 재료 — 번식(hum-repro가 이 아래에 덧붙인다 · hum_p 칸 40 ~ 69) ----
    # 번식 묶음(임신 · 안김 · 수유 · 근친의 값). 모두 human_enabled가 켜져야 돌고, 하위 스위치 넷은 기본 꺼짐(꺼지면 난수를 안 뽑고 옛과 비트까지 같다).
    # 시간은 사람 나이(년)로 적고 human.years가 스텝으로 옮긴다(1년 = max_age ÷ 85). 숫자는 모두 임시 결정(출처 · 확인 수준은 줄마다). 설계 runs/wk/spec-hum-repro.md
    hum_preg: bool = False         # 임신: 잉태 = 태아 칸 잡기 · 어미의 쉬는 대사 일부가 스텝마다 태아 저장고로 · 기간이 차면 출산(켜면 child_frac · birth_cost 길은 안 씀)
    hum_gest_y: float = 0.75       # 임신 기간(년). 사람 40주 [V — FAO/WHO/UNU 2004]
    hum_tri1: float = 0.06         # 임신 1 · 2 · 3분기 추가 에너지 = 쉬는 대사(RMR)의 6 · 21 · 35%. FAO/WHO/UNU 2004 [V]
    hum_tri2: float = 0.21
    hum_tri3: float = 0.35
    hum_preg_loss: float = 0.3     # 건넨 양 가운데 합성 손실(L_BASAL — 열로 사라짐). 임시 결정 [미확인]
    hum_preg_slow: float = 0.1     # 임신 후기(진행 2/3 뒤)에 걷는 속도 상한이 최대 이만큼 줆. 임시 결정 [미확인 — 크기]
    hum_miscarry: float = 0.153    # 잉태 때 이 임신이 앞 1/3 안에 끝나기로 정해질 확률. Quenby 2021 [V] 15.3%
    hum_miscarry_hit: float = 4.0  # 외상 유산 확률 = (임신 중 한 스텝에 맞아 잃은 에너지 ÷ e_max) × 이 값, 상한 0.5. 둔상 뒤 태아 사망 3.4 ~ 38% · 중증 40 ~ 50% [2차]
    hum_preg_starve: float = 0.1   # 임신 중 어미 에너지가 이 × e_max 아래면 유산. 임시 결정 [미확인]
    hum_birth_gift: float = 0.0    # 출산 때 어미가 제 에너지의 이 몫을 갓난이에게 한 번에 건넨다(옮김 — 새 에너지 아님). 0 = 사람(태아 저장고뿐). 옛 세계의 child_frac(0.5)에서 0으로 서서히 옮기는 판의 손잡이(hum_preg 필요)
    hum_fecund: float = 1.0        # 월경 주기(29.5일) 한 번당 잉태 확률. 1 = 옛(조건이 맞는 스텝마다 잉태 — 한 스텝이 2.6일이라 사람보다 훨씬 촘촘하다). 사람 유효 값 0.17 ~ 0.38 · 아미시 18 ~ 29세 0.25(Wood 1989 · Wilcox 1988 [2차]). 스텝당 확률 1 − (1 − 이)^(스텝 길이 ÷ 주기)로 옮겨 수유 무월경 곱(hum_lact_amen)과 곱해진다(human_enabled 필요)
    hum_juv_solid: bool = False    # 미숙기 먹이 효율(juv_ramp)을 사체 · 고기에도 곱한다(꺼짐 = 옛: 들판 알에만). 젖먹이는 고형식을 거의 못 먹는다(human_enabled · juv_enabled 필요)
    hum_rmr_brain: float = 0.25    # 쉬는 대사 어림 RMR = 기초대사 × hm_met × (1 + 이 값)(뇌 몫 20%면 뇌 ÷ 기초 = 0.25). 계절 배율 · 개체별 뇌 값은 안 넣음. 임시 결정
    hum_carry_infant: bool = False # 안김: 갓난이는 거의 못 움직이고 · 나이 < hum_carry_y인 개체는 들릴 수 있다(carry_enabled 필요). 누가 들지는 뇌 몫
    hum_walk_y: float = 1.0        # 이 나이(년) 전의 갓난이는 속도 상한이 hum_infant_spd배. 사람 아기 첫 걸음 약 1세 [2차]
    hum_infant_spd: float = 0.1    # 갓난이 속도 상한 곱. 임시 결정 [미확인]
    hum_carry_y: float = 3.0       # 나이 < 이(년)이면 들릴 수 있다. 임시 결정(젖 떼기 · 업어 키우는 시기)
    hum_touch_r: float = 0.5       # 닿는 거리 = 2 × agent_radius + 이 값(아기 들기 · 젖 물림 · 아기와 닿음 — egg_eat · 공격과 같은 꼴)
    hum_infant_load: float = 0.5   # 아기를 들면 이동 비용 곱 = 1 + (carry_cost_mult − 1) × 이 값(아기 몸 크기 몫 — 몸 가지가 크기를 주면 잇는다). 임시 결정
    hum_drop_wound: float = 0.5    # 든 개체의 hm_wound가 이 값을 넘으면 아기를 떨어뜨림(몸 가지가 hm_wound를 채울 때만 닿음). 임시 결정
    hum_lact: bool = False         # 수유: 젖이 나오는 암컷과 닿은 젖먹이에게 에너지가 건너감(친자 확인 없음) · 수유 중 잉태 확률 ↓
    hum_wean_y: float = 2.5        # 젖 떼기(년): 출산 뒤 이 기간 동안 젖이 나올 수 있고, 나이 < 이이면 젖먹이. Sellen & Smay 2001 [2차] 2.4 ~ 2.5년
    hum_dry_y: float = 0.1         # 마지막으로 젖을 물린 지 이(년) 안이면 젖이 나옴 · 수유 무월경. 임시 결정 [미확인]
    hum_lact_prl: float = 0.2      # hm_prl이 0보다 크면(호르몬 가지) 젖 조건을 타이머 대신 hm_prl > 이 값으로. 임시 결정
    hum_milk: float = 0.5          # 젖 건넴(앞 hum_milk_switch_y년): 어미 RMR × 이. 완전 수유 = RMR의 약 50%(675 kcal/일) — FAO [V]
    hum_milk2: float = 0.34        # 그 뒤: 어미 RMR × 이(460 kcal/일 — FAO 2004 [V])
    hum_milk_switch_y: float = 0.5 # 젖 양이 hum_milk → hum_milk2로 바뀌는 아기 나이(년). FAO 2004 [V] 앞 6개월
    hum_milk_loss: float = 0.2     # 건넨 양 가운데 젖 합성 손실(L_BASAL). 합성 효율 약 80%. 임시 결정
    nurse_front: bool = False      # 젖은 어미 몸 앞에서만 물린다: 켜면 어미가 안고 있는 젖먹이, 또는 어미 머리 방향 앞쪽 각(aim_fov) 안의 젖먹이만 젖 · 빠는 자극을 주고받는다. 어미의 뇌가 몸을 돌려 누구에게 물릴지 정한다(누구에게 주라는 규칙은 없다). 끄면 옛과 같다(닿기만 하면 방향과 상관없이). hum_lact 필요
    hum_lact_amen: float = 0.9     # 수유 중(최근 hum_dry_y 안에 젖을 물림) 잉태 확률 × (1 − 이). 수유 무월경 · 출산 간격 41.3개월 — Kaplan 2000 [V]. 임시 크기
    hum_inbreed: bool = False      # 근친의 값: 근친 계수 F인 새끼는 어린 시절 사망 위험이 오름(sex_enabled 필요). 피하게 만드는 장치는 없음
    hum_inbreed_k: float = 0.04    # 사촌 사이(F = 1/16)의 새끼가 hum_inbreed_age_y까지 더 죽는 확률. Bittles & Neel 1994 [2차] +3.5 ~ 4.4%. F에 비례
    hum_inbreed_age_y: float = 10.0 # 근친 위험이 적용되는 나이(년). Bittles & Neel 1994 [2차] 10세까지
    # ---- 출산 때 어미 사망(birth-death) ----
    hum_birth_death: float = 0.0   # 출산 한 번당 어미가 죽을 확률(0 = 옛 · 난수도 안 뽑음). 어미의 에너지를 0으로 만들어(L_LOST) 다음 스텝 process_deaths가 굶주림과 같은 길로 죽인다(사망 기록의 원인 칸은 굶어 죽음 · 센 수는 통계 hm_birth_death). 갓난이는 살아서 태어난다. hum_preg 필요.
                                   # 사람 값 임신당 약 1 ~ 2%: Hiwi 55 ~ 75번에 한 번(Hill · Hurtado · Walker 2007 [V]) · 전근대 영국 교구 1.2%(최고 1.7% — Reid · Cambridge Group [V 2차]). 권하는 켬 값 0.015 · 임시 결정. docs/research/raw/maternal-mortality.md
    # ---- 잉태 확률 유전 형질(fecund-gene) ----
    hum_fecund_gene: bool = False  # 켜면 주기당 잉태 확률이 개체마다 유전자(뇌 2.0 유전자 블록 "fecund" · 처음 값 = hum_fecund · 범위 0.01 ~ 0.95 · 변이 σ 0.1)가 되고, 번식 루프가 암컷 자신의 값을 스텝당 확률로 바꿔 쓴다(hum_fecund 대신).
                                   # 꺼짐 = 옛(고정 hum_fecund · 비트까지 같음). brain2_enabled · human_enabled가 켜져 있고 hum_fecund < 1이어야 쓴다. 끝없는 상승은 임신 · 수유의 에너지 대가(hum_preg · hum_lact · hum_lact_amen)가 막는다 — 새 대가 장치는 없다
    # ---- 인간 재료 — 호르몬(hum-horm이 이 아래에 덧붙인다 · hum_p 칸 70 ~ 99) ----
    # 호르몬은 뇌 신호와 몸의 사실까지만 준다(행동 출력을 고치는 새 길 없음). human_enabled와 hum_horm_enabled 둘 다 켜져야 돈다.
    # 사람 값은 년 단위로 적고 human.years로 스텝으로 옮긴다(1년 = max_age ÷ 85). 값은 모두 임시 결정(출처 · 확인 수준은 줄마다).
    hum_horm_enabled: bool = False     # 호르몬 장치 스위치(테스토스테론 · 돌봄 호르몬 · 울음 · 신생아 반사 · 친족 단서 · 면역 함수)
    # J. 테스토스테론 hm_T(0 ~ 1)
    # hum_puberty_y(사춘기 · 년): 몸 묶음(번식 창)의 설정을 같이 쓴다 — 이 나이부터 테스토스테론 바탕 수치가 어른 값으로
    hum_T_pre: float = 0.03            # 사춘기 앞 바탕 수치 — 임시 [미확인]
    hum_T_male: float = 0.9            # 어른 수컷 바탕 수치 — 1이면 이김 효과가 천장에 걸려 0.9로 둠 · 임시
    hum_T_female: float = 0.06         # 어른 암컷(무성 포함) 바탕 수치 — 남녀 배율 15배 [미확인 · 임시]
    hum_T_tau_y: float = 2.0           # 바탕 수치로 다가가는 시간 상수(년) — 오르내림이 이 눈금의 느린 평균이다 · 임시
    hum_T_win: float = 0.05            # 이김 +1 · 짐 −1 직후 수치 × (1 ± 이 값) — 승자 효과 d ≈ 0.20 Geniole 2017 [2차]
    hum_T_infant: float = 0.3          # 아기와 오래 닿으면 바탕에서 최대 이만큼 내림 — 새 아비 −26 ~ −34% Gettler 2011 PNAS [V]
    hum_T_sick: float = 0.1            # 앓으면 내림 — 감염 때 −10% Muehlenbein 2010 [2차]
    hum_T_cort: float = 0.2            # 느린 스트레스가 높으면 최대 이만큼 내림 — 임시 [미확인]
    # K. 돌봄 호르몬(옥시토신은 몸 2.0 분비 반사에 계기를 더하고, 프로락틴은 hm_prl 저장 칸)
    hum_oxt_birth: float = 1.0         # 출산(hm_birth) 때 옥시토신 분비 반사 항 — Bosch & Neumann 2012 [V] · 임시 크기
    hum_oxt_suck: float = 0.6          # 젖 물림(hm_suck) × 이 값 — 물리는 쪽 · 빠는 쪽 모두 · Uvnas Moberg 2020 [V] · 임시 크기
    hum_oxt_infant: float = 0.3        # 아기와 닿음(hm_inf) × 이 값 — 암수 모두(아비 쪽 값은 [미확인]이라 같은 닿음 반사) · 임시
    hum_prl_up: float = 0.2            # 젖 물림 × 이 값만큼 프로락틴이 오름(어른만)
    hum_prl_tau_y: float = 0.1         # 프로락틴이 내리는 시간 상수(년) — 임시
    hum_prl_birth: float = 0.5         # 출산 때 프로락틴이 이 값 아래면 이 값으로 — 임시
    hum_care_reward: float = 0.5       # 보상 신호 = 이 값 × (옥시토신 + 프로락틴) × (아기와 닿음 · 젖 물림 가운데 큰 쪽) → 도파민 분비 반사 항 · 아편계 터짐 항(뇌 신호까지만) · 임시
    # L. 스트레스(코르티솔)
    hum_cort_immune: float = 0.3       # immune_factor = 1 − 이 값 × 느린 스트레스(환경 가지의 질병이 읽는다) — Dickerson & Kemeny 2004 [2차] · 임시
    # M. 울음 · 신생아 반사
    hum_cry_y: float = 3.0             # 울음이 줄어 0이 되는 나이(년) — 임시
    hum_cry_hunger: float = 0.4        # 에너지가 e_max의 이 몫 아래면 허기로 운다 — 임시
    hum_cry_ch: int = 0                # 울음이 실리는 옛 신호 채널(0 · 1)
    hum_cry_na: float = 0.3            # 울음을 들으면 노르아드레날린 분비 반사 항(각성) — 임시
    hum_reflex_y: float = 0.46         # 손 쥐기 반사가 사라지는 나이(년) — 약 5 ~ 6개월 AAP [2차](grasp_reflex가 낸다)
    # 어미 냄새 쪽 돌기 반사가 사라지는 나이 = 위 번식 묶음의 hum_wean_y(젖 떼기 · 2.5년)를 같이 쓴다 — 이 세계 아기는 일찍 움직이므로 젖 떼기까지(임시)
    hum_reflex_gain: float = 1.0       # 어미 냄새 쪽 돌기가 문 문턱을 미는 크기(r(나이) × 이 값 × 가까움 × 방위 성분) — 임시 · 두려움 방향(brain2_fear_flee 1.0)과 같은 크기
    hum_orexin: float = 0.0            # 굶주림 각성(오렉신 → 중뇌 걷기 중추): 깨어 있는 개체의 앞 통로 문턱을 이 값 × 굶주림(1 − 에너지 ÷ e_repro · 0 ~ 1)만큼 내린다. 0 = 꺼짐(옛과 같다). 값 · 출처는 docs/research/raw/2026-12-04-hunger-orexin-locomotion.md — 임시
    hum_smell_r: float = 6.0           # 냄새 거리(월드 단위 · 닿는 거리 2 × agent_radius의 3배쯤) — 임시
    hum_smell_tol: float = 0.8         # 각인한 서명과 이만큼 이내로 닮은 서명이면 어미 냄새로 침(서명 거리 · 발생 잡음 0.15 × √8 쯤) — 임시
    # N. 친족 단서
    hum_kin_ref: float = 2.0           # 친족 단서 = clip(1 − 가장 가까운 개체와 서명 거리 ÷ 이 값, 0, 1) — 남남 서명 거리 ≈ 2 · 임시
    # ---- 인간 재료 — 환경(hum-env · hum_p 칸 100 ~ 124 + 덧구간 140 ~ 159 · rng 75 ~ 79 + 28 · 29) ----
    # 사람의 몸 · 뇌라는 재료와 환경만 준다 — "아프면 덜 움직이게" 같은 행동 장치는 없다(몸의 값과 뇌 입력 빈칸뿐). 장치마다 스위치(기본 꺼짐 · human_enabled와 함께 켜져야 돈다 · 꺼지면 옛과 비트까지 같다).
    # 생애 눈금: 1년 = max_age ÷ 85 스텝(human.years). 하루 = 뇌 2.0 잠 주기(brain2_sleep_period). 기온 1눈금 ≈ 2°C(열중립 ±1눈금 ↔ 28 ~ 32°C · 임시 환산).
    # 값 옆 [V] = 원문에서 확인, [2차] = 인용만 봄, [미확인] = 못 찾음(값은 임시).
    # -- O. 낮밤 --
    hum_day: bool = False          # 켜면 빛(밤 몫 hum_night_frac인 주기 함수)이 밤에 시야를 줄이고(hum_night_vis) 뇌 입력 빈칸 BIN_LIGHT · BIN_MELATONIN에 닿고, hum_circadian > 0이면 뇌 2.0 잠의 일주기 몫을 이 빛에 맞춘다(body_enabled 없이도 시야 · 잠은 돈다)
    hum_night_frac: float = 0.4    # 하루 가운데 밤의 몫(0 ≤ x < 1). 임시 결정 — 사람 잠 5.7 ~ 7.1시간 = 하루의 24 ~ 30%(Yetish 2015 [2차])보다 넉넉히 어둡게
    hum_night_vis: float = 0.7     # 밤의 보는 거리 배수(0 < x ≤ 1). 임시 결정 · 약하게 — 이 세계의 하루는 생애 눈금으로 0.7년이라 밤이 계절처럼 작동한다(세게 주지 않는다). 동물 감각(먹이사슬)은 같은 거리를 쓴다
    hum_circadian: float = 0.3     # 뇌 2.0 잠의 일주기 몫 a_c(졸림 Z에 더하는 코사인의 크기 — 지금 기본 0)를 이 값으로 두고 위상을 세계의 빛에 맞춘다(밤에 졸림이 큼). 0이면 안 건드린다. 뇌 2.0 잠이 꺼져 있으면 효과 없음. 임시 결정 — 잠든 몫이 하루의 24 ~ 30%에 오는지 summary의 sleep_frac으로 본다
    # -- P. 체온 --
    hum_temp: bool = False         # 켜면 기온 T(x, y, t)에서 열중립 구간 밖의 정도로 기초 대사 곱 hm_met(떨림 · 더위)와 속도 곱 hm_spd를 정하고, 옛 겨울 기초 대사 배수(winter_basal_mult)는 쓰지 않는다(두 번 셈 금지). 이미 있는 추위 감각(temp_ref)에는 새 기온의 추위를 준다. 뭉쳐 자기(huddle_enabled)는 추운 개체가 있을 때만 돈다
    hum_T_base: float = 0.0        # 바탕 기온(열중립 가운데 = 0 · 눈금). 임시 결정
    hum_T_season: float = 1.5      # 계절 진폭(season_enabled일 때 · 겨울 한가운데 −이만큼 · 반대쪽 +이만큼). 임시 결정 — 겨울 한가운데 1.5눈금 ≈ 3°C 낮음 → 떨림 곱 1.5로 옛 winter_basal_mult 1.5와 같은 크기
    hum_T_night: float = 0.5       # 밤의 기온 낙폭(빛 0일 때 −이만큼 · 빛에 비례). 임시 결정 · 미확인
    hum_T_lat: float = 0.5         # 세로 기울기: y = 0 쪽이 +이만큼 · y = 세계 높이 쪽이 −이만큼. 임시 결정 · 미확인
    hum_tnz: float = 1.0           # 열중립 구간의 반폭(± 눈금). 사람 28 ~ 32°C [미확인 · 임시] ↔ 1눈금 ≈ 2°C
    hum_shiver: float = 1.0        # 구간 아래 모자란 눈금당 대사 증가(hm_met *= 1 + 이값 × 모자란 정도 · 상한 5배 — 떨림은 쉬는 대사의 최대 약 5배, Eyolfson 2001 [2차]). 임시 결정
    hum_heat: float = 0.2          # 구간 위 넘친 눈금당 대사 증가(더위). 임시 결정 · 미확인
    hum_heat_spd: float = 0.1      # 구간 위 넘친 눈금당 속도 상한 감소(hm_spd *= max(0.2, 1 − 이값 × 넘친 정도)). 임시 결정 · 미확인
    # -- Q. 질병 --
    hum_disease: bool = False      # 켜면 병원체 하나: 앓음 hm_sick(0 ~ 1 · 앓는 기간 동안 곧게 줄어 0이 되면 나음) · 면역 hm_imm(나은 뒤 1 → 천천히 내려감). 닿음 · 상한 먹이(spoil_enabled) · 바깥 저장소로 옮고, 앓는 동안 대사 ↑ · 힘 ↓ · 속도 ↓ · 사망 위험 · 뇌 입력 BIN_SICK
    hum_beta: float = 0.05         # 닿음 전염: 앓는 개체와 닿는 거리 안에 있을 때 스텝당 확률(× (1 − 면역) × 굶주림 약함 · 앓는 개체가 여럿이면 1 − (1 − p)^k). 임시 결정 · [미확인]
    hum_contact_r: float = 0.0     # 닿는 거리. 0이면 2 × agent_radius + 0.5(뭉쳐 자기와 같은 거리)
    hum_hunger_weak: float = 0.5   # 굶주림 약함: 에너지가 번식 문턱(e_repro) 아래로 내려가면 전염 확률에 곱하는 (1 + 이값 × 모자란 몫). 호르몬 · 몸 가지의 약함 함수가 합쳐지면 거기서 더 곱한다. 임시 결정 · [미확인]
    hum_spoil_sick: float = 0.3    # 상한 먹이를 먹으면 앓을 확률 = 이값 × 상한 정도(0 ~ 1) × (1 − 면역). 상한 정도 = 1 − (1 − spoil_rate)^(난 지 spoil_after를 넘긴 스텝). spoil_enabled가 있어야 의미. 임시 결정 · [미확인]
    hum_reservoir: float = 1e-5    # 바깥 저장소: 스텝당 이 값 × 머릿수의 확률로 아무 개체 하나가 걸린다(작고 옮겨 다니는 집단에서는 접촉 전염병이 안 유지되므로 바깥에서 가끔 들어온다 [2차]). 임시 결정 · [미확인]
    hum_env_inf_y: float = 0.0     # 환경에서 오는 병(물 · 흙 · 벌레 · 짐승): 면역 0 · 온전한 몸인 한 사람이 한 해에 걸리는 건수. 앓지 않는 개체마다 스텝당 따로 뽑는다(확률 = 이값 ÷ 한 해 스텝 수 × (1 − 면역) × 약함 — 닿음 전염과 같은 약함). 0이면 끔(옛 저장소 hum_reservoir는 스텝당 많아야 한 명이라 머릿수 500에서 온 집단에 한 해 0.7건이 천장이었다)
    hum_imm_tau_y: float = 3.0     # 면역이 1에서 내려가는 시간 상수(년). 임시 결정 · [미확인]
    hum_sick_y: float = 0.1        # 앓는 기간(년 · 0.1년 = 36일). 임시 결정 · [미확인]
    hum_fever: float = 0.25        # 앓는 동안 기초 대사 곱 1 + 이값 × hm_sick(열 1°C에 대사 +10 ~ 13% · 2°C 어림 [2차])
    hum_sick_frc: float = 0.3      # 앓는 동안 힘 · 속도 곱 1 − 이값 × hm_sick. 임시 결정 · [미확인]
    hum_sick_cfr: float = 0.02     # 앓는 동안 죽을 확률(치명률) — 어른 2%. 스텝당 위험 = −ln(1 − 치명률) ÷ 앓는 스텝 수. 임시 결정 · [미확인] — 수렵채집 사망의 70.1%가 병(Gurven & Kaplan 2007 [V])이라 맛보기에서 사망 원인 몫을 보고 맞춘다
    hum_sick_mult: float = 5.0     # 어린 나이(hum_sick_juv_y 미만)와 늙은 나이(hum_sick_old_y 초과)의 치명률 배수. 임시 결정 · [미확인]
    hum_sick_inf_mult: float = 0.0 # 갓난이 치명률 배수: 치명률 × (1 + 이값 × exp(−나이 ÷ hum_sick_inf_tau_y)) — 사람 사망 곡선의 미숙기 항 꼴(Siler · Gurven & Kaplan 2007). 0이면 끔
    hum_sick_inf_tau_y: float = 0.884  # 갓난이 배수가 줄어드는 시간 상수(년) = 1 ÷ 1.131(수렵채집 평균 Siler b1)
    hum_sick_hunger: float = 0.0   # 굶주림이 병의 치명률을 키운다: 치명률 × (1 + 이값 × 굶주림²) · 굶주림 = 1 − 에너지 ÷ e_repro(0 ~ 1). 심하게 마른 아이의 사망 9.7배 · 중간 2.5배 · 가벼움 1.8배(Black 2008) → 8.7이면 바닥에서 9.7배(제곱 꼴은 임시 · 에너지 굶주림을 쇠약 정도(체중 z점수)에 맞댄 것은 근사). 0이면 끔
    hum_sick_juv_y: float = 5.0    # 어린 나이 기준(년)
    hum_sick_old_y: float = 60.0   # 늙은 나이 기준(년)
    # -- R. 영양소 --
    hum_nutri: bool = False        # 켜면 에너지 말고 몸 저장고 둘(hm_nut: 동물성에 많은 것 · 식물성에 많은 것)이 스텝마다 줄고 먹으면(먹이 종류별 함량표 human_eat.CP_* · CC_*) 찬다. 바닥나면 힘 ↓ · 사망 위험 · 뇌 입력 빈칸(BIN_SPARE + 2 · + 3)에 모자람
    hum_nutC_y: float = 1.0        # 식물성에 많은 것(비타민 C 쪽)이 가득에서 바닥까지 가는 시간(년). 사람 값 84 ~ 97일 = 0.25년(Hodges 1971 [2차])이지만 이 세계는 먹이 간격이 0.5년 안팎(생애 눈금 1년 = 141스텝에 끼니가 70 ~ 100스텝마다)이라 사람 값 그대로는 늘 바닥이다 → 활동 눈금 보정 ×4. 임시 결정 · 판단 필요
    hum_nutP_y: float = 2.0        # 동물성에 많은 것(단백질 · 지방 쪽)이 가득에서 바닥까지 가는 시간(년). 사람 값 0.5년 임시(미확인) ×4(위와 같은 보정). 임시 결정 · 판단 필요
    hum_nut_frc: float = 0.7       # 바닥났을 때 힘 곱(둘 중 더 모자란 쪽 정도에 비례해 1 → 이 값). 임시 결정
    hum_nut_death: float = 5e-5    # 모자람 정도 1(바닥)인 저장고 하나당 스텝당 사망 위험. 기본값은 근거 없는 임시값(한 사람당 연 약 0.9%를 죽임) — 사람 값은 0에 가깝다(수렵채집 사인에 영양 결핍 직접 사망은 Hiwi 접촉 전 0 / 153건 · 어른 0% — docs/research/raw/2026-12-04-nutrient-deficiency-mortality.md) → 사람 재료 판에서는 0으로 준다
    hum_nut_low: float = 0.1       # 저장고가 이 몫(0 ~ 1) 아래로 내려가면 모자람이 시작되고 0에서 가득 모자람. 임시 결정
    hum_nut_ref: float = 0.3       # 먹이 에너지 이만큼이 함량 1인 저장고를 가득 채운다(먹은 에너지 × 함량 ÷ 이값만큼 참). 임시 결정
    # ---- 인간 재료 — 세계(hum-world · hum_p 칸 125 ~ 139 · rng 80 ~ 84 · 파일 human_world.py) ----
    # 협력 · 나눔에 덤을 주는 장치는 없다. 세계의 물리 규칙만(조사 docs/research/raw/2026-12-03-human-cooperation-ecology.md). 모두 human_enabled와 제 스위치가 같이 켜져야 돈다.
    # T 저장고 · U 큰 사냥감 · V 들쭉날쭉은 설정 값을 바꿔치는 길(human_world.eff — 원래 cfg는 그대로 저장된다). 숫자는 모두 임시 결정.
    hum_store: bool = False        # 저장 상한 e_max를 쉬는 대사 × years(hum_starve_y)로 줄이고 에너지 눈금(e_repro · e_start · 먹이 한 알 · birth_cost · 피해 · 반격 …)을 같이 줄인다
    hum_starve_y: float = 1.0      # 가득 찬 어른이 굶어 버티는 시간(년 · 1년 = max_age ÷ 85 스텝). 사람은 약 37 ~ 60일 = 0.1 ~ 0.16년 [미확인 · 추정, 조사 5절]이나 이 세계는 먹이 찾기 걸음이 사람보다 훨씬 길어
                                   # 그대로는 못 쓴다 — 사용자 "너무 길게도 짧게도 말고" → 가운데값 1년(옛 e_max 8은 약 10년). 임시 결정
    hum_rest_ref: float = 0.0      # 쉬는 대사(스텝당) 어림. 0이면 basal_cost + 0.5 × brain_cost(= 0.006)
    hum_repro_frac: float = 0.5    # 번식 문턱 e_repro = 이 비율 × 저장 상한(옛 4 ÷ 8). 임시 결정
    hum_start_frac: float = 0.25   # 처음 · 재주입 개체의 에너지 e_start = 이 비율 × 저장 상한(옛 2 ÷ 8). 임시 결정
    hum_food_frac: float = 0.125   # 먹이 한 알(한 입)의 에너지 food_energy = 이 비율 × 저장 상한(옛 1 ÷ 8). 알이 작아지는 만큼 알 수가 는다(food_inflow ÷ 알 크기). 임시 결정
    hum_birth_frac: float = 0.0375  # 번식 때 사라지는 에너지 birth_cost = 이 비율 × 저장 상한(옛 0.3 ÷ 8). 임시 결정
    hum_biggame: bool = False      # 큰 사냥감은 여럿이: 사냥감 가죽 (hum_game_n − 0.5) × attack_damage 미만의 한 스텝 피해는 체력을 못 깎는다. prey_enabled가 켜져 있어야 한다
    hum_game_n: float = 3          # 쓰러뜨리는 데 같은 스텝에 쳐야 하는 최소 개체 수 — 소수도 됨(1.5면 가죽 0.2: 도구 든 혼자는 느리게 · 맨손 혼자는 불가 · 12/05)(조사 2절 제안 2 ~ 5개체 · prey_sat_n 이하). 임시 결정
    hum_game_ttk: float = 30.0     # 정확히 hum_game_n마리가 칠 때 쓰러지는 데 걸리는 스텝 → 사냥감 체력 = ttk × 0.5 × attack_damage. 임시 결정
    hum_game_meals: float = 0.0    # > 0이면 유입에서 생기는 사냥감(prey_breed 꺼짐)의 고기 총량 = 저장 상한의 이 배(조사 2절 추정 20 ~ 50배 [미확인]). 0이면 안 바꾼다.
                                   # prey_breed 켜짐이면 고기는 초식 동물 몸 에너지(prey_breed_*)에서 나와 이 칸이 안 쓰인다
    hum_patchy: bool = False       # 먹이 자리를 드물고 작고 자주 옮겨 가게(같은 평균 공급 · 분산만 큼 — 사람 큰 사냥감 성공 하루 약 3%, 조사 1절 [2차]). 아래 넷이 n_patches 따위를 바꿔친다
    hum_patch_n: int = 4           # 먹이 자리 수(바탕 16). 임시 결정
    hum_patch_sigma: float = 8.0   # 자리 하나의 퍼짐(바탕 18). 임시 결정
    hum_patch_uniform: float = 0.0  # 아무 데나 나는 비율(바탕 0.15). 임시 결정
    hum_patch_life: int = 4000     # 자리가 옮겨 가는 주기 스텝(바탕 20000). 임시 결정
    hum_pred_group: bool = False   # 포식자는 무리 앞에서 물러남: 겨눈 개체 둘레에 깨어 있는 어른(자신 포함)이 hum_pred_n 이상이면 겨누지 않는다. predator_enabled가 켜져 있어야 한다.
                                   # 근거: 포식 위험이 큰 곳의 무리가 큼(Hill & Lee 1998 [2차]) · 반대 증거도 있음(Shultz 2004 [2차]) → 근거가 약해 기본 꺼짐
    hum_pred_r: float = 16.0       # 무리로 세는 반지름(중심 거리 · 시야와 같게). 평생 통계(hum_life_stat)의 "곁"도 같은 반지름. 임시 결정
    hum_pred_n: int = 3            # 이만큼 이상이 모여 있으면 덤비지 않는다(조사 3절 제안 3마리 이상). 임시 결정
    hum_pred_p: float = 0.0        # 무리 앞에서도 덤비는 확률(0 = 늘 물러남 · 조사 3절 제안 0.3). 0보다 크면 난수(S_HUM_WORLD_PRED_GROUP). 임시 결정
    hum_life_stat: bool = False    # 평생 둘레 몫 hm_soc를 재고 summary에 life_solo · life_group · 사망 원인 몫(dshare_*)을 낸다(세계에는 영향 없음)

    # ---- 약초(herb) — 병에 듣는 풀. 환경 재료만: 행동 규칙 · 보상 · 끌림 장치는 없다. 조사 docs/research/raw/herb-self-medication.md ----
    herb_enabled: bool = False     # 켜면 세계에 약초 먹이 칸(KIND_HERB)이 드문드문 난다(스텝당 herb_rate 확률로 한 포기 · 산 포기가 herb_cap 미만일 때). 먹으면: 앓는 중이면 남은 앓음 × (1 − herb_effect) · 건강하면 에너지 herb_harm를 잃고(장부 L_LOST) · 맛 기억의 음의 칸이 −herb_bitter 쪽으로 움직인다(이미 있는 맛 길 그대로). 병 장치(human_enabled + hum_disease)가 없으면 앓음 효과는 닿을 데가 없다
    herb_rate: float = 0.2         # 스텝당 새 포기가 날 확률(0 ~ 1). 임시 결정 · 근거 없음. 앓는 기간이 3스텝쯤이라(hum_sick_y 0.0238년) 포기가 아주 드물면 앓는 동안 마주칠 일이 없다
    herb_cap: int = 300            # 한꺼번에 산 포기 수 상한(512 × 512 세계). 임시 결정
    herb_energy: float = 0.0       # 포기 하나의 영양(먹이 에너지). 0 = 영양 없음(생기는 에너지 없음). 0보다 크면 놓일 때 L_SPAWN에 적는다
    herb_effect: float = 0.5       # 앓는 중에 먹으면 남은 앓는 기간 × (1 − 이값). 임시 결정 · Huffman 1993: 먹은 뒤 20 ~ 24시간 안에 눈에 띄게 회복(앓는 기간 약 8.7일 기준이면 절반쯤 줄어드는 크기) · 알 수 130 → 15(한 증례). 강하게 0.8
    herb_harm: float = 0.1         # 건강할 때 먹으면 잃는 에너지(독 poison 1.0 · 먹이 한 알 1.0과 같은 단위 — 먹이 한 알의 10%). 임시 결정 · [미확인] 건강한 개체의 해를 잰 값은 못 찾았다(vernonioside · sesquiterpene lactone의 세포독성은 정성만)
    herb_bitter: float = 0.5       # 먹을 때 맛 기억의 음의 칸이 움직이는 목표(−이값 · 0 ~ 1). 쓴맛 = 속의 vernonioside 쪽. 임시 결정

    # ---- 파생 값 ----
    @property
    def n_in(self) -> int:
        return 2 * self.vision_sectors + N_INTERNAL + self.n_spare_in

    @property
    def n_out(self) -> int:
        return N_ACTIONS + self.n_spare_out

    @property
    def needs_ext(self) -> bool:
        """확장 입출력 칸(preset=ext)이 필요한 장치가 하나라도 켜져 있는가."""
        return (self.season_enabled or self.spoil_enabled or self.carry_enabled or self.prey_enabled
                or self.huddle_enabled or self.predator_enabled)

    @property
    def field_cap(self) -> bool:
        """먹이 상한을 들판 알 수(C_NFIELD)로 재는가. 꺼져 있으면 칸 점유 수(C_NFOOD)로 잰다.
        들판 아닌 물건(든 알, 고기)이 생기는 장치가 켜져 있으면 켠다."""
        return self.carry_enabled or self.prey_enabled or self.predator_enabled

    @property
    def animals_on(self) -> bool:
        """동물 배열을 쓰는 장치가 하나라도 켜져 있는가."""
        return self.prey_enabled or self.predator_enabled

    @property
    def ext_size(self) -> bool:
        """입출력 자리가 확장 크기(preset=ext)인가. 계수기·예산 배열 길이가 이것을 따른다."""
        return (self.n_spare_in >= N_STAGE_IN + N_EXT_IN
                and self.n_spare_out >= N_STAGE_OUT + N_EXT_OUT)

    @property
    def ext_in0(self) -> int:
        """확장 입력 블록의 첫 입력 번호."""
        return 2 * self.vision_sectors + N_INTERNAL + N_STAGE_IN

    @property
    def taste_in0(self) -> int:
        """맛 블록의 첫 입력 번호(확장 블록 바로 뒤)."""
        return self.ext_in0 + N_EXT_IN

    @property
    def norm_in0(self) -> int:
        """규범 블록의 첫 입력 번호(맛 블록 바로 뒤)."""
        return self.taste_in0 + N_TASTE_IN

    @property
    def body_in0(self) -> int:
        """몸 2.0 블록의 첫 입력 번호(규범 블록 바로 뒤)."""
        return self.norm_in0 + N_NORM_IN

    @property
    def taste_vis0(self) -> int:
        """기억으로 물든 먹이 시야 첫 칸의 입력 번호(맛 장치가 안 돌면 −1)."""
        return self.taste_in0 + TASTE_VIS if self.taste_enabled and self.n_in >= self.taste_in0 + N_TASTE_IN else -1

    @property
    def brain_in0(self) -> int:
        """뇌 2.0 블록의 첫 입력 번호(몸 2.0 블록 바로 뒤)."""
        return self.body_in0 + N_BODY_IN

    @property
    def hand2_in(self) -> int:
        """둘째 손 감각의 입력 칸(절대 번호). 뇌 2.0이면 뇌 블록의 빈칸 BIN2_HELD2(몸 블록 47은 hum_nutri가 쓴다), 아니면 몸 블록의 BIN_HELD2."""
        return self.brain_in0 + BIN2_HELD2 if self.brain2_enabled else self.body_in0 + BIN_HELD2

    @property
    def body_out0(self) -> int:
        """몸 2.0 블록의 첫 출력 번호(확장 출력 바로 뒤)."""
        return N_ACTIONS + N_STAGE_OUT + N_EXT_OUT

    @property
    def grid_w(self) -> int:
        return int(round(self.world_w / self.cell))

    @property
    def grid_h(self) -> int:
        return int(round(self.world_h / self.cell))

    @property
    def food_slots(self) -> int:
        return self.food_cap + self.max_agents + self.tool_stone_n + self.tool_stick_n    # 도구 칸은 상한 밖이라 자리를 따로 더한다(기본 0 + 0이라 옛 크기 그대로)

    def validate(self) -> None:
        gw, gh = self.grid_w, self.grid_h
        if abs(gw * self.cell - self.world_w) > 1e-9 or abs(gh * self.cell - self.world_h) > 1e-9:
            raise ValueError("world_w, world_h는 cell의 배수여야 한다")
        reach = int(math.ceil(self.vision_range / self.cell))
        if 2 * reach + 1 > min(gw, gh):
            raise ValueError("세계가 시야 범위에 비해 너무 작다")
        if self.cell < 2 * self.agent_radius or self.cell < self.agent_radius + self.food_radius:
            raise ValueError("cell은 개체 지름 이상이어야 한다")
        if self.v_max > self.agent_radius:
            raise ValueError("v_max는 개체 반지름 이하여야 한다(터널링 방지)")
        if not (1 <= self.h_min <= self.h_init <= self.h_max):
            raise ValueError("h_min <= h_init <= h_max 여야 한다")
        if self.init_agents > self.max_agents:
            raise ValueError("init_agents > max_agents")
        if self.birth_bud_steps < 0 or (self.birth_bud_steps > 0 and not self.birth_patch):
            raise ValueError("birth_bud_steps는 0 이상이고, 0보다 크면 birth_patch가 켜져 있어야 한다")
        if self.birth_patch and (self.n_patches <= 0 or self.birth_scatter > 0.0):
            raise ValueError("birth_patch는 먹이 자리(n_patches > 0)가 있어야 하고 birth_scatter와 함께 쓰지 않는다")
        if self.mut_model not in (0, 1):
            raise ValueError("mut_model은 0(옛 식) 또는 1(새 식)이어야 한다")
        if not (0.0 <= self.mut_rate <= 1.0) or not (0.0 <= self.mut_hot_frac <= 1.0) or not (0.0 <= self.mut_lof_bias <= 1.0):
            raise ValueError("mut_rate · mut_hot_frac · mut_lof_bias는 0 ~ 1이어야 한다")
        if self.mut_model == 1 and self.mut_rate <= 0.0:
            raise ValueError("mut_model = 1이면 mut_rate는 0보다 커야 한다(옛 유전체 변이의 크기가 σ ÷ sqrt(2 · mut_rate)다)")
        for name in ("mut_size", "mut_hot_mult", "mut_base_m", "mut_base_f", "mut_age_slope", "mut_age_slope_f"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if not (0.0 <= self.birth_patch_p <= 1.0) or (self.birth_patch_p < 1.0 and not self.birth_patch):
            raise ValueError("birth_patch_p는 0과 1 사이이고, 1보다 작으면 birth_patch가 켜져 있어야 한다")
        if not (0.0 < self.child_frac < 1.0) or self.birth_cost < 0 or self.e_repro <= 0:
            raise ValueError("child_frac은 0과 1 사이, birth_cost는 0 이상, e_repro는 양수여야 한다")
        for name in ("basal_cost", "brain_cost", "synapse_cost", "brain_activity_cost", "thrust_cost",
                     "turn_cost", "food_inflow", "food_energy", "e_start", "vision_noise",
                     "energy_sense_noise", "birth_scatter"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if not (1 <= self.winter_len < self.season_period):
            raise ValueError("winter_len은 1 이상 season_period 미만이어야 한다")
        if not (0.0 <= self.winter_mult <= 1.0) or self.winter_basal_mult < 1.0:
            raise ValueError("winter_mult는 0~1, winter_basal_mult는 1 이상이어야 한다")
        if self.autumn_len < 0:
            raise ValueError("autumn_len은 0 이상이어야 한다")
        if self.autumn_len > 0:
            if not self.season_enabled:
                raise ValueError("autumn_len은 겨울(season_enabled)이 켜져 있어야 쓸 수 있다")
            if self.autumn_len + self.winter_len >= self.season_period:
                raise ValueError("autumn_len + winter_len은 season_period 미만이어야 한다")
            if self.autumn_mult < 1.0:
                raise ValueError("autumn_mult는 1 이상이어야 한다")
            rest = (self.season_period - self.winter_len * self.winter_mult - self.autumn_len * self.autumn_mult) \
                / (self.season_period - self.winter_len - self.autumn_len)
            if rest < 0.0:
                raise ValueError("autumn_mult가 너무 커서 나머지 철의 풀 배수가 음수가 된다")
        if self.spoil_after < 0 or not (0.0 <= self.spoil_rate <= 1.0):
            raise ValueError("spoil_after는 0 이상, spoil_rate는 0~1이어야 한다")
        if not (0.0 <= self.spoil_min_frac < 1.0) or not (0.0 <= self.spoil_winter_mult <= 1.0):
            raise ValueError("spoil_min_frac는 0 이상 1 미만, spoil_winter_mult는 0~1이어야 한다")
        if self.back_cost_mult < 1.0:
            raise ValueError("back_cost_mult는 1 이상이어야 한다(환급 금지)")
        if self.carry_cost_mult < 1.0:
            raise ValueError("carry_cost_mult는 1 이상이어야 한다(들면 이동이 싸지면 안 된다)")
        if self.tool_enabled:
            if not self.carry_enabled:
                raise ValueError("tool_enabled는 carry_enabled(들기 장치)가 켜져 있어야 쓸 수 있다(도구는 들기 출력으로 쥔다)")
            if self.tool_stone_n < 0 or self.tool_stick_n < 0:
                raise ValueError("tool_stone_n · tool_stick_n은 0 이상이어야 한다")
            if self.tool_strike_mult < 1.0 or self.tool_stick_reach < 0.0:
                raise ValueError("tool_strike_mult는 1 이상, tool_stick_reach는 0 이상이어야 한다(도구가 피해 · 닿음을 줄이면 안 된다)")
            if not (0.0 <= self.tool_load <= 1.0):
                raise ValueError("tool_load는 0 ~ 1이어야 한다")
            if 2.0 * self.agent_radius + 0.5 + self.tool_stick_reach > self.cell:
                raise ValueError("막대기로 닿는 거리(2 · agent_radius + 0.5 + tool_stick_reach)가 cell을 넘으면 이웃 격자(3 × 3칸)가 놓친다")
        if self.hand2_enabled:
            if not self.carry_enabled:
                raise ValueError("hand2_enabled는 carry_enabled(들기 장치)가 켜져 있어야 쓸 수 있다")
            if not self.body_enabled:
                raise ValueError("hand2_enabled는 body_enabled가 켜져 있어야 쓸 수 있다(쥐기 명령 · 감각이 몸 블록의 빈칸 BOUT_SPARE · BIN_HELD2다)")
            if self.hum_nutri and not self.brain2_enabled:
                raise ValueError("hand2_enabled와 hum_nutri는 뇌 2.0 없이는 함께 못 쓴다(둘째 손 감각 칸 BIN_HELD2 = 47을 영양 모자람이 쓴다 — 뇌 2.0이면 뇌 블록 빈칸을 쓴다)")
            if self.brain2_enabled and self.pile_enabled:
                raise ValueError("뇌 2.0에서 hand2_enabled는 pile_enabled와 함께 못 쓴다(둘째 손 쥐기가 쌓기 통로 CH_DEPOSIT를 빌려 쓴다 — 더미를 쌓을 출력이 없다)")
        if self.throw_enabled:
            if not self.tool_enabled:
                raise ValueError("throw_enabled는 tool_enabled(도구)가 켜져 있어야 쓸 수 있다")
            if self.throw_range <= 0.0:
                raise ValueError("throw_range는 0보다 커야 한다")
            if not (0.0 <= self.throw_hit_far <= self.throw_hit_near <= 1.0):
                raise ValueError("throw_hit_near · throw_hit_far는 0 ≤ far ≤ near ≤ 1이어야 한다(멀수록 덜 맞는다)")
        if self.meat_spoil_mult < 1.0 or self.spoil_rate * self.meat_spoil_mult > 1.0:
            raise ValueError("meat_spoil_mult는 1 이상이고 spoil_rate * meat_spoil_mult는 1 이하여야 한다(에너지가 음수가 되지 않게)")
        for name in ("stats_every", "frame_every", "frames_per_segment", "frame_ring_segments",
                     "ckpt_every", "ckpt_keep_last", "patch_life", "event_segment_steps", "max_age"):
            if getattr(self, name) < 1:
                raise ValueError(f"{name}은 1 이상이어야 한다")
        if self.vision_sectors < 1 or self.vision_sectors > 32:
            raise ValueError("vision_sectors는 1~32여야 한다")
        if self.vision_fovea < 0.0 or self.body_face_ecc < 0.0:
            raise ValueError("vision_fovea와 body_face_ecc는 0 이상이어야 한다(0 = 꺼짐)")
        if self.vision_fov <= 0.0 or self.vision_fov > 3.75:
            # 사람의 가로 시야는 200 ~ 214도(3.49 ~ 3.74 rad)라 거기까지 연다. pi를 넘으면 등 뒤(±180도)에 걸친 물체의
            # 반대쪽 끝자락을 놓치는데, 그러려면 몸 폭 반각이 pi - fov/2(214도에서 73도)를 넘어야 해서 거의 겹친 개체뿐이다.
            raise ValueError("vision_fov는 0 초과 3.75 이하여야 한다(사람 가로 시야 214도까지 · 그보다 넓으면 등 뒤에 걸친 물체를 놓친다)")
        if self.n_spare_in < N_STAGE_IN or self.n_spare_out < N_STAGE_OUT:
            raise ValueError(f"n_spare_in은 {N_STAGE_IN} 이상, n_spare_out은 {N_STAGE_OUT} 이상이어야 한다")
        if self.needs_ext and (self.n_spare_in < N_STAGE_IN + N_EXT_IN or self.n_spare_out < N_STAGE_OUT + N_EXT_OUT):
            raise ValueError("혹독한 세계·암수 장치는 확장 크기가 필요하다: preset=ext")
        if self.field_cap and not self.ext_size:
            raise ValueError("들판 계수기는 확장 크기 세계에서만 쓴다(계수기 칸이 모자란다)")
        if self.max_animals < 1 or not (0 <= self.n_prey <= self.max_animals):
            raise ValueError("max_animals는 1 이상, n_prey는 0 이상 max_animals 이하여야 한다")
        for name in ("prey_regen", "prey_rest", "prey_strike"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if not (0.0 <= self.prey_bite <= 1.0):
            raise ValueError("prey_bite는 0 이상 1 이하여야 한다")
        for name in ("prey_hp", "prey_radius", "prey_graze_r"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name}은 0보다 커야 한다")
        for name in ("prey_sat_n", "prey_meat", "prey_life", "prey_stay"):
            if getattr(self, name) < 1:
                raise ValueError(f"{name}은 1 이상이어야 한다")
        if not (0.0 <= self.prey_inflow_frac < 1.0):
            raise ValueError("prey_inflow_frac는 0 이상 1 미만이어야 한다")
        if not (0.0 < self.prey_graze_speed <= 1.0) or not (0.0 < self.prey_travel_speed <= 1.0):
            raise ValueError("prey_graze_speed, prey_travel_speed는 0보다 크고 1 이하여야 한다(v_max 배수)")
        if not (0.0 <= self.prey_wander_turn < math.pi / 2):
            raise ValueError("prey_wander_turn은 0 이상 pi/2 미만이어야 한다(맴도는 자리에 가두기가 pi/2 아래에서만 보장된다)")
        if self.sync_prey_enabled and not (self.social_enabled and self.prey_enabled):
            raise ValueError("sync_prey_enabled는 사회(social_enabled)와 사냥감(prey_enabled)이 켜져 있어야 쓸 수 있다")
        if self.sig_hand_enabled and not self.social_enabled:
            raise ValueError("sig_hand_enabled는 사회(social_enabled)가 켜져 있어야 쓸 수 있다")
        if self.sync_channel not in (0, 1) or self.sync_shape not in SYNC_SHAPES:
            raise ValueError(f"sync_channel은 0 또는 1, sync_shape는 {sorted(SYNC_SHAPES)} 가운데 하나여야 한다")
        if self.sync_range <= 0.0 or self.sync_bite < 0.0 or not (0.0 <= self.sync_floor <= 1.0):
            raise ValueError("sync_range는 0보다 크고 sync_bite는 0 이상, sync_floor는 0 이상 1 이하여야 한다")
        if self.predator_enabled and self.passive:
            raise ValueError("predator_enabled는 대조 실행(passive)에서 쓸 수 없다(일정과 포식이 겹쳐 죽는다)")
        if self.prey_breed and not self.prey_enabled:
            raise ValueError("prey_breed는 사냥감(prey_enabled)이 켜져 있어야 쓸 수 있다")
        for name in ("prey_breed_init", "prey_breed_max", "pred_solo_n", "pred_solo_max", "pred_pack_n", "pred_pack_max",
                     "pred_solo_chase", "pred_pack_chase", "pred_eat", "pred_retreat", "pred_giveup"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}는 0 이상이어야 한다")
        for name in ("prey_breed_e0", "prey_breed_split", "prey_breed_full", "prey_breed_reach", "pred_solo_speed",
                     "pred_pack_speed", "pred_solo_hp", "pred_pack_hp", "pred_vision", "pred_radius", "pred_e0",
                     "pred_split", "pred_full", "pred_wander_speed"):
            if not getattr(self, name) > 0.0:
                raise ValueError(f"{name}는 0보다 커야 한다")
        for name in ("prey_grass", "prey_grass_bite", "prey_breed_basal", "prey_breed_seek", "prey_breed_flee", "pred_ambush_r", "pred_pack_r",
                     "pred_share_r", "pred_basal", "pred_strike", "pred_regen"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}는 0 이상이어야 한다")
        if self.pred_throw_release not in (0, 1, 2):
            raise ValueError("pred_throw_release는 0 · 1 · 2 가운데 하나다")
        if not (0.0 <= self.pred_mob_p < 1.0):
            raise ValueError("pred_mob_p는 0 이상 1 미만이어야 한다")
        if not (0.0 < self.pred_eff <= 1.0):
            raise ValueError("pred_eff는 0보다 크고 1 이하여야 한다")
        if not (0.0 <= self.pred_immig_p <= 1.0):
            raise ValueError("pred_immig_p는 0 이상 1 이하여야 한다")
        if self.pred_grab < 1 or self.pred_meat < 1 or self.pred_life < 1:
            raise ValueError("pred_grab, pred_meat, pred_life는 1 이상이어야 한다")
        if self.pred_solo_speed > 1.5 or self.pred_pack_speed > 1.5 or self.pred_wander_speed > 1.5:
            raise ValueError("포식자 속도는 v_max의 1.5배 이하여야 한다")
        if self.huddle_enabled and not self.season_enabled:
            raise ValueError("huddle_enabled는 겨울(season_enabled)이 켜져 있어야 쓸 수 있다")
        if not (0.0 <= self.huddle_cap < 1.0) or self.huddle_exp < 0.0:
            raise ValueError("huddle_cap는 0 이상 1 미만, huddle_exp는 0 이상이어야 한다")
        for name in ("taste_act_sc", "taste_act_jaw", "taste_act_nolike"):
            if not 0.0 <= getattr(self, name) <= 1.0:
                raise ValueError(f"{name}은 0 ~ 1이어야 한다")
        if self.taste_act_sc > 0 and not (self.taste_enabled and self.brain2_sc_food):
            raise ValueError("taste_act_sc는 taste_enabled · brain2_sc_food가 켜져 있어야 한다")
        if self.taste_act_jaw > 0 and not (self.taste_enabled and self.body_enabled and self.body_jaw and self.body_muscle):
            raise ValueError("taste_act_jaw는 taste_enabled · body_enabled · body_jaw · body_muscle이 켜져 있어야 한다")
        if self.taste_enabled and self.n_spare_in < N_STAGE_IN + N_EXT_IN + N_TASTE_IN:
            raise ValueError("맛 기억 장치는 맛 블록 크기가 필요하다: preset=taste")
        if self.taste_enabled and self.vision_sectors != N_TASTE_VIS:
            raise ValueError(f"맛 기억 장치는 vision_sectors가 {N_TASTE_VIS}이어야 한다(맛 블록의 물든 시야 칸 수가 고정이다)")
        for name in ("taste_rate", "taste_decay", "taste_inherit"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0과 1 사이여야 한다")
        if self.taste_gene_enabled and not self.taste_enabled:
            raise ValueError("taste_gene_enabled는 맛 기억(taste_enabled)이 켜져 있어야 쓸 수 있다: preset=taste")
        if self.taste_gene_sigma < 0 or self.taste_cost < 0:
            raise ValueError("taste_gene_sigma와 taste_cost는 0 이상이어야 한다")
        if self.soc_taste_enabled and not self.taste_enabled:
            raise ValueError("soc_taste_enabled는 맛 기억(taste_enabled)이 켜져 있어야 쓸 수 있다: preset=taste")
        if self.soc_taste_mode not in SOC_MODES:
            raise ValueError(f"soc_taste_mode는 {sorted(SOC_MODES)} 중 하나여야 한다: {self.soc_taste_mode!r}")
        if not (0.0 <= self.soc_rate <= 1.0):
            raise ValueError("soc_rate는 0과 1 사이여야 한다")
        if self.soc_cost < 0 or self.soc_gene_sigma < 0:
            raise ValueError("soc_cost와 soc_gene_sigma는 0 이상이어야 한다")
        if not (0.0 < self.soc_radius <= self.cell):
            raise ValueError("soc_radius는 0보다 크고 cell 이하여야 한다(이웃 격자 한 칸 안)")
        if self.juv_steps < 1:
            raise ValueError("juv_steps는 1 이상이어야 한다")
        for name in ("juv_eat_floor", "juv_move_floor", "juv_know_theta"):
            if not (0.0 < getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0보다 크고 1 이하여야 한다")
        if not (0.0 <= self.juv_follow <= 1.0):
            raise ValueError("juv_follow는 0과 1 사이여야 한다")
        if self.juv_follow > 0.0 and not self.juv_enabled:
            raise ValueError("juv_follow는 미숙기(juv_enabled)가 켜져 있어야 쓸 수 있다")
        if self.juv_follow_r <= 0.0:
            raise ValueError("juv_follow_r는 0보다 커야 한다")
        if self.juv_poison_mult < 1.0:
            raise ValueError("juv_poison_mult는 1 이상이어야 한다(1 미만이면 독이 에너지를 만든다)")
        if not (0.0 <= self.teach_gain <= 1.0):
            raise ValueError("teach_gain은 0과 1 사이여야 한다")
        for name in ("teach_cost", "teach_gene_sigma", "feed_rate", "feed_gene_sigma"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if self.teach_mode not in TEACH_MODES:
            raise ValueError(f"teach_mode는 {sorted(TEACH_MODES)} 중 하나여야 한다: {self.teach_mode!r}")
        if self.teach_cost_when not in TEACH_WHENS:
            raise ValueError(f"teach_cost_when은 {sorted(TEACH_WHENS)} 중 하나여야 한다: {self.teach_cost_when!r}")
        if self.teach_enabled:
            if not self.juv_enabled:
                raise ValueError("teach_enabled는 미숙기(juv_enabled)가 켜져 있어야 쓸 수 있다")
            if not self.soc_taste_enabled:
                raise ValueError("teach_enabled는 보고 배우기(soc_taste_enabled)가 켜져 있어야 쓸 수 있다")
            if self.soc_taste_mode != "outcome":
                raise ValueError("teach_enabled는 soc_taste_mode가 outcome이어야 쓸 수 있다(what·blind·inert면 뜻이 없다)")
            if not self.food_kinds_enabled:
                raise ValueError("teach_enabled는 먹이 종류(food_kinds_enabled)가 켜져 있어야 쓸 수 있다: preset=kinds")
        if self.feed_enabled and not self.juv_enabled:
            raise ValueError("feed_enabled는 미숙기(juv_enabled)가 켜져 있어야 쓸 수 있다")
        self._validate_pile()
        self._validate_bush()
        self._validate_norm()
        self._validate_body()
        self._validate_brain2()
        for name in ("give_loss", "deposit_loss", "path_bonus", "fert_frac", "sleep_basal", "trace_decay",
                     "hormone_rate_hunger", "hormone_rate_stress", "hormone_rate_dopamine",
                     "hormone_rate_boredom", "reward_baseline_rate", "proto_lr", "sleep_forget",
                     "trail_decay", "soil_decay", "hebb_decay", "perturb_sigma"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0과 1 사이여야 한다")
        if self.eta_max <= 0 or self.sleep_recover <= 0:
            raise ValueError("eta_max와 sleep_recover는 0보다 커야 한다")
        if not (0.0 <= self.attack_gain <= 1.0):
            raise ValueError("attack_gain은 0과 1 사이여야 한다(1을 넘으면 에너지가 생긴다)")
        if self.kind_flip_period < 1:
            raise ValueError("kind_flip_period는 1 이상이어야 한다")
        if self.kind_step0 < 0 or self.kind_seed < -1:
            raise ValueError("kind_step0은 0 이상, kind_seed는 -1 이상이어야 한다")
        if not (0.0 <= self.kind_ratio <= 1.0):
            raise ValueError("kind_ratio는 0과 1 사이여야 한다")
        for name in ("soil_use", "link_cap", "give_min_energy", "alpha_init", "attack_damage", "attack_cost", "poison"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if not 0.0 <= self.eta_gene_floor <= self.eta_max:
            raise ValueError("eta_gene_floor는 0 이상 eta_max 이하여야 한다")
        if not 0.0 <= self.learn_off_frac <= 1.0:
            raise ValueError("learn_off_frac은 0 ~ 1이다")
        for name in ("eta_init", "eta_max", "plast_cost", "signal_cost", "give_rate", "deposit_rate",
                     "wear_rate", "trail_decay", "soil_decay", "hebb_decay", "fatigue_rate", "sleep_recover"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if self.n_proto < 2 or self.hear_range <= 0 or self.trail_sat <= 0 or self.soil_ref <= 0:
            raise ValueError("n_proto는 2 이상, hear_range·trail_sat·soil_ref는 양수여야 한다")
        if 2 * int(math.ceil(self.hear_range / self.cell)) + 1 > min(gw, gh):
            raise ValueError("세계가 듣는 범위에 비해 너무 작다")

    def _validate_pile(self) -> None:
        """더미 설정 검사(값 범위는 장치가 꺼져 있어도 본다 — 기본값이 아닌 값이 조용히 들어가지 않게)."""
        if self.pile_arm not in ("pile", "scatter", "move"):
            raise ValueError(f"pile_arm은 pile · scatter · move 중 하나여야 한다: {self.pile_arm!r}")
        for name in ("pile_loss", "pile_decay", "pile_min_frac"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0과 1 사이여야 한다")
        if self.pile_rate < 0:
            raise ValueError("pile_rate는 0 이상이어야 한다")
        if self.pile_enabled and self.n_out <= ACT_DEPOSIT:
            raise ValueError("pile_enabled는 쌓기 출력(ACT_DEPOSIT)이 있는 크기가 필요하다")

    def _validate_bush(self) -> None:
        """덤불 설정 검사(값 범위는 장치가 꺼져 있어도 본다)."""
        if self.bush_arm not in ("bush", "scatter"):
            raise ValueError(f"bush_arm은 bush · scatter 중 하나여야 한다: {self.bush_arm!r}")
        if self.bush_n < 0:
            raise ValueError("bush_n은 0 이상이어야 한다")
        for name in ("bush_regrow", "bush_cap", "bush_reach", "bush_bite"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if self.bush_tenure_steps < 0:
            raise ValueError("bush_tenure_steps는 0 이상이어야 한다")
        if not (0.0 <= self.bush_tenure_lo <= 1.0):
            raise ValueError("bush_tenure_lo는 0과 1 사이여야 한다")
        if self.bush_commons_knee < 0.0:
            raise ValueError("bush_commons_knee는 0 이상이어야 한다")
        if not (0.0 <= self.bush_commons_lo <= 1.0):
            raise ValueError("bush_commons_lo는 0과 1 사이여야 한다")
        if self.bush_pick < 0.0:
            raise ValueError("bush_pick은 0 이상이어야 한다")
        if self.bush_pick > 0.0 and (self.bush_single or self.bush_twokey_steps > 0):
            raise ValueError("bush_pick은 bush_single · bush_twokey_steps와 함께 쓸 수 없다")
        if self.bush_tenure_steps > 0 and not self.bush_single:
            raise ValueError("bush_tenure_steps는 bush_single이 켜져 있어야 쓸 수 있다")
        if self.bush_rotate < 0:
            raise ValueError("bush_rotate는 0 이상이어야 한다")
        if self.bush_twokey_steps < 0:
            raise ValueError("bush_twokey_steps는 0 이상이어야 한다")
        if self.bush_twokey_steps > 0 and self.bush_tenure_steps > 0:
            raise ValueError("bush_twokey_steps는 자리값(bush_tenure_steps)과 함께 쓸 수 없다(주인 규칙을 안 쓴다)")
        if self.bush_rotate > 0 and not (1 <= self.bush_rotate_open <= self.bush_n):
            raise ValueError("bush_rotate를 켜면 bush_rotate_open은 1 이상 bush_n 이하여야 한다")
        if not (0.0 < self.bush_twokey_first < 1.0):
            raise ValueError("bush_twokey_first는 0과 1 사이(양 끝 제외)여야 한다")
        if self.bush_twokey_open:
            if self.bush_twokey_steps <= 0:
                raise ValueError("bush_twokey_open은 두 열쇠(bush_twokey_steps > 0)와 함께만 쓴다")
            if self.n_out <= ACT_CARRY:
                raise ValueError("bush_twokey_open은 쥐기 출력(ACT_CARRY)이 있는 크기가 필요하다")
            if self.carry_enabled:
                raise ValueError("bush_twokey_open은 carry_enabled와 같이 못 쓴다(쥐기 출력이 물건도 든다)")
        elif self.bush_twokey_first != 0.5:
            raise ValueError("bush_twokey_first는 bush_twokey_open이 켜져 있을 때만 바꿀 수 있다")
        if self.bush_regions < 0:
            raise ValueError("bush_regions는 0 이상이어야 한다")
        if self.bush_regions > 0:
            if not self.bush_enabled:
                raise ValueError("bush_regions는 덤불(bush_enabled)이 켜져 있어야 쓸 수 있다")
            if self.bush_region_r <= 0.0:
                raise ValueError("bush_region_r은 0보다 커야 한다")
            cols = int(math.ceil(math.sqrt(self.bush_regions)))
            rows = (self.bush_regions + cols - 1) // cols
            gap = min(self.world_w / cols if cols > 1 else math.inf, self.world_h / rows if rows > 1 else math.inf) - 2.0 * self.bush_region_r
            if gap <= max(self.vision_range, self.hear_range):
                raise ValueError(f"지역 가장자리 사이({gap:.1f})가 시야 · 듣기 거리보다 가깝다: bush_regions를 줄이거나 bush_region_r을 줄인다")
        self._validate_sex()
        self._validate_human()
        self._validate_herb()
        self._validate_human_horm()
        if self.egg_steps < 0:
            raise ValueError("egg_steps는 0 이상이어야 한다")
        if self.egg_steps > 0 and not (self.conflict_enabled and self.body_enabled and self.body_sig and self.body_face):
            raise ValueError("egg_steps를 켜려면 conflict_enabled(알은 치기 출력으로 먹는다) · body_enabled · body_sig · body_face(알이 보이는 꼴)가 켜져 있어야 한다")

    def _validate_herb(self) -> None:
        if not (0.0 <= self.herb_rate <= 1.0) or not (0.0 <= self.herb_effect <= 1.0) or not (0.0 <= self.herb_bitter <= 1.0):
            raise ValueError("herb_rate · herb_effect · herb_bitter는 0과 1 사이여야 한다")
        if self.herb_cap < 0 or self.herb_energy < 0.0 or self.herb_harm < 0.0:
            raise ValueError("herb_cap · herb_energy · herb_harm은 0 이상이어야 한다")

    def _validate_human(self) -> None:
        """인간 재료 설정 검사(뼈대). 뒤 장치는 이 안에 제 검사를 덧붙인다."""
        for name in ("hum_test_met", "hum_test_spd", "hum_test_frc", "hum_test_brn"):
            if not (getattr(self, name) > 0.0):
                raise ValueError(f"{name}은 0보다 커야 한다")
        self._validate_human_body()
        self._validate_human_repro()
        self._validate_human_env()
        self._validate_human_world()

    def _validate_human_repro(self) -> None:
        """인간 재료 번식 묶음 검사."""
        for name in ("hum_gest_y", "hum_walk_y", "hum_carry_y", "hum_wean_y", "hum_dry_y", "hum_milk_switch_y", "hum_inbreed_age_y",
                     "hum_rmr_brain", "hum_infant_spd", "hum_touch_r"):
            if not (getattr(self, name) > 0.0):
                raise ValueError(f"{name}은 0보다 커야 한다")
        for name in ("hum_tri1", "hum_tri2", "hum_tri3", "hum_preg_loss", "hum_preg_slow", "hum_miscarry", "hum_miscarry_hit", "hum_preg_starve",
                     "hum_infant_load", "hum_drop_wound", "hum_lact_prl", "hum_milk", "hum_milk2", "hum_milk_loss", "hum_lact_amen", "hum_inbreed_k"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if not (0.0 <= self.hum_birth_gift < 1.0):
            raise ValueError("hum_birth_gift는 0 이상 1 미만이어야 한다")
        if not (0.0 < self.hum_fecund <= 1.0):
            raise ValueError("hum_fecund는 0 초과 1 이하여야 한다")
        if not (0.0 <= self.hum_birth_death <= 1.0):
            raise ValueError("hum_birth_death는 0 이상 1 이하여야 한다")
        if self.hum_birth_death > 0.0 and not self.hum_preg:
            raise ValueError("hum_birth_death는 hum_preg(임신 — 출산이 있어야 한다)가 켜져 있어야 쓸 수 있다")
        if self.hum_fecund_gene and not (self.brain2_enabled and self.human_enabled and self.hum_fecund < 1.0):
            raise ValueError("hum_fecund_gene은 brain2_enabled · human_enabled가 켜지고 hum_fecund < 1일 때만 쓸 수 있다(유전자는 뇌 2.0 유전자 줄에 실린다)")
        for name in ("hum_preg_loss", "hum_preg_slow", "hum_miscarry", "hum_milk_loss", "hum_lact_amen", "hum_infant_spd"):
            if getattr(self, name) > 1.0:
                raise ValueError(f"{name}은 1 이하여야 한다")
        if self.hum_carry_infant and not self.carry_enabled:
            raise ValueError("hum_carry_infant는 carry_enabled(들기 장치)가 켜져 있어야 쓸 수 있다")
        if self.hum_inbreed and not self.sex_enabled:
            raise ValueError("hum_inbreed는 sex_enabled(유성생식 — 아비가 있어야 근친이 생긴다)가 켜져 있어야 쓸 수 있다")
        if self.hum_inbreed and self.hum_inbreed_k >= 1.0:
            raise ValueError("hum_inbreed_k는 1보다 작아야 한다(사망 위험 −ln(1 − k × F ÷ 0.0625))")

    def _validate_human_horm(self) -> None:
        """인간 재료 — 호르몬 설정 검사(hum-horm)."""
        for name in ("hum_puberty_y", "hum_T_tau_y", "hum_prl_tau_y", "hum_cry_y", "hum_reflex_y", "hum_wean_y", "hum_smell_r",
                     "hum_smell_tol", "hum_kin_ref"):
            if not (getattr(self, name) > 0.0):
                raise ValueError(f"{name}은 0보다 커야 한다")
        for name in ("hum_T_pre", "hum_T_male", "hum_T_female", "hum_T_win", "hum_T_infant", "hum_T_sick", "hum_T_cort",
                     "hum_oxt_birth", "hum_oxt_suck", "hum_oxt_infant", "hum_prl_up", "hum_prl_birth", "hum_care_reward",
                     "hum_cort_immune", "hum_cry_na", "hum_reflex_gain", "hum_orexin"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        for name in ("hum_T_male", "hum_T_female", "hum_T_pre", "hum_prl_birth", "hum_T_infant", "hum_T_sick", "hum_T_cort",
                     "hum_cort_immune"):
            if getattr(self, name) > 1.0:
                raise ValueError(f"{name}은 1 이하여야 한다")
        if not (0.0 < self.hum_cry_hunger <= 1.0):
            raise ValueError("hum_cry_hunger는 0 초과 1 이하여야 한다")
        if self.hum_cry_ch not in (0, 1):
            raise ValueError("hum_cry_ch는 0 또는 1이어야 한다")
        if self.hum_horm_enabled and not self.human_enabled:
            raise ValueError("hum_horm_enabled는 human_enabled가 켜져 있어야 쓸 수 있다")


    def _validate_human_env(self) -> None:
        """인간 재료 — 환경 설정 검사."""
        if not (0.0 <= self.hum_night_frac < 1.0):
            raise ValueError("hum_night_frac는 0 이상 1 미만이어야 한다")
        if not (0.0 < self.hum_night_vis <= 1.0):
            raise ValueError("hum_night_vis는 0보다 크고 1 이하여야 한다")
        for name in ("hum_circadian", "hum_T_season", "hum_T_night", "hum_T_lat", "hum_tnz", "hum_shiver", "hum_heat", "hum_contact_r",
                     "hum_hunger_weak", "hum_reservoir", "hum_fever", "hum_nut_death", "hum_env_inf_y", "hum_sick_inf_mult", "hum_sick_hunger"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if not (0.0 <= self.hum_heat_spd < 1.0):
            raise ValueError("hum_heat_spd는 0 이상 1 미만이어야 한다")
        for name in ("hum_beta", "hum_spoil_sick", "hum_sick_frc"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0과 1 사이여야 한다")
        for name in ("hum_imm_tau_y", "hum_sick_y", "hum_nutC_y", "hum_nutP_y", "hum_nut_ref", "hum_sick_inf_tau_y"):
            if not (getattr(self, name) > 0.0):
                raise ValueError(f"{name}은 0보다 커야 한다")
        if not (0.0 <= self.hum_sick_cfr < 1.0) or self.hum_sick_mult < 1.0:
            raise ValueError("hum_sick_cfr는 0 이상 1 미만, hum_sick_mult는 1 이상이어야 한다")
        if not (0.0 < self.hum_nut_frc <= 1.0) or not (0.0 < self.hum_nut_low <= 1.0):
            raise ValueError("hum_nut_frc · hum_nut_low는 0보다 크고 1 이하여야 한다")
        if self.hum_day and self.brain2_sleep_period <= 0.0:
            raise ValueError("hum_day는 brain2_sleep_period가 양수여야 한다(하루의 길이)")


    def _validate_human_world(self) -> None:
        """인간 재료 — 세계 설정 검사."""
        for name in ("hum_starve_y", "hum_repro_frac", "hum_start_frac", "hum_food_frac", "hum_birth_frac", "hum_game_ttk", "hum_patch_sigma", "hum_pred_r"):
            if not (getattr(self, name) > 0.0):
                raise ValueError(f"{name}은 0보다 커야 한다")
        if self.hum_rest_ref < 0.0 or self.hum_game_meals < 0.0 or self.hum_patch_uniform < 0.0 or not (0.0 <= self.hum_pred_p <= 1.0):
            raise ValueError("hum_rest_ref · hum_game_meals · hum_patch_uniform는 0 이상, hum_pred_p는 0과 1 사이여야 한다")
        if not (0.0 < self.hum_repro_frac < 1.0) or not (0.0 < self.hum_start_frac < 1.0) or not (0.0 <= self.hum_food_frac < 1.0):
            raise ValueError("hum_repro_frac · hum_start_frac는 0과 1 사이, hum_food_frac는 0 이상 1 미만이어야 한다")
        if self.hum_game_n < 1 or self.hum_pred_n < 1 or self.hum_patch_n < 0 or self.hum_patch_life < 1:
            raise ValueError("hum_game_n · hum_pred_n은 1 이상, hum_patch_n은 0 이상, hum_patch_life는 1 이상이어야 한다")
        if self.hum_biggame and self.human_enabled:
            if not self.prey_enabled:
                raise ValueError("hum_biggame은 사냥감(prey_enabled)이 켜져 있어야 쓸 수 있다")
            if self.hum_game_n > self.prey_sat_n:
                raise ValueError("hum_game_n은 prey_sat_n 이하여야 한다(한 스텝 피해가 prey_sat_n마리 몫에서 포화한다 — 그보다 많이 모여야 하면 쓰러뜨릴 수 없다)")
        if self.hum_pred_group and self.human_enabled and not self.predator_enabled:
            raise ValueError("hum_pred_group은 포식자(predator_enabled)가 켜져 있어야 쓸 수 있다")

    def _validate_human_body(self) -> None:
        """인간 재료 — 몸 설정 검사(hum-body)."""
        for name in ("hum_m0", "hum_adult_y", "hum_met_exp", "hum_brn_newborn", "hum_brn_peak_y", "hum_brn_peak", "hum_store_floor",
                     "hum_puberty_y", "hum_fert_decline_y", "hum_menopause_y", "hum_sen_start_y", "hum_sen_late_y", "hum_sen_floor",
                     "hum_sen_doubling_y", "hum_musc_lo", "hum_musc_tau_y", "hum_wound_heal_y"):
            if not (getattr(self, name) > 0.0):
                raise ValueError(f"{name}은 0보다 커야 한다")
        if not (0.0 < self.hum_m0 <= 1.0 and 0.0 < self.hum_store_floor <= 1.0 and 0.0 < self.hum_sen_floor <= 1.0):
            raise ValueError("hum_m0 · hum_store_floor · hum_sen_floor는 (0, 1]이어야 한다")
        if not (self.hum_brn_peak_y < self.hum_adult_y):
            raise ValueError("hum_brn_peak_y는 hum_adult_y보다 작아야 한다")
        if not (self.hum_puberty_y <= self.hum_fert_decline_y < self.hum_menopause_y):
            raise ValueError("번식 창은 hum_puberty_y <= hum_fert_decline_y < hum_menopause_y여야 한다")
        if self.hum_subfec_y < 0.0 or not (0.0 < self.hum_subfec_lo <= 1.0):
            raise ValueError("hum_subfec_y는 0 이상, hum_subfec_lo는 (0, 1]이어야 한다")
        if not (self.hum_sen_start_y < self.hum_sen_late_y):
            raise ValueError("hum_sen_start_y는 hum_sen_late_y보다 작아야 한다")
        for name in ("hum_sen_rate", "hum_sen_rate_late", "hum_sen_h0", "hum_musc_use", "hum_musc_T", "hum_musc_starve", "hum_musc_cost",
                     "hum_wound_gain", "hum_wound_spd", "hum_wound_met"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if not (0.0 < self.hum_walk_exp <= 1.0):
            raise ValueError("hum_walk_exp는 (0, 1]이어야 한다")
        if self.hum_musc_T_half <= 0.0:
            raise ValueError("hum_musc_T_half는 0보다 커야 한다")
        if self.hum_wound_spd > 1.0:
            raise ValueError("hum_wound_spd는 1 이하여야 한다(속도 · 힘이 음수가 되지 않게)")
        if self.hum_growth_store and not self.hum_growth:
            raise ValueError("hum_growth_store는 hum_growth가 켜져 있어야 쓸 수 있다")
        if self.hum_voice_size and not self.hum_growth:
            raise ValueError("hum_voice_size는 hum_growth가 켜져 있어야 쓸 수 있다")
        if self.hum_sick_size and not self.hum_growth:
            raise ValueError("hum_sick_size는 hum_growth가 켜져 있어야 쓸 수 있다")
        if self.hum_path_size and not self.hum_growth:
            raise ValueError("hum_path_size는 hum_growth가 켜져 있어야 쓸 수 있다")

    def _validate_sex(self) -> None:
        """유성생식 · 성선택 · 중립 표지 설정 검사."""
        if self.neutral_n < 0 or self.neutral_n > 4096:
            raise ValueError("neutral_n은 0 이상 4096 이하여야 한다")
        if self.neutral_sigma < 0.0 or self.sex_gene_sigma < 0.0 or self.sex_init_sigma < 0.0:
            raise ValueError("neutral_sigma · sex_gene_sigma · sex_init_sigma는 0 이상이어야 한다")
        if self.mate_choice not in (0, 1):
            raise ValueError("mate_choice는 0(균등 무작위) 또는 1(선호)이어야 한다")
        dep = [name for name in ("orn_enabled", "orn_condition", "contest_enabled") if getattr(self, name)] + (["mate_choice"] if self.mate_choice else []) + (["mate_consent"] if self.mate_consent else []) + (["mate_oxt"] if self.mate_oxt else []) + [name for name in ("mate_touch", "mate_choice_sc") if getattr(self, name)]
        if dep and not self.sex_enabled:
            raise ValueError(f"{dep[0]}는 sex_enabled가 켜져 있어야 쓸 수 있다")
        if self.orn_condition and not self.orn_enabled:
            raise ValueError("orn_condition은 orn_enabled가 켜져 있어야 쓸 수 있다")
        if self.contest_enabled and not self.conflict_enabled:
            raise ValueError("contest_enabled는 개체끼리 공격(conflict_enabled)이 켜져 있어야 쓸 수 있다(수컷 -> 수컷 맞음만 적는다)")
        if self.sex_enabled:
            if not self.repro_brain_controlled:
                raise ValueError("sex_enabled는 repro_brain_controlled가 필요하다")
            if self.passive:
                raise ValueError("sex_enabled는 대조 실행(passive)에서 쓸 수 없다(출생을 부모 혼자 다시 일으키는 일정이라 짝짓기와 맞지 않는다)")
            if self.mate_range <= 0.0 or self.mate_n < 1 or self.mate_n > 16:
                raise ValueError("mate_range는 0보다 크고 mate_n은 1 이상 16 이하여야 한다")
            reach = int(math.ceil(self.mate_range / self.cell)) + 1
            if 2 * reach + 1 > min(self.grid_w, self.grid_h):
                raise ValueError("세계가 mate_range에 비해 너무 작다")
            if self.male_cost < 0.0 or self.male_min_energy < 0.0 or self.cross_rate < 0.0 or self.cross_rate > 1.0:
                raise ValueError("male_cost · male_min_energy는 0 이상, cross_rate는 0~1이어야 한다")
            if self.orn_cost < 0.0 or self.orn_ref <= 0.0 or self.contest_lockout < 0 or self.voice_halflife <= 0.0:
                raise ValueError("orn_cost >= 0, orn_ref > 0, contest_lockout >= 0, voice_halflife > 0이어야 한다")

    def _validate_norm(self) -> None:
        """규범의 씨앗 설정 검사. 의존 키는 기본값이 아닐 때만 요구한다(기본값은 늘 있으므로 옛 설정이 통과하게)."""
        if not (0.0 <= self.norm_pun_return <= self.attack_gain):
            raise ValueError("norm_pun_return은 0과 attack_gain 사이여야 한다(넘으면 벌이 평소 공격보다 많이 얻는다)")
        for name in ("norm_inhibit", "norm_mem_rate", "norm_mem_obs", "norm_mem_inherit", "norm_impulse",
                     "norm_mark_noise", "norm_mix_frac"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0과 1 사이여야 한다")
        if self.norm_inhibit >= 1.0:
            # mem = 1(맞은 직후)이면 가로채기 피해·얻는 몫이 0이 되어 비용만 내고 0 피해로 표시가 붙는다
            raise ValueError("norm_inhibit은 1보다 작아야 한다")
        for name in ("norm_mark_tau", "norm_mem_tau", "norm_impulse_len"):
            if getattr(self, name) < 1:
                raise ValueError(f"{name}은 1 이상이어야 한다")
        if self.norm_mix_period < 0:
            raise ValueError("norm_mix_period는 0 이상이어야 한다")
        for name, table in (("norm_mode", NORM_MODES), ("norm_mark_src", NORM_SRCS), ("norm_aim", NORM_AIMS),
                            ("norm_mem_obs_mode", NORM_OBS_MODES), ("fight_rule", FIGHT_RULES),
                            ("norm_coal_on", NORM_COAL_ONS)):
            if getattr(self, name) not in table:
                raise ValueError(f"{name}은 {sorted(table)} 중 하나여야 한다: {getattr(self, name)!r}")
        if self.norm_mem_inherit > 0.0:
            # 부모의 가르침 연결과 함께 구현한다. 그때까지 설정이 조용히 무동작하지 않게 막는다
            raise ValueError("norm_mem_inherit > 0은 아직 구현 전이다(규범 계획 과제 19)")
        if self.norm_measure and not self.conflict_enabled:
            raise ValueError("norm_measure는 공격(conflict_enabled)이 켜져 있어야 쓸 수 있다")
        if self.fight_extra < 0.0:
            raise ValueError("fight_extra는 0 이상이어야 한다(음수면 맞공격에서 에너지가 생긴다)")
        if self.fight_extra > 0.0 and not self.conflict_enabled:
            raise ValueError("fight_extra는 공격(conflict_enabled)이 켜져 있어야 쓸 수 있다")
        if self.fight_rule == "hawk" and self.fight_extra <= 0.0:
            raise ValueError("fight_rule=hawk는 fight_extra > 0과 함께 써야 한다(0이면 조용히 무동작)")
        if self.norm_impulse > 0.0 and not self.conflict_enabled:
            raise ValueError("norm_impulse는 공격(conflict_enabled)이 켜져 있어야 쓸 수 있다")
        if self.norm_enabled:
            if not self.conflict_enabled:
                raise ValueError("norm_enabled는 공격(conflict_enabled)이 켜져 있어야 쓸 수 있다")
            if not self.social_enabled:
                raise ValueError("norm_enabled는 사회(social_enabled)가 켜져 있어야 쓸 수 있다")
            if self.n_in < self.norm_in0 + N_NORM_IN:
                raise ValueError("norm_enabled는 규범 블록 크기가 필요하다: preset=norm_size")
            if self.vision_sectors != N_NORM_VIS:
                raise ValueError(f"norm_enabled는 vision_sectors가 {N_NORM_VIS}이어야 한다(표시 시야 칸 수가 고정이다)")
        else:
            for name, off in (("norm_mode", "full"), ("norm_mark_src", "take"), ("norm_mem_obs_mode", "outcome")):
                if getattr(self, name) != off:
                    raise ValueError(f"{name}={getattr(self, name)}은 norm_enabled가 켜져 있어야 쓸 수 있다")
            if self.norm_mark_noise > 0.0:
                raise ValueError("norm_mark_noise는 norm_enabled가 켜져 있어야 쓸 수 있다")
            if self.norm_block_tag >= 0 or self.norm_block3_tag >= 0:
                raise ValueError("norm_block_tag·norm_block3_tag는 norm_enabled가 켜져 있어야 쓸 수 있다")
            if self.norm_loot_steps > 0:
                raise ValueError("norm_loot_steps는 norm_enabled가 켜져 있어야 쓸 수 있다")
            if self.norm_coal_steps > 0:
                raise ValueError("norm_coal_steps는 norm_enabled가 켜져 있어야 쓸 수 있다")
        if self.norm_loot_steps < 0:
            raise ValueError("norm_loot_steps는 0 이상이어야 한다")
        if self.norm_coal_steps < 0:
            raise ValueError("norm_coal_steps는 0 이상이어야 한다")
        if self.aim_mode not in ("off", "measure", "on"):
            raise ValueError("aim_mode는 off · measure · on 가운데 하나다")
        if self.aim_combo and not (self.aim_mode == "on" and self.brain2_enabled and self.brain2_sc and self.brain2_amyg):
            raise ValueError("aim_combo는 aim_mode=on · brain2_enabled · brain2_sc · brain2_amyg가 켜져 있어야 쓴다")
        if (self.aim_last or self.aim_hand or self.aim_grab) and not self.aim_combo:
            raise ValueError("aim_last · aim_hand · aim_grab은 aim_combo가 켜져 있어야 쓴다")
        if self.aim_last and not (self.body_enabled and self.body_sig and -1.0 <= self.aim_last_sim <= 1.0):
            raise ValueError("aim_last는 body_enabled · body_sig가 켜져 있고 aim_last_sim이 [-1, 1]이어야 한다")
        if self.aim_hand and not self.carry_enabled:
            raise ValueError("aim_hand는 carry_enabled가 켜져 있어야 쓴다")
        if self.aim_grab and not (self.body_enabled and self.aim_grab_cost >= 0.0):
            raise ValueError("aim_grab은 body_enabled가 켜져 있고 aim_grab_cost가 0 이상이어야 한다")
        if not (self.aim_combo_eta >= 0.0 and 0.0 <= self.aim_combo_decay < 1.0 and self.aim_combo_sd >= 0.0):
            raise ValueError("aim_combo_eta · aim_combo_sd는 0 이상, aim_combo_decay는 [0, 1)이어야 한다")
        if not 0.0 < self.aim_fov <= 6.2832:
            raise ValueError("aim_fov는 0보다 크고 2π 이하여야 한다")
        if self.attack_team_steps < 0:
            raise ValueError("attack_team_steps는 0 이상이어야 한다")
        if not (0.0 <= self.attack_solo_frac <= 1.0):
            raise ValueError("attack_solo_frac은 0과 1 사이여야 한다(1을 넘으면 혼자 칠 때 피해가 늘어난다)")
        if self.attack_team_steps > 0 and not self.conflict_enabled:
            raise ValueError("attack_team_steps는 공격(conflict_enabled)이 켜져 있어야 쓸 수 있다")
        if not (0.0 <= self.norm_coal_keep <= 1.0):
            raise ValueError("norm_coal_keep은 0과 1 사이여야 한다(1을 넘으면 환급이 음수가 된다)")
        if self.norm_mix_period > 0:
            if self.carry_enabled:
                raise ValueError("norm_mix_period는 들기(carry_enabled)와 같이 못 켠다(든 먹이 위치가 낡는다)")
            if self.teach_enabled:
                raise ValueError("norm_mix_period는 보여 주기(teach_enabled)와 같이 못 켠다(곁 머무름이 깨진다)")

    def _validate_body(self) -> None:
        """몸 2.0 설정 검사. 의존 키는 body_enabled가 켜져 있을 때만 요구한다(기본값은 늘 있으므로 옛 설정이 통과하게)."""
        unit = ("body_f_leg", "body_r_leg", "body_f_jaw", "body_r_jaw", "body_f_strike", "body_r_strike", "body_f_voice",
                "body_r_voice", "body_l_on", "body_l_off", "body_f_cort", "body_force_floor", "body_strike_5ht",
                "body_strike_cort", "body_jaw_theta", "body_pain_decay", "body_pain_hit", "body_pain_poison",
                "body_temp_rate", "body_da_rate", "body_up_da", "body_dn_da", "body_up_5ht", "body_dn_5ht", "body_up_na",
                "body_dn_na", "body_up_oxt", "body_dn_oxt", "body_up_cort", "body_dn_cort")
        for name in unit:
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0과 1 사이여야 한다")
        for name in ("body_l_on_na", "body_rest_sleep", "body_gain_leg_da", "body_gain_leg_na", "body_gain_strike_na",
                     "body_repro_cort", "body_cost_jaw", "body_cost_grip", "body_cost_gland", "body_arousal_na",
                     "body_arousal_cort", "body_oxt_cort", "body_oxt_social", "body_da_gain", "body_reflex_sigma"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}은 0 이상이어야 한다(음수 비용은 에너지를 만든다)")
        if self.body_orient_hit and not self.body_dir:
            raise ValueError("body_orient_hit는 맞은 방위 body_dir가 켜져 있어야 쓸 수 있다")
        if not (0.0 <= self.body_pain_cry <= 1.0) or self.body_cry_range < 0.0:
            raise ValueError("body_pain_cry는 0 ~ 1의 확률이고 body_cry_range는 0 이상이어야 한다")
        if self.body_orient_cry and self.body_pain_cry <= 0.0:
            raise ValueError("body_orient_cry는 아픔 소리 body_pain_cry > 0이 있어야 쓸 수 있다")
        if (self.brain2_sc_sound or self.brain2_sc_hit_out) and not (self.brain2_enabled and self.brain2_sc and self.brain2_amyg):
            raise ValueError("brain2_sc_sound · brain2_sc_hit_out은 brain2_enabled · brain2_sc · brain2_amyg가 필요하다")
        if self.brain2_sc_hit_out and not (self.body_enabled and self.body_dir):
            raise ValueError("brain2_sc_hit_out은 맞은 방위 body_dir가 필요하다")
        if self.brain2_hit_hold < 0 or (self.brain2_hit_hold > 0 and not (self.brain2_sc_hit_out and self.body_amount)):
            raise ValueError("brain2_hit_hold는 0 이상이고, 켜려면 brain2_sc_hit_out · body_amount가 필요하다")
        if self.brain2_sc_sound and self.body_pain_cry > 0.0 and not (self.body_dir or self.body_amount):
            raise ValueError("brain2_sc_sound가 아픔 소리를 들으려면 body_dir나 body_amount가 필요하다(맞은 기록 lost)")
        if not (0.0 <= self.body_jaw_reflex <= 1.0):
            raise ValueError("body_jaw_reflex는 0 ~ 1이어야 한다")
        if self.body_since_scale <= 0 or self.body_reflex_clip <= 0:
            raise ValueError("body_since_scale·body_reflex_clip은 양수여야 한다")
        for name in ("body_sig_init", "body_face_up", "body_face_decay"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0과 1 사이여야 한다")
        for name in ("body_sig_sigma", "body_sig_noise0", "body_sig_noise_sigma", "body_sig_noise_max", "body_sig_blur",
                     "body_face_na", "body_face_cort"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if self.body_pain_ref <= 0:
            raise ValueError("body_pain_ref는 양수여야 한다")
        if not (0.0 <= self.body_see_hit_decay <= 1.0):
            raise ValueError("body_see_hit_decay는 0과 1 사이여야 한다")
        if self.body_horm_brain and not self.brain2_enabled:
            raise ValueError("body_horm_brain은 brain2_enabled가 필요하다(호르몬이 닿을 뇌의 문이 있어야 한다)")
        if not 0.0 <= self.mate_oxt <= 1.0 or (self.mate_oxt and not self.body_enabled):
            raise ValueError("mate_oxt는 0 ~ 1이고 body_enabled가 필요하다")
        if self.mate_choice_sc and not (self.brain2_enabled and self.brain2_sc):
            raise ValueError("mate_choice_sc는 brain2_enabled와 brain2_sc가 필요하다")
        if not 0.0 <= self.repro_gate_min <= 1.0 or (self.repro_gate_min and not self.brain2_enabled):
            raise ValueError("repro_gate_min은 0 ~ 1이고 brain2_enabled가 필요하다")
        if self.nurse_front and not self.hum_lact:
            raise ValueError("nurse_front는 hum_lact가 필요하다")
        if self.body_see_hit and not (self.body_enabled and self.conflict_enabled):
            raise ValueError("body_see_hit는 body_enabled와 conflict_enabled가 필요하다")
        if self.body_sig_noise0 > self.body_sig_noise_max:
            raise ValueError("body_sig_noise0은 body_sig_noise_max 이하여야 한다")
        if self.body_enabled:
            if self.n_in < self.body_in0 + N_BODY_IN or self.n_out < self.body_out0 + N_BODY_OUT:
                raise ValueError("body_enabled는 몸 블록 크기가 필요하다: preset=body_size")

    def _validate_brain2(self) -> None:
        """뇌 2.0 설정 검사. 의존 키는 brain2_enabled가 켜져 있을 때만 요구한다(기본값은 늘 있으므로 옛 설정이 통과하게)."""
        for name in ("brain2_thal_rho", "brain2_thal_kappa", "brain2_thal_kappa_mig", "brain2_thal_norm",
                     "brain2_thal_norm_mig", "brain2_thal_floor", "brain2_critic_lambda", "brain2_critic_gamma",
                     "brain2_gate_kappa", "brain2_clk_noise", "brain2_wm_d0", "brain2_wm_rate0", "brain2_wm_rate1",
                     "brain2_wm_rate2", "brain2_wm_rate3", "brain2_clk_rate_rew", "brain2_sleep_off", "brain2_sleep_on",
                     "brain2_nm_burst_decay", "brain2_nm_ach_awake", "brain2_nm_ach_sws", "brain2_nm_ach_rem", "brain2_wm_closed",
                     "brain2_clk_open", "brain2_wm_da_weight"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0과 1 사이여야 한다")
        for name in ("brain2_drive_n", "brain2_drive_m", "brain2_sleep_tau_w", "brain2_sleep_tau_s", "brain2_sleep_period",
                     "brain2_sleep_cycle", "brain2_persist_tau", "brain2_thal_sigma", "brain2_x_sigma", "brain2_clk_width",
                     "brain2_critic_scale_tau", "brain2_critic_scale_floor", "brain2_gate_slope", "brain2_gate_tau_ch",
                     "brain2_gate_tau_stn", "brain2_gate_width", "brain2_nm_opi_tau", "brain2_nm_rbar_tau",
                     "brain2_nm_rbar_life", "brain2_nm_stress_tau"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name}은 양수여야 한다(나누는 값에는 하한이 있어야 한다)")
        for name in ("brain2_w_energy", "brain2_w_fatigue", "brain2_w_temp", "brain2_w_hurt", "brain2_hurt_decay", "brain2_cost_rest",
                     "brain2_cost_act", "brain2_cost_plast", "brain2_gate_alpha_g", "brain2_gate_alpha_n",
                     "brain2_critic_alpha", "brain2_wm_sigma", "brain2_wm_k", "brain2_nm_gain", "brain2_nm_na_pain",
                     "brain2_nm_opi_ate", "brain2_nm_opi_touch", "brain2_nm_drive_gain", "brain2_thal_ach",
                     "brain2_thal_pain_close", "brain2_thal_na_dishab", "brain2_thal_gain_taste", "brain2_clk_event"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}은 0 이상이어야 한다(음수 값은 에너지를 만든다)")
        if self.brain2_hurt_decay > 1:
            raise ValueError("brain2_hurt_decay는 0 ~ 1이어야 한다")
        if not (self.brain2_critic_gamma <= self.brain2_critic_gamma_max <= 0.98):
            raise ValueError("brain2_critic_gamma <= brain2_critic_gamma_max <= 0.98 이어야 한다(할인율 상한)")
        if not (self.brain2_sleep_off < self.brain2_sleep_on):
            raise ValueError("brain2_sleep_off는 brain2_sleep_on보다 작아야 한다")
        if self.brain2_clk_bases < 1:
            raise ValueError("brain2_clk_bases는 1 이상이어야 한다")
        if self.brain2_gate_g0 < 0.05 or self.brain2_gate_n0 < 0.05:
            raise ValueError("brain2_gate_g0·brain2_gate_n0는 Go/NoGo의 아래 끝(0.05) 이상이어야 한다")
        for name in ("brain2_amyg_near", "brain2_amyg_frac", "brain2_amyg_neigh", "brain2_amyg_ctx_frac", "brain2_amyg_trace",
                     "brain2_amyg_trace_min", "brain2_amyg_e_leak", "brain2_amyg_w_leak", "brain2_amyg_face_on", "brain2_amyg_eta",
                     "brain2_amyg_floor", "brain2_amyg_alpha", "brain2_amyg_alpha_soft", "brain2_amyg_alpha_e", "brain2_amyg_alpha_r"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0 ~ 1이어야 한다")
        for name in ("brain2_amyg_ctx_tau", "brain2_amyg_ctx_life_tau", "brain2_amyg_scale_pain", "brain2_amyg_scale_food",
                     "brain2_amyg_scale_lost", "brain2_amyg_scale_touch", "brain2_amyg_scale_other", "brain2_amyg_wmax"):
            if getattr(self, name) <= 0.0:
                raise ValueError(f"{name}은 0보다 커야 한다")
        for name in ("brain2_amyg_ctx_gain", "brain2_amyg_ctx_bias", "brain2_amyg_na", "brain2_amyg_us_w", "brain2_amyg_us_w_other",
                     "brain2_amyg_out_attract", "brain2_amyg_refr"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if not (1 <= self.brain2_amyg_fan <= 8 and 1 <= self.brain2_amyg_ctx_fan <= 16):
            raise ValueError("brain2_amyg_fan은 1 ~ 8(서명 차원), brain2_amyg_ctx_fan은 1 ~ 16이어야 한다")
        for name in ("brain2_hipp_theta", "brain2_hipp_gate_nov", "brain2_hipp_s_nov", "brain2_hipp_ca_gain", "brain2_hipp_fam_gain",
                     "brain2_hipp_ach_nov", "brain2_hipp_fear_press", "brain2_hipp_w_cortex", "brain2_hipp_w_sig", "brain2_hipp_refr"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        for name in ("brain2_hipp_oxt_floor", "brain2_hipp_ca2_match", "brain2_hipp_ca2_near", "brain2_hipp_ev_full",
                     "brain2_hipp_ev_min", "brain2_hipp_ev_merge", "brain2_hipp_fear_press"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0 ~ 1이어야 한다")
        for name in ("brain2_hipp_ca2_tau", "brain2_hipp_ev_tau", "brain2_hipp_ev_sharp", "brain2_hipp_xbar_tau", "brain2_hipp_nov_tau",
                     "brain2_hipp_ev_full"):
            if getattr(self, name) <= 0.0:
                raise ValueError(f"{name}은 0보다 커야 한다")
        for name in ("brain2_sc_w_near", "brain2_sc_w_move", "brain2_sc_w_hurt", "brain2_sc_w_touch", "brain2_sc_w_face",
                     "brain2_sc_w_amyg", "brain2_sc_w_hipp", "brain2_sc_w_nov", "brain2_sc_w_cortex", "brain2_sc_inh_pen"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if self.brain2_sc_w_cortex > 0.0 and not self.aim_combo:
            raise ValueError("brain2_sc_w_cortex > 0은 aim_combo가 켜져 있어야 쓴다")
        if self.brain2_sc_gaze < 0.0 or (self.brain2_sc_gaze > 0.0 and not (self.brain2_enabled and self.brain2_sc and self.brain2_amyg)):
            raise ValueError("brain2_sc_gaze는 0 이상이고, 켜려면 brain2_enabled · brain2_sc · brain2_amyg가 필요하다")
        if not 0.0 <= self.body_walk_gain <= 0.5 or (self.body_walk_gain > 0.0 and not self.body_enabled):
            raise ValueError("body_walk_gain은 0 ~ 0.5이고, 켜려면 body_enabled가 필요하다")
        if self.brain2_sc_hunger_gain < 0.0:
            raise ValueError("brain2_sc_hunger_gain은 0 이상이어야 한다")
        if self.brain2_sc_inh_tau <= 0.0 or not (0.0 <= self.brain2_sc_orient <= 1.0):
            raise ValueError("brain2_sc_inh_tau는 0보다 크고 brain2_sc_orient는 0 ~ 1이어야 한다")
        for name in ("brain2_replay_alpha_c", "brain2_replay_alpha_g", "brain2_replay_drain", "brain2_replay_min", "brain2_replay_pain"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if self.brain2_place_val < 0.0 or self.brain2_place_val_sigma <= 0.0:
            raise ValueError("brain2_place_val은 0 이상 · brain2_place_val_sigma는 0보다 커야 한다")
        if self.brain2_replay_pe < 0.0:
            raise ValueError("brain2_replay_pe는 0 이상이어야 한다")
        if not (1 <= self.brain2_replay_n <= 8):
            raise ValueError("brain2_replay_n은 1 ~ 8이어야 한다")
        if not (self.brain2_replay_alpha_c <= 1.0 and self.brain2_replay_drain <= 1.0):
            raise ValueError("brain2_replay_alpha_c · brain2_replay_drain은 0 ~ 1이어야 한다")
        if self.brain2_enabled and self.brain2_replay and not (self.brain2_hipp and self.brain2_sleep):
            raise ValueError("brain2_replay는 해마 brain2_hipp와 잠 brain2_sleep이 켜져 있어야 쓸 수 있다(되돌려 틀 사건 칸이 해마에 있고 느린파 잠이 있어야 튼다)")
        if self.sleep_one and not (self.mind_enabled and self.brain2_enabled and self.brain2_sleep):
            raise ValueError("sleep_one은 mind_enabled · brain2_enabled · brain2_sleep이 켜져 있어야 쓸 수 있다")
        if self.brain2_enabled and self.brain2_replay_rem and not self.brain2_replay:
            raise ValueError("brain2_replay_rem은 되돌려 틀기 brain2_replay가 켜져 있어야 쓸 수 있다")
        for name in ("brain2_cb_frac", "brain2_cb_eta", "brain2_cb_leak", "brain2_cb_use_pain", "brain2_cb_use_touch"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0 ~ 1이어야 한다")
        for name in ("brain2_cb_rs_tau", "brain2_cb_floor", "brain2_cb_surp_on", "brain2_cb_na", "brain2_cb_lost_gain", "brain2_cb_lost_min",
                     "brain2_cb_lost_k", "brain2_cb_lost_pain", "brain2_cb_touch_on"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if self.brain2_cb_frac <= 0.0 or self.brain2_cb_rs_tau < 1.0 or self.brain2_cb_floor <= 0.0:
            raise ValueError("brain2_cb_frac · brain2_cb_floor는 0보다 크고 brain2_cb_rs_tau는 1 이상이어야 한다")
        if not (1 <= self.brain2_cb_fan <= 16):
            raise ValueError("brain2_cb_fan은 1 ~ 16이어야 한다")
        if self.brain2_enabled and self.brain2_cb and not self.brain2_amyg:
            raise ValueError("brain2_cb는 펼침 층 · 편도체 brain2_amyg가 켜져 있어야 쓸 수 있다(소뇌가 가른 남이 만든 닿음 · 아픔이 편도체의 US에 곱해지고, 몸 쪽 감각 묶음을 읽는다)")
        for name in ("brain2_soc_frac", "brain2_soc_eta", "brain2_soc_leak", "brain2_soc_same", "brain2_soc_trace"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0 ~ 1이어야 한다")
        for name in ("brain2_soc_rs_tau", "brain2_soc_floor", "brain2_soc_on", "brain2_soc_na", "brain2_soc_sig_gain", "brain2_soc_assoc"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if self.brain2_soc_frac <= 0.0 or self.brain2_soc_rs_tau < 1.0 or self.brain2_soc_floor <= 0.0:
            raise ValueError("brain2_soc_frac · brain2_soc_floor는 0보다 크고 brain2_soc_rs_tau는 1 이상이어야 한다")
        if not (1 <= self.brain2_soc_fan <= 13) or not (0 <= self.brain2_soc_fan_sig <= 24):
            raise ValueError("brain2_soc_fan은 1 ~ 13, brain2_soc_fan_sig는 0 ~ 24여야 한다")
        if self.brain2_enabled and self.brain2_soc and not self.brain2_amyg:
            raise ValueError("brain2_soc는 펼침 층 · 편도체 brain2_amyg가 켜져 있어야 쓸 수 있다(주목 대상의 서명 부호가 같은 개체인지 가르고 몸 쪽 감각 묶음을 읽는다)")
        for name in ("brain2_place_noise_dist", "brain2_place_noise_turn", "brain2_place_good_min", "brain2_place_ctx", "brain2_place_step",
                     "brain2_place_turn", "brain2_sr_gain"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        for name in ("brain2_place_mark", "brain2_place_pull", "brain2_sr_alpha", "brain2_sr_gamma", "brain2_sr_min"):
            if not (0.0 <= getattr(self, name) <= 1.0):
                raise ValueError(f"{name}은 0 ~ 1이어야 한다")
        if self.brain2_place_ctx_sigma <= 0.0 or self.brain2_place_ctx_range <= 0.0 or self.brain2_sr_hold < 0:
            raise ValueError("brain2_place_ctx_sigma · brain2_place_ctx_range는 0보다 크고 brain2_sr_hold는 0 이상이어야 한다")
        if self.brain2_enabled and (self.brain2_place or self.brain2_sr) and not self.brain2_hipp:
            raise ValueError("brain2_place · brain2_sr은 해마 brain2_hipp가 켜져 있어야 쓸 수 있다(위치 어림은 사건 칸의 내용이고 이어짐 지도는 사건 칸 사이의 표다)")
        for name in ("brain2_ctx_mig", "brain2_ctx_g_inh", "brain2_ctx_g_na", "brain2_ctx_ach_in", "brain2_ctx_ach_rec", "brain2_ctx_wm_sigma",
                     "brain2_ctx_eta_hebb", "brain2_ctx_eta_da", "brain2_ctx_eta_floor", "brain2_ctx_age_k", "brain2_ctx_gate_min", "brain2_ctx_fast_cap",
                     "brain2_ctx_slow_cap", "brain2_ctx_cap_floor", "brain2_ctx_consolidate", "brain2_ctx_burst_drain", "brain2_ctx_slow_leak",
                     "brain2_ctx_sleep_forget", "brain2_ctx_prune_frac", "brain2_ctx_tag", "brain2_ctx_fast_budget", "brain2_ctx_slow_budget"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        for name in ("brain2_ctx_consolidate", "brain2_ctx_burst_drain", "brain2_ctx_slow_leak", "brain2_ctx_sleep_forget", "brain2_ctx_mig"):
            if getattr(self, name) > 1.0:
                raise ValueError(f"{name}은 0 ~ 1이어야 한다")
        if (self.brain2_ctx_gain_max < 1.0 or self.brain2_ctx_age_tau <= 0.0 or self.brain2_ctx_fast_tau < 1.0 or self.brain2_ctx_burst_ref <= 0.0
                or self.brain2_ctx_use_tau < 1.0 or self.brain2_ctx_prune_end <= 0.0):
            raise ValueError("brain2_ctx_gain_max는 1 이상 · brain2_ctx_age_tau · brain2_ctx_burst_ref · brain2_ctx_prune_end는 0보다 크고 brain2_ctx_fast_tau · brain2_ctx_use_tau는 1 이상이어야 한다")
        if not (0.0 <= self.brain2_ctx_prune_frac <= 0.9) or not (1 <= self.brain2_ctx_prune_rounds <= 16) or not (0.0 < self.brain2_ctx_prune_ratio <= 1.0):
            raise ValueError("brain2_ctx_prune_frac는 0 ~ 0.9 · brain2_ctx_prune_rounds는 1 ~ 16 · brain2_ctx_prune_ratio는 0 초과 1 이하여야 한다")
        if self.brain2_enabled and (self.brain2_ctx_w3 or self.brain2_ctx_inh or self.brain2_ctx_nm or self.brain2_ctx_wmg or self.brain2_ctx_prune):
            if self.perturb_sigma > 0.0:
                raise ValueError("brain2_ctx_* 스위치는 노드 섭동(perturb_sigma > 0)과 함께 쓸 수 없다(겉질 보강 커널은 헤브 꼴만 맡는다)")
            if self.brain2_ctx_prune and not (self.brain2_ctx_w3 and self.synapse_cost > 0.0):
                raise ValueError("brain2_ctx_prune은 세 겹 brain2_ctx_w3과 시냅스 유지비(synapse_cost > 0)가 함께 있어야 쓸 수 있다(유지비가 없으면 자를 까닭이 없다 — 설계 7.5)")
            if self.brain2_ctx_wmg and not self.brain2_wm:
                raise ValueError("brain2_ctx_wmg는 작업 기억 brain2_wm이 켜져 있어야 쓸 수 있다(이득을 고르는 것이 작업 기억 칸의 값이다)")
            if self.brain2_ctx_nm and not self.brain2_nm:
                raise ValueError("brain2_ctx_nm은 조절물질 핵 brain2_nm이 켜져 있어야 쓸 수 있다")
        for name in ("lang_say_tie", "lang_hear_tie", "lang_gate_thr", "lang_cost", "lang_adapt", "lang_evoke", "lang_push", "lang_turn", "lang_turn_food", "lang_da",
                     "lang_trust", "lang_w_sigma", "lang_eta", "lang_hear_eta", "lang_hear_learn", "lang_hear_contrast", "lang_hear_bar_rate"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name}은 0 이상이어야 한다")
        if not (0.0 <= self.lang_adapt_decay <= 1.0) or not (0.0 <= self.lang_elig <= 1.0) or self.lang_evoke > 1.0 or self.lang_trust > 3.0 or self.lang_hear_eta > 1.0 or self.lang_hear_contrast > 1.0 or self.lang_hear_bar_rate > 1.0:
            raise ValueError("lang_adapt_decay · lang_elig는 0 ~ 1, lang_evoke · lang_hear_eta · lang_hear_contrast · lang_hear_bar_rate는 1 이하, lang_trust는 3 이하여야 한다")
        if self.lang_hear_reward < 0.0 or self.lang_hear_reward > 100.0 or self.lang_hear_reward_gain < 0.0 or self.lang_hear_reward_gain > 10.0:
            raise ValueError("lang_hear_reward는 0 ~ 100, lang_hear_reward_gain은 0 ~ 10이어야 한다")
        if not (1.0 <= self.lang_hear_reward_win <= 1000.0) or not (0.0 <= self.lang_hear_reward_act <= 1.0) or not (0.0 <= self.lang_hear_reward_bar <= 1.0):
            raise ValueError("lang_hear_reward_win은 1 ~ 1000, lang_hear_reward_act · lang_hear_reward_bar는 0 ~ 1이어야 한다")
        if self.lang_hear_reward > 0.0 and not self.brain2_lang:
            raise ValueError("lang_hear_reward는 말 부위 brain2_lang이 켜져 있어야 쓸 수 있다")
        if not (self.lang_m_tau == 0.0 or 1.0 <= self.lang_m_tau <= 1000.0) or not (0 <= self.lang_self_bind <= 1000):
            raise ValueError("lang_m_tau는 0(끔) 또는 1 ~ 1000, lang_self_bind는 0 ~ 1000이어야 한다")
        if (self.lang_third or self.lang_m_tau > 0.0 or self.lang_intent or self.lang_self_bind > 0) and not self.brain2_lang:
            raise ValueError("lang_third · lang_m_tau · lang_intent · lang_self_bind는 말 부위 brain2_lang이 켜져 있어야 쓸 수 있다")
        if self.lang_third and not (self.body_enabled and (self.body_sig or self.body_face)):
            raise ValueError("lang_third는 시야 안 개체(몸의 see_slot)를 읽으므로 body_sig 또는 body_face가 켜져 있어야 한다")
        if not (0.0 <= self.brain2_gate_elig_lambda < 1.0) or not (0.0 <= self.brain2_amyg_ph_now <= 1.0) or not (0.0 <= self.feed_g_init <= 1.0) or not (0.0 <= self.brain2_fear_flee <= 5.0):
            raise ValueError("brain2_gate_elig_lambda는 0 이상 1 미만 · brain2_amyg_ph_now · feed_g_init는 0 ~ 1 · brain2_fear_flee는 0 ~ 5여야 한다")
        if not (0.0 <= self.brain2_hab_act <= 5.0) or not (0.0 <= self.brain2_hab_like <= 1.0) or not (0.0 <= self.brain2_thal_kappa_floor <= 1.0) or not (self.brain2_hab_tau_up >= 1.0 and self.brain2_hab_tau_rec >= 1.0):
            raise ValueError("brain2_hab_act는 0 ~ 5 · brain2_hab_like · brain2_thal_kappa_floor는 0 ~ 1 · brain2_hab_tau_up · rec는 1 이상이어야 한다")
        if not all(0.0 <= v <= 1.0 for v in (self.brain2_thal_kappa_need, self.brain2_hipp_blur, self.brain2_hipp_blur_lo, self.brain2_replay_ctx, self.brain2_replay_rem_alpha)) or not (self.brain2_hipp_blur_vivid > 0.0 and self.brain2_hipp_blur_ref > 0.0):
            raise ValueError("brain2_thal_kappa_need · brain2_hipp_blur · blur_lo · brain2_replay_ctx · rem_alpha는 0 ~ 1, brain2_hipp_blur_vivid · blur_ref는 0보다 커야 한다")
        if self.brain2_enabled and self.brain2_replay_ctx > 0.0 and not (self.brain2_replay and self.brain2_ctx_w3):
            raise ValueError("brain2_replay_ctx는 brain2_replay와 brain2_ctx_w3가 켜져 있어야 쓸 수 있다")
        if self.brain2_enabled and self.brain2_fear_dir and not self.brain2_amyg:
            raise ValueError("brain2_fear_dir은 편도체 brain2_amyg가 켜져 있어야 쓸 수 있다(위협의 방위와 두려움이 편도체 출력이다)")
        if self.lang_log_every < 0 or self.lang_log_len < 0 or abs(self.lang_dir_gain) > 3.0:
            raise ValueError("lang_log_every · lang_log_len은 0 이상, lang_dir_gain은 ±3 안이어야 한다")
        if self.brain2_enabled and self.brain2_sc and not self.brain2_amyg:
            raise ValueError("brain2_sc는 펼침 층 · 편도체 brain2_amyg가 켜져 있어야 쓸 수 있다(상구가 고른 주목 칸의 개체가 편도체의 단서이고, 편도체 값이 두드러짐에 든다)")
        if self.brain2_enabled and self.brain2_hipp and not self.brain2_amyg:
            raise ValueError("brain2_hipp는 펼침 층 · 편도체 brain2_amyg가 켜져 있어야 쓸 수 있다(개체 칸의 열쇠는 펼침 층의 서명 부호이고 US는 편도체의 통로다)")
        if self.brain2_enabled and self.brain2_amyg and not (self.body_sig and self.body_dir and self.body_face and self.body_amount):
            raise ValueError("brain2_amyg는 몸 쪽 감각 body_sig · body_dir · body_face · body_amount가 켜져 있어야 쓸 수 있다")
        if self.brain2_enabled:
            if not self.mind_enabled:
                raise ValueError("brain2_enabled는 마음(mind_enabled)이 켜져 있어야 쓸 수 있다")
            if not self.body_enabled:
                raise ValueError("brain2_enabled는 몸(body_enabled)이 켜져 있어야 쓸 수 있다")
            if self.n_in < self.brain_in0 + N_BRAIN_IN or self.n_out < self.body_out0 + N_BODY_OUT:
                raise ValueError("brain2_enabled는 뇌 블록 크기가 필요하다: preset=brain2_size")

    # ---- 입출력 ----
    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Config":
        known = {f.name for f in fields(cls)}
        unknown = set(d) - known
        if unknown:
            raise ValueError(f"모르는 설정: {sorted(unknown)}")
        cfg = cls(**d)
        cfg.validate()
        return cfg

    def save(self, path) -> None:
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=1, sort_keys=True)

    @classmethod
    def load(cls, path) -> "Config":
        with open(path) as f:
            return cls.from_dict(json.load(f))

    def with_overrides(self, pairs) -> "Config":
        """["key=value", ...]를 적용한 새 설정."""
        d = self.to_dict()
        types = {f.name: str(f.type) for f in fields(self)}
        for p in pairs or []:
            k, _, v = p.partition("=")
            k = k.strip()
            if k == "preset":   # 단계 묶음: preset=stage2 처럼 쓴다
                d.update(preset(v.strip()))
                continue
            if k not in d:
                raise ValueError(f"모르는 설정: {k}")
            if types[k] == "bool":
                d[k] = v.strip().lower() in ("1", "true", "yes", "on")
            elif types[k] == "str":
                d[k] = v.strip()
            elif types[k] == "int":
                f = float(v)
                if f != int(f):
                    raise ValueError(f"{k}는 정수여야 한다: {v}")
                d[k] = int(f)
            else:
                d[k] = float(v)
        return Config.from_dict(d)


# 입력 중 시야가 아닌 것: 에너지, 나이, 전진 속도, 옆 속도, 닿음, 먹음, 냄새, 상수 1
N_INTERNAL = 8
# 출력: 추력, 회전, 번식
N_ACTIONS = 3
ACT_THRUST = 0
ACT_TURN = 1
ACT_REPRO = 2
# 2~4단계 출력(비워 둔 자리를 쓴다)
ACT_SLEEP = 3
ACT_SIG0 = 4
ACT_SIG1 = 5
ACT_GIVE = 6
ACT_DEPOSIT = 7
ACT_ATTACK = 8
N_STAGE_OUT = 6      # 잠, 신호 2, 주기, 쌓기, 공격
# 2~4단계 입력: 시야·내부 감각 뒤에 이 순서로 붙는다
IN_HORM = 0      # 스트레스, 도파민, 지루함, 피로
IN_HEAR = 4      # 신호1 앞·뒤, 신호2 앞·뒤
IN_KIN = 8       # 가장 가까운 이웃이 나와 닮은 정도
IN_SAWEAT = 9    # 가까운 이웃이 방금 먹었는가
IN_TRAIL = 10    # 흔적: 내 자리, 왼쪽 앞, 오른쪽 앞
N_STAGE_IN = 13
# 확장 블록: 기본 입출력 뒤에 늘 같은 자리에 둔다(꺼진 장치의 칸은 0). 기본 크기는 건드리지 않는다.
N_EXT_IN = 13        # 혹독한 세계 9칸(들기 1, 계절 2, 사냥감·포식자·약탈자 방향 각 2) + 암수 4칸
N_EXT_OUT = 1        # 들기
ACT_CARRY = N_ACTIONS + N_STAGE_OUT   # 9
# 확장 입력 안 자리(절대 번호 = Config.ext_in0 + EXT_*)
EXT_CARRY = 0
EXT_SEASON = 1       # sin, cos
EXT_PREY = 3
EXT_PRED = 5
EXT_SCAV = 7
EXT_SEX = 9          # 네 칸
# 맛 블록: 확장 블록 바로 뒤(절대 번호 = Config.taste_in0 + TASTE_*). 맛 기억 장치가 꺼져 있으면 칸은 0
# 보고 배우기 모드(soc_taste_mode의 이름 -> 커널이 읽는 번호)
SOC_OUTCOME, SOC_BLIND, SOC_INERT, SOC_WHAT = 0, 1, 2, 3
SOC_MODES = {"outcome": SOC_OUTCOME, "blind": SOC_BLIND, "inert": SOC_INERT, "what": SOC_WHAT}
# 보여 주기 모드(teach_mode의 이름 -> 커널이 읽는 번호). soc_taste_mode의 이름과 겹치지 않게 costonly·drift를 쓴다
TEACH_KIN, TEACH_COSTONLY, TEACH_ANY, TEACH_KNOWER, TEACH_DRIFT = 0, 1, 2, 3, 4
TEACH_MODES = {"kin": TEACH_KIN, "costonly": TEACH_COSTONLY, "any": TEACH_ANY, "knower": TEACH_KNOWER,
               "drift": TEACH_DRIFT}
# 보여 주기 비용을 치르는 때
WHEN_NEAR, WHEN_MEAL = 0, 1
TEACH_WHENS = {"near": WHEN_NEAR, "meal": WHEN_MEAL}
N_TASTE_IN = 10      # 기억으로 물든 시야 8칸 + 기억 값 2칸
TASTE_VIS = 0        # 물든 시야 여덟 칸(vision_sectors와 같은 수)
TASTE_VAL = 8        # 기억 값 두 칸: +로 보이는 먹이, -로 보이는 먹이
N_TASTE_VIS = TASTE_VAL - TASTE_VIS   # 물든 시야 칸 수(8). 맛 기억 장치는 vision_sectors가 이 수여야 한다
# 규범 블록: 맛 블록 바로 뒤(절대 번호 = Config.norm_in0 + NORM_*). 장치가 꺼져 있으면 칸은 0
N_NORM_IN = 12       # 표시 시야 8칸 + 내 밝기 + 곁의 평균 밝기 + 방금 벌 + 내 삼가기 기억
N_NORM_VIS = 8       # 표시 시야 칸 수. norm_enabled는 vision_sectors가 이 수여야 한다
NORM_VIS = 0         # 표시된 이웃의 방향별 가까움 × 밝기(여덟 칸)
NORM_SELF = 8        # 내 밝기
NORM_LOCAL = 9       # hear_range 안 이웃의 평균 밝기(거리 가중)
NORM_SAWPUN = 10     # hear_range 안에 방금(1스텝 전) 벌 받은 이웃(거리 가중 최댓값)
NORM_MEM = 11        # 내 삼가기 기억
# 규범 모드(이름 -> 커널이 읽는 번호). inert는 사회 학습의 inert와 같은 구실이라 같은 이름을 쓴다
NORM_FULL, NORM_INERT, NORM_INERT_SYM = 0, 1, 2
# inert_sym: inert와 같되 표시된 대상을 친 자발 공격은 친 쪽에 표시가 안 붙는다(full의 집행자와 같은 표시 규칙).
# inert에서는 집행자 자신이 표시돼 위반 피해율 분자에서 집행자가 맞은 피해가 빠지는 비대칭이 있다(develop 3바퀴 S2)
NORM_MODES = {"full": NORM_FULL, "inert": NORM_INERT, "inert_sym": NORM_INERT_SYM}
SRC_TAKE, SRC_SIG, SRC_NONE = 0, 1, 2
NORM_SRCS = {"take": SRC_TAKE, "sig": SRC_SIG, "none": SRC_NONE}
AIM_MARKED, AIM_NEAREST = 0, 1
NORM_AIMS = {"marked": AIM_MARKED, "nearest": AIM_NEAREST}
COAL_ANY, COAL_MARKED = 0, 1         # 연합 할인이 걸리는 대상(Config.norm_coal_on)
NORM_COAL_ONS = {"any": COAL_ANY, "marked": COAL_MARKED}
OBS_OUTCOME, OBS_BLIND, OBS_OFF = 0, 1, 2
NORM_OBS_MODES = {"outcome": OBS_OUTCOME, "blind": OBS_BLIND, "off": OBS_OFF}
FIGHT_MUTUAL, FIGHT_HAWK = 0, 1      # fight_extra가 걸리는 때(Config.fight_rule)
FIGHT_RULES = {"mutual": FIGHT_MUTUAL, "hawk": FIGHT_HAWK}
SYNC_SHAPES = {"lin": 0, "f75": 1, "s50": 2}      # 때 맞춤 값의 꼴(animals.sync_prey)
FIRST_MEALS = 10     # 측정: 개체의 첫 이만큼 끼니에서 독 비율을 센다(n_poison10)
# 몸 2.0 블록(설계 docs/body2.md): 입력은 규범 블록 바로 뒤(절대 번호 = Config.body_in0 + BIN_*),
# 출력은 확장 출력 바로 뒤(절대 번호 = Config.body_out0 + BOUT_*). 칸이 꺼져 있으면 입력은 0, 출력은 안 읽는다
N_BODY_IN = 48
N_BODY_OUT = 12
# 몸 2.0 물결 1.5(몸 쪽 감각 다섯): 서명 차원 · 표정 칸. 개체별 세계 상태 배열에만 쓰고 뇌 입력 크기(N_BODY_IN)는 안 바꾼다
N_SIG = 8
N_FACE = 3
FACE_PAIN, FACE_FEAR, FACE_ANGER = range(3)    # 표정 칸: 통증 · 두려움 · 공격 각성
# 뇌 2.0 블록(설계 15절): 입력은 몸 2.0 블록 바로 뒤(절대 번호 = Config.brain_in0 + 칸). 꺼져 있으면 0 — 칸의 뜻은 뒤 조각이 정한다
N_BRAIN_IN = 40
BIN_PAIN = 0         # 통증
BIN_TEMP = 1         # 온도 차(적응한 기준과의 차)
BIN_GUT = 2          # 위(물결 2)
BIN_THIRST = 3       # 목마름(물결 2 — 세계에 물이 없어 비워 둠)
BIN_INJURY = 4       # 상처(물결 2)
BIN_SICK = 5         # 앓음(물결 2)
BIN_LIGHT = 6        # 빛(물결 2)
BIN_SPIN = 7         # 제 회전(방향 변화 ÷ 최대 회전)
BIN_ACCEL = 8        # 제 가속(빠르기 변화 ÷ 최대 속도)
BIN_NM = 9           # 호르몬 다섯(9~13)
BIN_MELATONIN = 14   # 멜라토닌(물결 2)
BIN_AROUSAL = 15     # 각성(= 노르아드레날린)
BIN_FATIGUE = 16     # 근육 아홉의 지친 몫(16~24)
BIN_FORCE = 25       # 온몸의 힘(일하는 몫 평균)
BIN_FEAR = 26        # 두려움(물결 3)
BIN_SURPRISE = 27    # 놀람(물결 3)
BIN_GOOD_DIR = 28    # 좋은 곳 방향 둘(물결 3)
BIN_BAD_DIR = 30     # 다친 곳 방향 둘(물결 3)
BIN_NB_VALUE = 32    # 이웃의 기억된 값(물결 3)
BIN_NB_FAMILIAR = 33  # 이웃의 낯익음(물결 3)
BIN_SINCE_MEAL = 34  # 끼니 뒤 시간
BIN_SINCE_PAIN = 35  # 아픔 뒤 시간
BIN_GAZE = 36        # 시선 끝 넷(물결 3)
BIN_CPG = 40         # 걷기 리듬 위상 둘(물결 3)
BIN_GONAD = 42       # 생식 수치(물결 2)
BIN_SEE_HIT = 43     # 곁 개체의 최근 침(body_see_hit — 보이는 개체의 침 흔적 × 가까움의 최대. 꺼져 있으면 0)
BIN_SPARE = 44       # 남김 넷(44~47) — 호르몬 가지가 44 · 45 · 46을 아래 이름으로 쓴다
BIN_HELD2 = 47       # 둘째 손 감각(hand2_enabled — 먹이 1 · 돌 0.5 · 막대기 −0.5 · 빈손 0). hum_nutri가 47을 쓰므로 둘은 함께 못 쓴다(validate)
BIN2_HELD2 = 38      # 뇌 2.0일 때 둘째 손 감각: 뇌 블록 입력의 빈칸(brain2.BIN2_USED = 38 뒤 첫 칸 — 뇌가 채우지 않는다). Config.hand2_in
BIN_KIN = 44         # 친족 단서: 가장 가까운 개체와 서명 닮음(인간 재료 — 호르몬)
BIN_MOM_C = 45       # 어미 냄새의 방위 cos × 가까움(인간 재료 — 호르몬)
BIN_MOM_S = 46       # 어미 냄새의 방위 sin × 가까움(인간 재료 — 호르몬)
BOUT_JAW = 0         # 턱
BOUT_NM = 1          # 분비 다섯(1~5)
BOUT_GAZE = 6        # 시선(물결 3)
BOUT_WALK = 7        # 걷기 빠르기(물결 3)
BOUT_SPARE = 8       # 남김 넷(8~11)
# 근육 아홉(맞버팀 짝). 번호는 근육 상태 배열의 칸이다
M_LEG_FWD, M_LEG_BACK, M_TURN_L, M_TURN_R, M_JAW, M_STRIKE, M_GRIP, M_VOICE0, M_VOICE1 = range(9)
N_MUSCLE = 9
# 신경조절물질·호르몬 다섯
NM_DA, NM_5HT, NM_NA, NM_OXT, NM_CORT = range(5)
N_NM = 5
# 반사의 몸 감각 여섯(순서 고정): 통증 · 허기 · 먹음 · 닿음 · 피로 · 추위
RS_PAIN, RS_HUNGER, RS_ATE, RS_TOUCH, RS_FATIGUE, RS_COLD = range(6)
N_REFLEX_IN = 6
N_REWARD = 8     # 보상 특징: 먹음, 에너지 변화, 닿음, 호기심, 허기*먹음, 스트레스, 이웃이 먹음, 상수


def preset(name: str) -> dict:
    """단계 묶음. 앞 단계의 장치는 켠 채로 다음 단계를 더한다."""
    table = {
        "stage1": dict(mind_enabled=False, social_enabled=False, niche_enabled=False),
        "stage2": dict(mind_enabled=True, social_enabled=False, niche_enabled=False),
        "stage3": dict(mind_enabled=True, social_enabled=True, niche_enabled=False),
        "stage4": dict(mind_enabled=True, social_enabled=True, niche_enabled=True),
        "conflict": dict(conflict_enabled=True),     # 다른 묶음에 덧붙여 쓴다: preset=stage3 preset=conflict
        "kinds": dict(food_kinds_enabled=True),      # 먹이 두 종류와 독. 덧붙여 쓴다: preset=stage2 preset=kinds
        "ext": dict(n_spare_in=N_STAGE_IN + N_EXT_IN, n_spare_out=N_STAGE_OUT + N_EXT_OUT),  # 크기만 올린다(대조 갈래용)
    }
    table["harsh"] = {**table["ext"], "season_enabled": True, "spoil_enabled": True}  # 확장 묶음에 덧붙이므로 표 뒤에 만든다
    table["harsh2"] = {**table["harsh"], "autumn_len": 800, "autumn_mult": 2.0, "carry_enabled": True,
                       "prey_enabled": True, "huddle_enabled": True}
    # 맛 블록 크기만 올린다(대조 갈래용). 대조도 같은 크기여야 변이 난수 자리와 시냅스 유지비가 같다
    table["taste_size"] = {**table["ext"], "n_spare_in": N_STAGE_IN + N_EXT_IN + N_TASTE_IN}
    table["taste"] = {**table["taste_size"], "taste_enabled": True}
    # 규범 블록 크기만 올린다(모든 규범 갈래가 같은 크기를 쓴다: 변이 난수 자리와 시냅스 유지비가 같게)
    table["norm_size"] = {**table["taste_size"], "n_spare_in": N_STAGE_IN + N_EXT_IN + N_TASTE_IN + N_NORM_IN}
    table["norm"] = {**table["norm_size"], "norm_enabled": True}
    # 몸 2.0 블록 크기만 올린다(대조 갈래용: 변이 난수 자리와 시냅스 유지비가 같게). 입력은 규범 블록 뒤, 출력은 확장 출력 뒤
    table["body_size"] = {**table["norm_size"], "n_spare_in": table["norm_size"]["n_spare_in"] + N_BODY_IN,
                          "n_spare_out": table["norm_size"]["n_spare_out"] + N_BODY_OUT}
    table["body"] = {**table["body_size"], "body_enabled": True}
    # 몸 쪽 감각 다섯을 모두 켠 몸(물결 1.5): 입출력 크기는 body와 같다
    table["body_sense"] = {**table["body"], "body_sig": True, "body_dir": True, "body_face": True, "body_amount": True,
                           "body_own": True}
    # 뇌 2.0 블록 크기만 올린다(대조 갈래용: 변이 난수 자리와 시냅스 유지비가 같게). 입력은 몸 블록 뒤, 출력은 그대로
    table["brain2_size"] = {**table["body_size"], "n_spare_in": table["body_size"]["n_spare_in"] + N_BRAIN_IN}
    table["brain2"] = {**table["brain2_size"], "body_enabled": True, "brain2_enabled": True}
    # 뇌 2.0 + 몸 쪽 감각 다섯 + 펼침 층 · 편도체(조각 8). 입출력 크기는 brain2와 같다
    table["brain2_amyg"] = {**table["brain2"], "body_sig": True, "body_dir": True, "body_face": True, "body_amount": True,
                            "body_own": True, "brain2_amyg": True}
    # 뇌 2.0 + 몸 쪽 감각 다섯 + 펼침 층 · 편도체 + 해마(조각 10). 입출력 크기는 brain2와 같다
    table["brain2_hipp"] = {**table["brain2_amyg"], "brain2_hipp": True}
    # 뇌 2.0 + 몸 쪽 감각 다섯 + 펼침 층 · 편도체 + 해마 + 상구(조각 9). 입출력 크기는 brain2와 같다
    table["brain2_sc"] = {**table["brain2_hipp"], "brain2_sc": True}
    # 뇌 2.0 + ... + 상구 + 되돌려 틀기(조각 11). 입출력 크기는 brain2와 같다
    table["brain2_replay"] = {**table["brain2_sc"], "brain2_replay": True}
    # 뇌 2.0 + ... + 되돌려 틀기 + 소뇌(조각 12가). 입출력 크기는 brain2와 같다
    table["brain2_cb"] = {**table["brain2_replay"], "brain2_cb": True}
    # 뇌 2.0 + ... + 소뇌 + 사회 예측(조각 13). 입출력 크기는 brain2와 같다
    table["brain2_soc"] = {**table["brain2_cb"], "brain2_soc": True}
    # 뇌 2.0 + ... + 사회 예측 + 위치 어림 · 이어짐 지도(조각 12나). 입출력 크기는 brain2와 같다
    table["brain2_place"] = {**table["brain2_soc"], "brain2_place": True, "brain2_sr": True}
    # 뇌 2.0 + ... + 위치 어림 · 이어짐 지도 + 겉질 보강(조각 14 — 세 겹 · 억제 풀 · 조절물질 이득 · 작업 기억 이득. 가지치기는 따로 켠다). 입출력 크기는 brain2와 같다
    table["brain2_ctx"] = {**table["brain2_place"], "brain2_ctx_w3": True, "brain2_ctx_inh": True, "brain2_ctx_nm": True, "brain2_ctx_wmg": True}
    # 뇌 2.0 + ... + 겉질 보강 + 말 부위(조각 15). 입출력 크기는 brain2와 같다
    table["brain2_lang"] = {**table["brain2_ctx"], "brain2_lang": True}
    if name not in table:
        raise ValueError(f"모르는 preset: {name} (stage1~stage4, conflict, kinds, ext, harsh, harsh2, taste, taste_size, "
                         "norm_size, norm, body_size, body, body_sense, brain2_size, brain2, brain2_amyg, brain2_hipp, brain2_sc, brain2_replay, brain2_cb, brain2_soc, brain2_place, brain2_ctx, "
                         "brain2_lang)")
    return table[name]
