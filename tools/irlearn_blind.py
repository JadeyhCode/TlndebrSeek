#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irlearn_blind.py — v0.11c：布尔规则归纳（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irlearn")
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
    good = run("::glearn induce Q | + a,b ; + a,c ; - b\n")
    bad = run("::glearn induce Q | + a,b ; + a,c ; - a\n")
    off = run("::glearn induce Q | + a ; - b\n", {"AIP_NOLEARN": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::glearn induce Q | + a,b ; + a,c ; - b\n")
    checks = [
        ("归纳", "status=induced" in good),
        ("规则", "Q(x) :- a(x)" in good),
        ("例数", "pos=2 neg=1" in good),
        ("无一致", "status=unknown reason=no_consistent_hypothesis" in bad),
        ("不硬猜", "status=induced" not in bad),
        ("消融", "关（AIP_NOLEARN=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == good),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irlearn 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
