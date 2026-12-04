#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rw_blind.py — v0.10a 第三刀：行为重写首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "rw")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True); os.makedirs(W, exist_ok=True)
    for f in FILES:
        s = os.path.join(ROOT, f)
        if os.path.isfile(s): shutil.copy2(s, W)


def run(text, env=None):
    e = dict(os.environ)
    if env: e.update(env)
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=(text.rstrip("\n") + "\n::quit\n").encode(),
                       capture_output=True, cwd=W, timeout=120, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    var = run("::grw apply ?x 喜欢 ?y => ?y 被 ?x 喜欢 = 猫 喜欢 鱼\n")
    lit = run("::grw apply 猫 喜欢 鱼 => 鱼 被 猫 喜欢 = 猫 喜欢 鱼\n")
    no = run("::grw apply ?x 喜欢 ?y => ?y 被 ?x 喜欢 = 猫 讨厌 鱼\n")
    unbound = run("::grw apply ?x 喜欢 ?y => ?z 被 ?x 喜欢 = 猫 喜欢 鱼\n")
    wild = run("::grw apply ?x 喜欢 ?y => _ 被 ?x 喜欢 = 猫 喜欢 鱼\n")
    cost = run("::grw apply ?x 喜欢 ?y => ?y 被 ?x 喜欢 = 猫 喜欢 鱼 cost=7\n")
    off = run("::grw apply ?x 喜欢 ?y => ?y 被 ?x 喜欢 = 猫 喜欢 鱼\n", {"AIP_NORW": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("变量展开", "match=1" in var and "out=鱼 被 猫 喜欢" in var),
        ("字面替换", "match=1" in lit and "out=鱼 被 猫 喜欢" in lit),
        ("不匹配", "match=0" in no and "no_match" in no),
        ("未绑定拒绝", "reason=unbound" in unbound),
        ("RHS 通配拒绝", "reason=bad_pat" in wild),
        ("代价", "cost=7" in cost),
        ("消融", "关（AIP_NORW=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> grw 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
