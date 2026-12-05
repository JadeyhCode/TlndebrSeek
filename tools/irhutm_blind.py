#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irhutm_blind.py — v0.10h：UTM 解释器首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irhutm")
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
    inc = run("::gutm run q0,0,1,R,q0 000 max=5\n")
    budget = run("::gutm run q0,0,1,R,q0 000 max=1\n")
    alt = run("::gutm run q0,0,1,R,q1;q1,1,0,L,q0 0 max=5\n")
    halt = run("::gutm run q9,0,1,R,q9 0 max=5\n")
    off = run("::gutm run q0,0,1,R,q0 0\n", {"AIP_NOUTM": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gutm run q0,0,1,R,q0 000 max=5\n")
    checks = [
        ("按表执行", "halt=1 steps=3" in inc and "tape=111" in inc),
        ("步数预算", "halt=0 steps=1" in budget),
        ("换表换机器", "halt=1" in alt and "tape=1" in alt),
        ("无规则停机", "halt=1 steps=0" in halt and "tape=0" in halt),
        ("状态/头", "state=q" in inc and "head=3" in inc),
        ("消融", "关（AIP_NOUTM=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == inc),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irhutm 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
