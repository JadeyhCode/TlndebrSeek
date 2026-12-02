#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mergebudget_blind.py — v0.09e §10.7 合并双预算（条数 + 累计增益）首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "mergebudget")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
         "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, exist_ok=True)
    for f in FILES:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy2(src, W)


def run(text, env_extra=None, policy=None):
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    if policy is not None:
        with open(os.path.join(W, "policy.txt"), "w", encoding="utf-8") as f:
            f.write(policy)
    inp = ("::notepad off\n::char off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def plan_count(out):
    m = re.search(r"计划合并 (\d+) 条，预计增益 (\d+)", out)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def main():
    prep()
    checks = []
    base = run("::merge batch 6\n")
    n0, g0 = plan_count(base)
    checks.append(("默认无增益上限", "增益上限 0" in base and n0 and n0 > 0 and g0 > 0
                   and "增益上限截断" not in base))
    small = run("::merge batch 6\n", policy="merge_batch_gain_max=100\n")
    n1, g1 = plan_count(small)
    checks.append(("增益上限 100 截断", "增益上限截断" in small and n1 == 1 and g1 <= 100))
    mid = run("::merge batch 6\n", policy="merge_batch_gain_max=1000\n")
    n2, g2 = plan_count(mid)
    checks.append(("增益上限 1000 部分保留", n2 is not None and 1 < n2 <= 6 and g2 <= 1000))
    again = run("::merge batch 6\n", policy="merge_batch_gain_max=1000\n")
    checks.append(("计划确定性（两次一致）", again == mid))
    applied = run("::merge batch 6 --apply\n::merge replay\n", policy="merge_batch_gain_max=100\n")
    checks.append(("执行也受增益上限（只 1 条）", "回放：图里 1 条合并标记" in applied))
    off = run("::merge batch 6\n", env_extra={"AIP_NOMERGE": "1"})
    checks.append(("AIP_NOMERGE=1 消融", "合并] 关（AIP_NOMERGE=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 合并双预算首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
