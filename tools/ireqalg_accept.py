#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ireqalg_accept.py — v0.10c 验收：多项式规范化 + 系数证明（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "ireqalg2")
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
    sq = run("::galg prove (x+1)^2 = x^2+2*x+1\n")
    bad = run("::galg prove (x+1)^2 = x^2+1\n")
    cube = run("::galg prove (x+1)^3 = x^3+3*x^2+3*x+1\n")
    uns = run("::galg prove 1/x = x^-1\n")
    roots = run("::galg roots 1 -3 2\n")
    off = run("::galg prove x = x\n", {"AIP_NOALG": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::galg prove (x+1)^2 = x^2+2*x+1\n")
    checks = [
        ("平方差/完全平方", "prove=1" in sq and "step compare coefficients = equal" in sq),
        ("错误恒等拒绝", "prove=0" in bad and "differ" in bad),
        ("三次恒等", "prove=1" in cube and "x^3" in cube),
        ("不支持 unknown", "prove=unknown reason=unsupported" in uns),
        ("证明步", "step normalize lhs" in sq and "step normalize rhs" in sq),
        ("求根", "roots=2" in roots),
        ("消融", "关（AIP_NOALG=1" in off),
        ("语义/确定", "对 ， 猫 -[属于]-> 动物" in sem and det == sq),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> ireqalg 验收：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
