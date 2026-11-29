"""기호 목록 — 모음 없는 자음 세 글자(낱말 · 흔한 약어가 아니게)."""
import random

CONSONANTS = "bcdfghjklmnpqrstvwxz"
COMMON = {"tmp", "xml", "css", "www", "pdf", "gps", "dvd", "sql", "rgb", "cpu",
          "gpu", "jpg", "png", "mph", "kph", "btw", "nvm", "pls", "thx", "brb",
          "lmk", "std", "src", "mgr", "ltd", "pkg", "msg", "txt", "cmd", "ctl"}


def make_pool(n, seed):
    rng = random.Random(f"pool|{seed}")
    pool = []
    while len(pool) < n:
        s = "".join(rng.sample(CONSONANTS, 3))
        if s not in COMMON and s not in pool:
            pool.append(s)
    return pool
