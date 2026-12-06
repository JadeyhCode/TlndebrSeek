#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irlearncv_blind.py — v0.11c：自动留一交叉验证（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irlearncv")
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
    out = run("::glearn cv Q | + a,b ; + a,c ; - b\n")
    fail = run("::glearn cv Q | + a,b\n")
    off = run("::glearn cv Q | + a,b ; - c\n", {"AIP_NOLEARN": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::glearn cv Q | + a,b ; + a,c ; - b\n")
    checks = [
        ("折数", "folds=3" in out),
        ("准确率", "acc=1.00" in out),
        ("训练失败", "train_fail=0" in out),
        ("自动留出", "correct=3" in out),
        ("小样本失败", "train_fail=1" in fail),
        ("消融", "关（AIP_NOLEARN=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == out),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irlearncv 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
