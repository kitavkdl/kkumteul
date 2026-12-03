"""실행 기록에 남기는 지시문 전문 — 개체 · 채점자가 받는 글 그대로(설계 노트 2-14 ⑤).

코드가 바뀌면 지시문을 다시 지어낼 수 없으므로 실행 폴더에 글 자체를 남긴다. `id`는 모델이
보는 글(시스템 지시문 · 본보기 물음 · 끝 물음 · 답의 칸)의 지문이다 — 물음의 틀을 고치면
바뀐다. 본보기 물음은 고정한 상태에서 지은 것이라 실제 놀이의 물음과 내용은 다르다(날마다
받은 물음 글은 마을 기록의 줄마다 따로 남는다). 다시 보내는 횟수는 모델이 보는 글이 아니라
지문 밖이다.
"""
import hashlib
import json
from dataclasses import replace

from . import prompts, seam_controls, seam_grade, seam_prompts
from .seam_world import layout, make_sky

SAMPLE_NOTE, SAMPLE_SAY = "(본보기 공책)", "(본보기 말)"
LOST_REQUEST = ("답을 못 받은 요청(오류 응답 · 시간 초과 · 끊김)만 같은 글 그대로 다시 보낸다. "
                "다시 보낸 것도 호출로 센다.")


def fingerprint(obj):
    text = json.dumps(obj, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def _sample(req):
    # 앞 주고받음은 있을 때만 싣는다 — 없는 요청의 종이(옛 지문)가 안 바뀌게
    prior = getattr(req, "prior", None)
    return {"user": req.user, "options": req.options, "fields": req.fields,
            **({"prior": [list(p) for p in prior]} if prior is not None else {})}


def _sheet(seen, broken_answer, retries):
    # 깨진 답을 다루는 규칙은 놀이를 바꾸므로 지문에 든다. 다시 보내는 횟수는 지문 밖이다
    return {"id": fingerprint({**seen, "broken_answer": broken_answer}), **seen,
            "resend": {"broken_answer": broken_answer, "lost_request": LOST_REQUEST,
                       "max_resends": retries}}


def symbol_sheet(cfg, pool, retries=0):
    """기호 판 — 시스템 지시문과 건네는 쪽 · 받는 쪽 · 닮은 것 물음의 본보기."""
    cfg = replace(cfg, seed=0, scramble=False)
    K, W = cfg.n_objects, cfg.n_symbols
    memory = [{"role": "speak", "object": 0, "symbol": 0, "picked": 0, "ok": True},
              {"role": "listen", "object": 1 % K, "symbol": 1 % W, "picked": 0, "ok": K == 1}]
    reqs = {"speak": prompts.speak_request(cfg, pool, 0, memory, list(range(W)), 0, "sample"),
            "listen": prompts.listen_request(cfg, pool, 0, memory, list(range(K)), 0, "sample"),
            "resemble": prompts.resemble_request(cfg, pool, memory, 0, "sample")}
    seen = {"kind": "symbols", "system": prompts.SYSTEM,
            "banned_words": list(prompts.BANNED_WORDS),
            "samples": {k: _sample(r) for k, r in reqs.items()}}
    return _sheet(seen, "목록 밖의 답은 무효로 세고 그 만남은 실패로 적는다. 다시 묻지 않는다, "
                        "기억에도 안 남긴다.", retries)


def seam_sheet(cfg, retries=0):
    """이음매 판 — 시스템 지시문(모든 팔 · 씨앗에 같다)과 날마다의 물음 · 끝 물음의 본보기."""
    cfg = replace(cfg, arm="none", seed=0)
    lay, sky = layout(cfg), make_sky(cfg)
    other = 1 % cfg.n_agents
    at, day = lay["starts"][0], min(1, cfg.n_days - 1)
    history = [seam_prompts.observe(cfg, sky, 0, at, None)]
    heard = [{"agent": other, "at": list(lay["starts"][other]), "text": SAMPLE_SAY}]
    places = seam_prompts.basket_places(cfg, at)      # 곁 밭에 거는 판 — 본보기 바구니의 자리
    asked = seam_prompts.day_request(cfg, sky, day, 0, at, 0, history, SAMPLE_NOTE, heard,
                                     places[0] if places else None)
    finals = seam_prompts.final_requests(cfg, 0, at, history, SAMPLE_NOTE, heard)
    seen = {"kind": "seam", "system": seam_prompts.system_text(cfg),
            "final_questions": list(seam_prompts.FINAL_QUESTIONS),
            "fields": list(seam_prompts.fields_of(cfg)),
            "banned_words": list(seam_prompts.BANNED_WORDS),
            "samples": {"day": _sample(asked),
                        **{f"final{k + 1}": _sample(r) for k, r in enumerate(finals)}}}
    return _sheet(seen, "답의 꼴이 깨지면 무효로 세고 그날은 머묾 · 바구니 없음 · 말 없음으로 "
                        "적는다. 다시 묻지 않는다, 공책은 그대로 둔다.", retries)


def rubric_sheet():
    """채점 기준 — 기준 글 · 답의 칸 · 물음의 틀 · 양성 대조 글과 바라는 칸. `id`가 기준의 지문이다."""
    lay = {"x": list(seam_controls.CONTROL_X), "x2": list(seam_controls.CONTROL_X2)}
    sample = seam_grade.grade_request("(가릴 글)", lay, {})
    seen = {"kind": "seam-rubric", "system": seam_grade.SYSTEM,
            "fields": seam_grade.GRADE_FIELDS, "sample": {"user": sample.user},
            "controls": [list(c) for c in seam_controls.CONTROLS],
            "control_wants": seam_controls.control_wants(),
            "broken_answer": "꼴이 깨진 채점 답은 무효로 세고 다시 묻지 않는다(퍼짐 셈도 같다)."}
    return {"id": fingerprint(seen), **seen, "resend": {"lost_request": LOST_REQUEST}}
