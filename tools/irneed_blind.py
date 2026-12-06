#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irneed_blind.py — v0.11pre：需求驱动 → 二次推导（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irneed")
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
    out = run("::gneed quadratic\n")
    off = run("::gneed quadratic\n", {"AIP_NONEED": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("缺口", "gap=求根公式未入库" in out),
        ("子目标", "subgoals=归一;配方;开方;移项" in out),
        ("死路", "factor:no_general_factor" in out),
        ("配方引理", "complete_square:ok" in out),
        ("符号推导", "[gquad] 3 配方" in out),
        ("独立验证", "validated=4/4" in out),
        ("消融", "关（AIP_NONEED=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irneed 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
