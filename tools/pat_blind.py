#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pat_blind.py — v0.10a 第二刀：线性子图模式首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "pat")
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
    parse = run("::gpat parse 猫 ?r 鱼\n")
    m1 = run("::gpat match 猫 ?r 鱼 = 猫 吃 鱼\n")
    m2 = run("::gpat match ?x 属于 ?x = 猫 属于 猫\n")
    m3 = run("::gpat match ?x 属于 ?x = 猫 属于 狗\n")
    wild = run("::gpat match _ 属于 动物 = 猫 属于 动物\n")
    off = run("::gpat parse 猫 ?r 鱼\n", {"AIP_NOPAT": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("解析三项", "n=3" in parse and "1=lit:猫" in parse and "2=var:r" in parse),
        ("变量绑定", "match=1" in m1 and "r=吃" in m1),
        ("同名同值", "match=1" in m2 and "x=猫" in m2),
        ("同名异值拒绝", "match=0" in m3),
        ("通配", "match=1" in wild),
        ("消融", "关（AIP_NOPAT=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", run("::gpat match 猫 ?r 鱼 = 猫 吃 鱼\n") == m1),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> gpat 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
