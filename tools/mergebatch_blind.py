#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mergebatch_blind.py — v0.09e §10.5 批量合并计划/预算/确定性首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "mergebatch")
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


def main():
    prep()
    checks = []
    out = run("::merge batch\n")
    checks.append(("计划非空且报预算", "预算 8 条" in out and "阈值 32" in out and "计划合并" in out))
    checks.append(("计划不执行（无标记/日志）",
                   "回放：图里 0 条合并标记" in run("::merge replay\n") and
                   not os.path.isfile(os.path.join(W, "_t", "merge.tsv"))))
    cap = run("::merge batch 100\n")
    checks.append(("请求超预算被截", "超过预算" in cap and "截到 8" in cap))
    three = re.findall(r"^\s+\d+\. [0-9a-f]{4} 增益=", run("::merge batch 3\n"), re.M)
    checks.append(("batch 3 只出三条", len(three) == 3))
    again = run("::merge batch 3\n")
    checks.append(("计划确定性（两次一致）", again == run("::merge batch 3\n")))
    high = run("::merge batch 3\n", policy="merge_min_freq=100000\n")
    checks.append(("阈值提高后空计划", "没有达到阈值的候选" in high))
    off = run("::merge batch 3\n", env_extra={"AIP_NOMERGE": "1"})
    checks.append(("AIP_NOMERGE=1 消融", "合并] 关（AIP_NOMERGE=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 批量合并计划首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
