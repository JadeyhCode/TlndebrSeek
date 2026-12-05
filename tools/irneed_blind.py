#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irneed_blind.py — v0.11pre：缺口/子目标/尝试/引理首跑（8 项）。"""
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
    out = run("::gneed quadratic\n::gneed quadratic\n::gneed stats\n")
    off = run("::gneed quadratic\n", {"AIP_NONEED": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("缺口", "缺口：求根公式未入库" in out),
        ("子目标", "子目标：" in out),
        ("死路", "因式分解" in out and "死路" in out),
        ("配方", "配方" in out and "(x + b/(2a))^2" in out),
        ("开方/整理", "± sqrt" in out and "x = -b/(2a)" in out),
        ("验证", "validated=1" in out and "residual" not in out),
        ("引理缓存", "cached=1" in out),
        ("消融/语义", "关（AIP_NONEED=1" in off and "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irneed 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
