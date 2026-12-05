#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irlearn2_blind.py — v0.11c：学习曲线/过拟合暴露（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irlearn2")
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
    out = run("::glearn curve Q | + a,b ; + c,d ; - e\n")
    off = run("::glearn curve Q | + a,b ; + c,d ; - e\n", {"AIP_NOLEARN": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::glearn curve Q | + a,b ; + c,d ; - e\n")
    checks = [
        ("曲线两条", out.count("curve k=") == 2),
        ("k=1 过拟合", "curve k=1 rule=a(x) acc=0.67" in out),
        ("k=2 覆盖", "curve k=2" in out and "acc=1.00" in out),
        ("规则变化", "k=1 rule=a(x)" in out and "k=2 rule=" in out and "k=2 rule=a(x)" not in out),
        ("训练准确率", "acc=" in out),
        ("消融", "关（AIP_NOLEARN=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == out),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irlearn2 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
