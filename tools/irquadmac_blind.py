#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irquadmac_blind.py — v0.11pre：tactic 组合/宏学习（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irquadmac")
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
    out = run("::gquad derive\n::gquad derive\n::gquad macros\n")
    forget = run("::gquad derive\n::gquad forget\n::gquad derive\n::gquad macros\n")
    off = run("::gquad derive\n", {"AIP_NOQUAD": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("首次学习", "macro_learned=quadratic_sequence len=4" in out),
        ("二次复用", "reused=1" in out and "attempts=0" in out),
        ("宏序列", "seq=1,2,3,4" in out),
        ("学习后仍证明", out.count("status=derived") == 2),
        ("忘记再学", "macro forgotten" in forget and "macro_learned" in forget),
        ("消融", "关（AIP_NOQUAD=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", out == run("::gquad derive\n::gquad derive\n::gquad macros\n")),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irquadmac 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
