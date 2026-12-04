#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gcore_blind.py — v0.10a 第一刀：统一类型层首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "gcore")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, exist_ok=True)
    for f in FILES:
        s = os.path.join(ROOT, f)
        if os.path.isfile(s):
            shutil.copy2(s, W)


def run(text, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=(text.rstrip("\n") + "\n::quit\n").encode(),
                       capture_output=True, cwd=W, timeout=120, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    kinds = run("::gcore kinds\n")
    stats = run("::gcore stats\n")
    stats2 = run("::gcore stats\n")
    ref1 = run("::gcore ref concept 1\n")
    ref0 = run("::gcore ref proof 0\n")
    bad = run("::gcore ref nonsense 1\n")
    off = run("::gcore stats\n", {"AIP_NOGCORE": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("8 类", all(("%d=" % i) in kinds for i in range(8)) and "proof" in kinds),
        ("只读计数", "concept=" in stats and "proof=0" in stats and "只读派生" in stats),
        ("确定", stats.splitlines()[-2:] == stats2.splitlines()[-2:]),
        ("有效引用", "ref concept#1 valid=1" in ref1),
        ("非法 id", "ref proof#0 valid=0" in ref0),
        ("未知 kind", "未知 kind" in bad),
        ("消融", "关（AIP_NOGCORE=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> gcore 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
