# 가운데는 촘촘 · 가장자리는 성김 — 겉질 확대 · 붐빔 · 주변에서 알아보기 · 주의 용량 (2026-12-04)

목적: 엔진의 눈은 지금 시야 120°를 같은 폭의 방위 칸 8개로 나누고 칸마다 가장 가까운 물체 하나만 본다. 칸 수 8은 그대로 두고 시야를 200°쯤으로 넓히되 칸 폭을 가운데는 좁게 · 가장자리는 넓게 하는 식 `u = sign(E) · log(1 + |E|/E2) / log(1 + E_max/E2)`(E = 정면에서 잰 가로 이심각, E_max ≈ 100°)에 넣을 사람 실측을 모았다. 시야각 · 두 눈 겹침 · 주변 표정 읽기는 이미 `2026-12-04-orienting-reflex-and-visual-field.md` 5절에 있어 가리키기만 한다.

확인 수준: [V] 초록 · 본문에서 직접 봄 / [2차] 다른 자료가 인용한 것만 봄 / [미확인] 확인 못 함. "꿈틀에 옮긴다면"은 모두 제안일 뿐이다.

---

## 0. 한 줄 요약

- **겉질 확대**: 사람 V1은 `M(E) = M0 / (1 + E/E2)` 꼴로 잘 맞고, 해부 · 영상 측정의 **E2는 0.75~1.0°**(Horton & Hoyt 1991 0.75°, fMRI 0.78~1.0°). 그런데 **같은 식을 행동 과제에 맞추면 E2가 과제마다 0.45°(붐빔)~3.3°(글자 알아보기)로 일곱 배 넘게 갈린다.** 하나로 정할 수 없다.
- **붐빔(Bouma 법칙)**: 따로 알아보려면 이웃과의 간격이 이심각의 약 **0.4~0.5배**(방사 방향)는 되어야 한다. 접선 방향은 그 **절반쯤**. 이 법칙은 수학적으로 "u = log(1 + E/E2) 축에서 같은 간격"과 똑같다(E2 = 붐빔 절편). 가로 자오선 한쪽 0~100°에 붐비지 않는 자리는 **약 13~16개**(b 0.4~0.5), 너그럽게 잡으면 26개. V1 6 mm 단위로 따로 센 값도 **약 14개**로 맞는다.
- **얼굴 · 표정**: 표정 고르기는 **±15°에서 이미 크게 줄고 ±30°면 거의 못 함**, 겁먹은 얼굴 "있다"만 40°까지. 유명인 얼굴 누구인지(얼굴 약 3°×4°)는 **±16° 언저리**에서 80% 아래로. 움직임 방향은 시야 끝 **약 90°(86~96°)** 까지 된다.
- **주의 용량**: 여러 물체 따라가기는 보통 **4개 안팎(대략 4~5)**, 느리고 멀찍이 떨어지면 8개까지, 빠르면 1개.
- **두 눈 겹침**: 약 120°(눈마다 코 쪽 약 60°), 한쪽 눈만 보는 가장자리 초승달은 한쪽 **약 45~47°**. → 기존 문서 5절.

---

## 1. 겉질 확대 계수 M(E)와 E2

식: `M(E) = M0 / (1 + E/E2)`(mm/°). E2 = 확대가 가운데의 절반으로 주는 이심각. 정면에서 E까지의 겉질 거리는 `δ(E) = M0 · E2 · ln(1 + E/E2)` — 엔진 후보 식의 u와 같은 꼴이다(정규화만 다름).

### 1-1. 해부 · 영상 · 정신물리로 잰 V1 값

| 출처 | E2 (°) | M0 (mm/°) | 방법 | 확인 |
|---|---|---|---|---|
| Horton & Hoyt 1991, *Arch Ophthalmol* 109:816–824 | **0.75** | 23.1 (= 17.3/0.75) | 후두엽 손상 환자의 MRI와 시야 결손 대조(3명) | [V] Strasburger 2011 표 5 · 원문 초록은 못 봄 |
| Duncan & Boynton 2003, *Neuron* | 0.831 | 18.5 | fMRI | [V] 같은 표 |
| Larsson & Heeger 2006, *J Neurosci* | 0.785 | 22.5 | fMRI | [V] 같은 표 |
| Schira, Wade & Tyler 2007, *J Neurophysiol* | 0.77 | 24.9 | fMRI | [V] 같은 리뷰 그림 9 설명 |
| Henriksson 외 2008 | 1.007 | — | fMRI | [V] 같은 표 |
| Slotnick 외 2001 | 0.50 ± 0.08 | 43.4 (리뷰가 과대 추정으로 표시) | 다초점 VEP | [V] 같은 표 |
| Cowey & Rolls 1974 | 1.746 | 8.55 | 정신물리 | [V] 같은 표 |
| Rovamo & Virsu 1979, *Exp Brain Res* | 3.0 | 7.99 | 크기를 맞춘 격자(망막 신경절 밀도 바탕) | [V] 같은 표 |

모두 Strasburger, Rentschler & Jüttner 2011, *J Vision* 11(5):13 리뷰의 표에서 봤다(원 논문 본문은 대부분 안 봄). https://pmc.ncbi.nlm.nih.gov/articles/PMC11073400

### 1-2. 행동 과제별 E2 (같은 리뷰 표 4 + Kurzawski 2023)

| 과제 | E2 (°) | 출처 | 확인 |
|---|---|---|---|
| 버니어(선 어긋남) | 0.62~0.8 | Levi 외 1985 · Beard 외 1997 | [V] 리뷰 표 |
| 란돌트 고리 시력 | 1.0~1.14(사람에 따라 1.8~2.6) | Weymouth 1958 · Virsu 외 1987 | [V] 리뷰 표 |
| 격자 시력 | 2.5~3.0 | Levi 외 1985 · Virsu 외 1987 · Klein & Levi 2001 | [V] 리뷰 표 |
| 글자 시력 | 2.3 | Anstis 1974 | [V] 리뷰 표 |
| 글자 알아보기 | 3.3 | Higgins 외 1996 | [V] 리뷰 표 |
| 시력 일반 | 2.72 | Kurzawski 외 2023이 여러 연구를 묶어 인용 | [V](Kurzawski 본문) · 원 수치 [2차] |
| **붐빔** | **0.45** | 같은 곳(Latham & Whitaker 1996 · Petrov & Meleshkevich 2011 · Song, Levi & Pelli 2014 · Strasburger 2020 인용) | [V](Kurzawski 본문) · 원 수치 [2차] |
| 얼굴 알아보기 | 수치 못 찾음 — "얼굴은 글자보다 크게 키워야 같아진다", 크기만 키워선 안 되고 대비도 올려야 같아짐 | Melmoth 외 2000 *IOVS* · Mäkelä 외 2001 *Vision Res* | [2차](리뷰 · He 2015 인용) · E2 값 [미확인] |

리뷰의 경고: "E2 하나로는 기울기를 정하지 못한다(가운데 값이 같이 있어야 한다)" [V]. 즉 과제마다 E2가 다른 것은 측정 잡음이 아니라 과제가 다른 병목을 재기 때문이다.

### 1-3. 생기는 조건 / 안 맞는 조건

- 맞는 곳: 0~수십 도 안의 V1 지도, 버니어 · 시력 · 붐빔 같은 저수준 과제.
- **안 맞는 곳**: 얼굴 · 복잡한 무늬 분류는 크기를 E2로 키워도 가운데 성능에 못 미친다(Hübner 외 1985, Mäkelä 외 2001; 무늬 분류 학습은 3°에서도 가운데보다 약 6배 느림, Jüttner & Rentschler 2000) [V 리뷰 요약]. 주변시는 "작게 본 가운데"가 아니라 **표상이 더 단순하다**는 것이 리뷰의 결론 [V 초록].
- 대부분의 행동 측정은 0~10°(넓어야 30°) 안이다. **100°까지 늘여 쓰는 것은 외삽**이다(추정).

---

## 2. 붐빔(crowding) — Bouma 법칙

### 2-1. 값

| 내용 | 값 | 출처 | 확인 |
|---|---|---|---|
| Bouma 원래 값: 따로 알아보려면 이웃 간격 ≥ 이심각의 약 절반 | b ≈ 0.5 | Bouma 1970, *Nature* 226:177 | [V] Strasburger 2011 · Pelli & Tillman 2008이 인용 |
| Bouma가 뒤에 고친 값 | b ≈ 0.4 | Andriessen & Bouma 1976 | [V] Kurzawski 2023 본문 인용 |
| 연구들 사이 흩어짐 | 0.1~2.7, **가운데값 0.5, 사분위 0.3~0.7** | Pelli, Palomares & Majaj 2004 표 4 | [V] Strasburger 2011 인용 |
| 대비 · 헷갈림으로 맞춘 값(2·4·6°) | 간격 = 0.7E + 0.3° / 0.625E + 0.48° | Strasburger & Malania(리뷰 인용) | [V] 리뷰 |
| 50명 대규모 측정(5·10°, 시선 추적으로 엿보기 막음) | 맞춘 b = **0.23**(엿보기 허용 시 0.12로 더 작게 나옴). 표준화한 b′(오른쪽 자오선 · 방사): 이 연구 0.24 · Bouma 1970 0.35 · 다섯 연구 기하평균 0.30. 식 `s = b(φ0 + φ)`, E2 = φ0 | Kurzawski, Burchell, Thapa, Winawer, Majaj & Pelli 2023, *J Vision* 23(8):6, doi:10.1167/jov.23.8.6 | [V] 본문 |
| **방사 대 접선** | 접선 간격은 방사의 **0.55배**(Kurzawski 2023), "대략 절반"(Toet & Levi 1992 여섯 명 평균 비 약 2, 사람마다 크게 다름) | Kurzawski 2023 · Toet & Levi 1992 *Vision Res* 32:1349 | Kurzawski [V] · Toet & Levi 수치 [2차] |
| 자오선 차이 | 가로 : 세로 = 0.62(가로 자오선이 덜 붐빔), 아래 : 위 0.79, 오른 : 왼 0.78 | Kurzawski 2023 | [V] 초록 |
| 겉질에서의 붐빔 간격 | V1에서 **약 6 mm**로 이심각과 상관없이 일정 | Pelli & Tillman 2008, *Nat Neurosci* 11:1129 | [V] 본문 |
| 얼굴끼리 붐빔 | 비례 상수 0.34(최대 12°), 크기와 무관 | Martelli, Majaj & Pelli 2005, *J Vision* | [V] Strasburger 2011 요약 |
| 얼굴 대 글자 붐빔 | 이웃 얼굴이 주는 방해(둘째 단계)는 글자보다 약간 **작다**. 얼굴 시폭이 좁은 것은 주로 홀로 있을 때부터 떨어지기 때문 | He, Scholz, Gage, Kallie, Liu & Legge 2015, *J Vision* 15(8):7 | [V] 본문 |

### 2-2. 생기는 조건 / 안 생기는 조건

- 생김: 표적과 이웃이 **닮았을 때** 크다. 닮지 않은 것끼리는 약하다(간격 자체는 같다고 봄) [V Pelli & Tillman].
- 안 생김 · 약함: 이웃이 임계 간격 밖이면 없다. 표적이 혼자 있으면 붐빔이 아니라 시력 한계만 남는다. 가운데(중심와)에서는 임계 간격이 0.04~0.07°로 아주 작다(Toet & Levi, 리뷰 인용 [V]).
- 주의가 붐빔을 줄이는지는 **갈린다**: 줄인다는 연구(Yeshurun & Rashal 2010 등)와 못 찾았다는 연구(Strasburger 2005 등)가 나뉜다 [V Kurzawski 인용 목록].
- 사람마다 b가 두 배 가까이 다르다(측정 신뢰도는 높음) [V Kurzawski].

### 2-3. 한쪽 0~100°에 "따로 알아볼 자리"가 몇 개인가 (셈 · 추정)

Bouma 법칙 `다음 자리 = 이 자리 + b(E + φ0)`를 정면(E = 0)부터 이어 놓으면 `E_n + φ0 = φ0 (1+b)^n` 이 되어 자리 수는

`n = ln((E_max + φ0)/φ0) / ln(1 + b)`

이다. 이것은 **u = log(1 + E/φ0) 축에서 같은 간격으로 놓는 것과 똑같다** — 엔진 후보 식의 꼴이 붐빔 법칙 그 자체이고, 그때 E2 = φ0이다.

E_max = 100°, φ0 = 0.45°(붐빔 E2)로 셈:

| b | 한쪽 자리 수 | 1° 바깥만 |
|---|---|---|
| 0.5 (Bouma 원래) | **13** | 10~11 |
| 0.4 (Bouma 수정) | **16** | 12~13 |
| 0.3 (다섯 연구 기하평균) | 21 | 16 |
| 0.23 (Kurzawski 맞춤) | 26 | 20 |

다른 길로 맞춰 보기: Horton & Hoyt 값으로 0~100° V1 길이 = 17.3 × ln(1 + 100/0.75) ≈ 85 mm, 붐빔 간격 6 mm로 나누면 **약 14개**. 두 셈이 13~16에서 만난다.

주의(약한 곳): ① 이 b들은 대부분 **작은 글자**로 1~10°(일부 30°)에서 잰 것. 100°까지 같은 법칙이 서는지는 측정이 없다(외삽). ② 엔진 생물은 2차원 평면에 있으므로 방위 칸 사이 간격은 방사 방향이다 — 접선 값(절반)은 쓸 일이 거의 없다. ③ 사람 몸처럼 큰 물체는 제 크기가 임계 간격보다 크면 붐빔 대신 겹침 · 가림이 먼저 문제다.

---

## 3. 주변에서 얼굴 · 표정 · 움직임 알아보기

표정 고르기(Smith & Rossit 2018)와 겁먹은 얼굴 검출 40° · 64%(Bayle 외 2011)는 **기존 문서 5절**에 있다. 여기에는 새로 본 것만.

| 내용 | 값 | 조건 | 출처 | 확인 |
|---|---|---|---|---|
| 유명인 얼굴 26개 중 누구인지(홀로) | 그림에서 읽으면 80% 문턱이 **약 ±5칸 ≈ ±16~17°**, ±7칸(≈23°)에서 70% 언저리. 글자는 같은 범위에서 98% 넘게 유지 | 얼굴 상자 2.86°×3.9°, 칸 간격 3.32°, 40 cm, 대비 낮음(RMS 0.18), 두 눈 | He 외 2015, *J Vision* 15(8):7 | [V] 그림 2A(눈대중 읽기) |
| 얼굴 알아보기는 16°까지 크게 안 떨어진다(붐빔이 적을 때) | 16° | — | McKone 2004(다른 논문 인용) · Louie, Bressler & Whitney 2007 | [2차] |
| 표정 분류 8°에서 문턱 60~120% 오름, 기쁨만 예외 | 8° | 띠 거른 얼굴 | Goren & Wilson 2008 | [V] Strasburger 2011 요약 |
| 얼굴 · 동물 · 탈것 고르기에서 얼굴이 빠른 것이 **80°까지** 유지(붐빈 장면에서도) | 10~80° | — | Boucart 외 2016, *J Vision* 16:10 | [2차](초록 일부만 봄 · 정확도 [미확인]) |
| 동물 있음/없음 사진 고르기 | 가운데 93% → 13° 89.8% → 44.5° 76.1% → 57.5° 71.2% → **70.5° 60.5%**(우연 50%) | 사진 20°×29° | Thorpe 외 2001, *Eur J Neurosci* | [V] 리뷰 요약 · 수치는 검색 요약과 일치 |
| 점광 보행자(사람 몸 움직임)는 주변에서도 잘 알아봄, 잡음 속에선 주변일수록 못함 | 이심각 한계 수치 못 찾음 | — | Thompson, Hansen, Hess & Troje 2007, *J Vision* 7(10):12 | [2차](초록) |
| 15°의 점광 보행자(4°×7.4°): 잡음 견디는 문턱이 가운데보다 뚜렷이 나쁨 | 15° | — | Sepulveda 외 2020, *J Vision* 20(5):8 | [V] 본문 |
| 주변의 생물학적 움직임은 크기를 키워도 가운데만 못함 | — | — | Ikeda, Blake & Watanabe 2005, *Vision Res* 45 | [2차](제목 · 인용) |
| **움직임 방향을 가를 수 있는 시야 끝(귀 쪽)** | 평균 **89.7~90.8°**, 사람마다 **약 86~96°**, 재측정 상관 0.85 | 움직이는 가버 무늬, 2지 강제 선택, 18명 | Veto, Thomas, Alexander, Wemyss & Mollon 2020, *Proc R Soc B* 287:20200607 | [V] 본문 |
| 시야 끝은 "보초" — 갑작스런 움직임 · 깜박임만 보이고 시선을 그쪽으로 끌어옴. 낮은 공간 주파수의 움직임만 보임 | — | — | 같은 곳(서론, 옛 문헌 인용) | [V] 서론 문장 |

### 생기는 조건 / 안 생기는 조건

- 얼굴 · 표정은 **가깝고 커야**(위 실험들 얼굴 3~10°, 1~2 m 앞) 주변에서 버틴다. 같은 이심각이라도 멀어서 작으면 못 읽는다.
- 대비가 낮으면 주변 얼굴 알아보기가 크기보다 대비에서 먼저 무너진다(Mäkelä 2001) [V 리뷰].
- 잡음 · 어수선함 속에서는 주변의 몸 움직임 알아보기가 먼저 무너진다(Thompson 2007) [2차].
- 기쁜 얼굴만 주변에서 잘 버틴다(입 모양 하나로 됨). **아픈 · 겁먹은 얼굴은 빨리 떨어진다**(기존 문서 5절) [V].

---

## 4. 주의 용량 — 한 번에 몇 개를 따라가나

| 내용 | 값 | 출처 | 확인 |
|---|---|---|---|
| 똑같은 물체 10개 가운데 표적을 따라가기 | **최대 5개까지 약 85%** | Pylyshyn & Storm 1988, *Spatial Vision* 3:179–197 | [2차](Shooner 외 2010이 인용) · 원문 못 봄 |
| 흔히 인용되는 한계 | 약 4개 | 여러 후속 연구 | [2차] |
| 속도에 따라 바뀜: **느리면 8개까지, 빠르면 1개** | — | Alvarez & Franconeri 2007, *J Vision* 7(13):14 | [2차](초록 문장 · 검색 요약) |
| 정해진 칸이 아니라 점차 떨어짐 — 실효 따라가는 수 4.6~6.3(네 명) | — | Shooner, Tripathy, Bedell & Öğmen 2010, *J Vision* 10(6):8 | [V] 본문 |
| 한 번 눈길에 알아보는 글자(시폭) | 약 10자(양쪽 5자씩, 80% 이상) | Legge, Mansfield & Chung 2001(He 2015 인용) | [2차] |
| 붐비지 않는 시폭(글자) | 사람마다 3~9자 | Pelli & Tillman 2008 | [V] |

갈리는 점: "고정된 칸 4개(FINST · 물체 파일)"설과 "나눠 쓰는 자원"설이 경쟁한다. 후자 쪽 근거(속도 · 간격에 따라 1~8)가 최근 많다 [V Shooner · 2차 Alvarez].

안 생기는 조건: 물체가 빠르거나 서로 붙어 있으면 따라가는 수가 1~2로 준다(간격이 좁으면 붐빔과 겹침).

---

## 5. 두 눈 겹침 · 한쪽 눈 초승달

기존 문서 5절 그대로: 두 눈 합친 가로 시야 약 214°(Traquair 1927, Strasburger 2011의 2024 정정 [V]), 눈마다 귀 쪽 약 107°, 코 쪽 약 60°[2차] → 겹침 **약 120°**(교과서는 114~120°, 측정법에 따라 105~120°)[2차], 한쪽 눈만 보는 초승달 = 107 − 60 ≈ **47°**(교과서 "약 45°")[2차]. 이번에도 1차 측정 논문은 못 찾았다[미확인]. 초승달 바깥 끝(약 86~96°)에서 움직임 방향을 가를 수 있다는 것은 3절 Veto 2020 [V].

---

## 6. 꿈틀에 옮긴다면 (제안일 뿐)

칸 경계는 한쪽 4칸(8칸을 좌우로 나눈다고 가정), E_max = 100°일 때 `E_k = E2 · ((1 + E_max/E2)^(k/4) − 1)` 로 셈:

| E2 | 근거 | 한쪽 칸 경계(°) |
|---|---|---|
| 0.45 | 붐빔 | 0 · 1.3 · 6.3 · 25.5 · 100 |
| 0.75 | V1 해부(Horton & Hoyt) | 0 · 1.8 · 7.9 · 28.8 · 100 |
| 2.7 | 시력 · 글자 시력 | 0 · 4.0 · 14.0 · 38.6 · 100 |
| 3.0 | Rovamo & Virsu | 0 · 4.3 · 14.6 · 39.5 · 100 |

- E2를 0.45~0.75로 잡으면 "사람 겉질 그대로"지만 가운데 칸이 ±1.3~1.8°로 아주 좁다. 사람은 이 좁은 가운데를 초당 약 3번의 눈 도약으로 메운다(기존 문서 5절). 엔진 한 스텝이 길면 이 메움이 이미 그 안에 들어 있다고 봐야 한다(추정).
- E2 ≈ 2.7이면 안쪽 두 칸(±14°)이 "표정 · 얼굴 누구인지를 읽는 범위(±15~16°)"와, 셋째 칸(14~39°)이 "겁먹은 얼굴이 있다는 것만 아는 범위(~40°)"와, 바깥 칸(39~100°)이 "있음 · 움직임만 보이는 범위(~90°)"와 거의 겹친다. **이 맞아떨어짐은 제가 맞춰 본 것이지 측정이 아니다.**
- 붐빔 자리 수(한쪽 13~16)에 견주면 한쪽 4칸은 사람 해상도의 약 1/3~1/4. 주의 용량(4개 안팎)에 견주면 8칸 전부가 "동시에 따로 알아봄"이라는 건 사람보다 넉넉하다. 즉 8칸은 붐빔 해상도와 주의 용량 사이에 있다(추정).

---

## 출처 목록

- Kurzawski JW, Burchell A, Thapa D, Winawer J, Majaj NJ, Pelli DG (2023) The Bouma law accounts for crowding in 50 observers. *J Vision* 23(8):6. https://doi.org/10.1167/jov.23.8.6
- Strasburger H, Rentschler I, Jüttner M (2011) Peripheral vision and pattern recognition: a review. *J Vision* 11(5):13. https://pmc.ncbi.nlm.nih.gov/articles/PMC11073400
- Pelli DG, Tillman KA (2008) The uncrowded window of object recognition. *Nat Neurosci* 11:1129–1135. https://pmc.ncbi.nlm.nih.gov/articles/PMC2772078
- Horton JC, Hoyt WF (1991) The representation of the visual field in human striate cortex: a revision of the classic Holmes map. *Arch Ophthalmol* 109:816–824. https://pubmed.ncbi.nlm.nih.gov/2043069/
- Rovamo J, Virsu V (1979) An estimation and application of the human cortical magnification factor. *Exp Brain Res* 37:495–510. (리뷰 표로만 봄)
- Toet A, Levi DM (1992) The two-dimensional shape of spatial interaction zones in the parafovea. *Vision Res* 32:1349–1357. https://doi.org/10.1016/0042-6989(92)90227-A
- He Y, Scholz JM, Gage R, Kallie CS, Liu T, Legge GE (2015) Comparing the visual spans for faces and letters. *J Vision* 15(8):7. https://doi.org/10.1167/15.8.7
- Veto P, Thomas PBM, Alexander P, Wemyss TA, Mollon JD (2020) 'The last channel': vision at the temporal margin of the field. *Proc R Soc B* 287:20200607. https://doi.org/10.1098/rspb.2020.0607
- Sepulveda JA, Anderson AJ, Wood JM, McKendrick AM (2020) Differential aging effects in motion perception tasks for central and peripheral vision. *J Vision* 20(5):8. https://pmc.ncbi.nlm.nih.gov/articles/PMC7409591
- Thompson B, Hansen BC, Hess RF, Troje NF (2007) Peripheral vision: good for biological motion, bad for signal noise segregation? *J Vision* 7(10):12. https://doi.org/10.1167/7.10.12
- Boucart M 외 (2016) Finding faces, animals, and vehicles in far peripheral vision. *J Vision* 16:10. (초록 일부만)
- Shooner C, Tripathy SP, Bedell HE, Öğmen H (2010) High-capacity, transient retention of direction-of-motion information for multiple moving objects. *J Vision* 10(6):8. https://pmc.ncbi.nlm.nih.gov/articles/PMC3248821
- Pylyshyn ZW, Storm RW (1988) Tracking multiple independent targets: evidence for a parallel tracking mechanism. *Spatial Vision* 3:179–197. (인용으로만 봄)
- Alvarez GA, Franconeri SL (2007) How many objects can you track? Evidence for a resource-limited attentive tracking mechanism. *J Vision* 7(13):14. (초록 문장으로만 봄)
