"""기호 판 지표."""


def success_by_round(log):
    return [sum(it["ok"] for it in rnd) / len(rnd) for rnd in log["rounds"]]


def final_success(log, window):
    its = [it for rnd in log["rounds"][-window:] for it in rnd]
    return sum(it["ok"] for it in its) / len(its)
