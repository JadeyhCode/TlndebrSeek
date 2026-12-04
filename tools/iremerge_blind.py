#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""iremerge_blind.py — v0.10b：行为组合/宏/选择压力首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "iremerge")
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
    out = run("::gcompose add a composes b\n::gcompose list\n"
              "::gcompose macro m1 = a;b;c gain=3\n"
              "::gcompose use m1\n::gcompose counter m1\n::gcompose use m1\n"
              "::gcompose score m1\n::gcompose impasse 不知道\n::gcompose gaps\n")
    off = run("::gcompose list\n", {"AIP_NOCOMPOSE": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("加边", "a -[composes]-> b" in out),
        ("宏三步", "macro=m1 steps=3" in out),
        ("复用加分", "uses=1 score=4" in out),
        ("反例回滚", "alive=0" in out),
        ("回滚后拒用", "没有可用宏" in out),
        ("选择分", "score=3 gain=3 uses=1 counter=1 alive=0" in out),
        ("impasse", "gap 1: 不知道" in out),
        ("消融", "关（AIP_NOCOMPOSE=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> iremerge 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
