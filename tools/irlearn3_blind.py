#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irlearn3_blind.py — v0.11c：留出验证/反例修正（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irlearn3")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt", "relations.schema")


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
    rej = run("::glearn revise Q | + a,b ; + c,d ; - e || + e,f\n")
    acc = run("::glearn revise Q | + a,b ; - c || + a,c\n")
    off = run("::glearn revise Q | + a,b ; - c || + a,c\n", {"AIP_NOLEARN": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::glearn revise Q | + a,b ; + c,d ; - e || + e,f\n")
    checks = [
        ("留出否决", "status=rejected" in rej and "not e(x)" in rej),
        ("留出数", "holdout=1" in rej),
        ("修正无解", "status=revised rule=none" in rej),
        ("接受", "status=accepted rule=Q(x) :- a(x)" in acc),
        ("不伪造接受", "status=accepted" not in rej),
        ("消融", "关（AIP_NOLEARN=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == rej),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irlearn3 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
