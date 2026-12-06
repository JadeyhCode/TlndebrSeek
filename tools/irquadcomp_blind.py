#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irquadcomp_blind.py — v0.11pre：复合 tactic/泛化（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irquadcomp")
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
    out = run("::gquad derive\n::gquad composites\n::gquad forget_macro\n::gquad derive\n::gquad composites\n")
    forget = run("::gquad derive\n::gquad forget\n::gquad composites\n")
    off = run("::gquad derive\n", {"AIP_NOQUAD": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("学出复合", "composites=3" in out),
        ("复合序列", "seq=1,2,3,4" in out and "pre=0 post=4" in out),
        ("复合作为新 tactic", "composite=learned len=4 pre=0 post=4" in out),
        ("复用计数", "uses=1" in out),
        ("清空", "composites=0" in forget),
        ("仍能证明", out.count("status=derived") >= 2),
        ("消融", "关（AIP_NOQUAD=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irquadcomp 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
