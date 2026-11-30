#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""coocboundary_blind.py — §7.153 P4 语言层边界：共现统计在适配器（首跑）。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "coocboundary")


def run(text, env_extra=None):
    os.makedirs(W, exist_ok=True)
    for f in ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
              "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            subprocess.run(["cp", "-f", src, W], check=False)
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    inp = ("::notepad off\n::char off\n::hypo cache off\n::rel analogy off\n"
           "::rel analogy solver off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    ad = open(os.path.join(ROOT, "adapter.h"), encoding="utf-8").read()
    ag = open(os.path.join(ROOT, "agent.h"), encoding="utf-8").read()
    ir = open(os.path.join(ROOT, "ir.h"), encoding="utf-8").read()
    on = run("猫 属于 动物\n猫 属于 动物 吗\n::safe\n::rel 猫\n")
    off = run("猫 属于 动物\n猫 属于 动物 吗\n::safe\n::rel 猫\n", {"AIP_NOCOOC": "1"})
    checks = [
        ("共现在适配器（实现+消融口）", "adapter_observe_pair" in ad and "AIP_NOCOOC" in ad),
        ("核不再直接调 ai_learn_pair", "ai_learn_pair" not in ag and "ai_learn_pair" not in ir),
        ("默认：感知档照记", "感知=2" in on),
        ("消融 AIP_NOCOOC：感知=0", "感知=0" in off),
        ("语义答案不受消融影响", "对 ， 猫 -[属于]-> 动物" in on and
                                   "对 ， 猫 -[属于]-> 动物" in off),
        ("关系边仍在（语义读只看关系位）", "猫 --[属于]--> 动物" in on and
                                         "猫 --[属于]--> 动物" in off),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 语言层边界首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
