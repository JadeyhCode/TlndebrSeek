#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irubound_blind.py — v0.11f：anytime 预算-质量曲线（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irubound")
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
    out = run("::ganytime curve f(f(a)) => a | f(?x) => ?x maxbudget=8\n")
    off = run("::ganytime curve f(a) => a | f(?x) => ?x maxbudget=4\n", {"AIP_NOANYTIME": "0"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::ganytime curve f(f(a)) => a | f(?x) => ?x maxbudget=8\n")
    checks = [
        ("小预算失败", "budget=1 found=0 reason=budget" in out),
        ("预算 2 找到", "budget=2 found=1 depth=2" in out),
        ("最佳深度", "best_depth=2" in out),
        ("单调", "monotone=1" in out),
        ("多档", out.count("ganytime") >= 4),
        ("消融", "关（AIP_NOANYTIME=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == out),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irubound 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
