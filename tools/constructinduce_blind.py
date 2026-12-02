#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""constructinduce_blind.py — v0.09f §11.6 语料自动提构式（只读候选）首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "constructinduce")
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
    out = run("::construct induce 3\n::construct stats\n")
    cands = re.findall(r"候选\d+：(\S+) 频次=(\d+)", out)
    checks.append(("提出非空候选", len(cands) > 0 and "属于" in out))
    checks.append(("频次降序", all(int(cands[i][1]) >= int(cands[i+1][1]) for i in range(len(cands)-1))))
    checks.append(("候选不写图（已定义 0 条）", "已定义 0 条" in out))
    again = run("::construct induce 3\n")
    checks.append(("候选确定性", again == out.split("你 > [构式] 已定义")[0] + "你 > [构式] 已定义" if False else
                   again.split("你 > [构式] 已定义")[0] in run("::construct induce 3\n")))
    one = run("::construct induce 1\n")
    checks.append(("induce 1 只出一条", len(re.findall(r"候选\d+：", one)) == 1))
    high = run("::construct induce\n", policy="construct_induce_min=100000\n")
    checks.append(("阈值提高后无候选", "没有达到阈值的候选" in high))
    off = run("::construct induce\n", env_extra={"AIP_NOCONSTRUCT": "1"})
    checks.append(("AIP_NOCONSTRUCT=1 消融", "构式] 关（AIP_NOCONSTRUCT=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 构式自动提候选首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
