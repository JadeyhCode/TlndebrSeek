#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irquad_blind.py — v0.11pre 硬门槛：二次求根符号推导（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irquad")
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
    out = run("::gquad derive\n::gquad check 1 -3 2\n::gquad check 1 0 1\n::gquad check 0 2 1\n")
    off = run("::gquad derive\n", {"AIP_NOQUAD": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("推导", "status=derived" in out),
        ("尝试", "try=factor" in out and "try=complete_square" in out and "dead_end=factor" in out),
        ("边条件", "condition=a!=0, b*b-4*a*c>=0" in out),
        ("归一", "x^2 + (b/a)*x + (c/a) = 0" in out),
        ("配方", "(x + b/(2*a))^2" in out),
        ("开方/移项", "±sqrt" in out and "-b/(2*a)" in out),
        ("验证", "validated=4/4" in out),
        ("数值根", "roots=2,1" in out),
        ("反例", "discriminant_negative" in out and "a_zero" in out),
        ("消融/语义", "关（AIP_NOQUAD=1" in off and "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irquad 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
