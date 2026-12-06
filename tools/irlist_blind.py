#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irlist_blind.py — v0.11a：cons/nil 列表编码（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irlist")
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
    enc = run("::glist encode a b c\n")
    dec = run("::glist decode cons(a,cons(b,cons(c,nil)))\n")
    empty = run("::glist encode\n::glist decode nil\n")
    off = run("::glist encode a\n", {"AIP_NOLIST": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("编码", "encode=3 term=cons(a,cons(b,cons(c,nil)))" in enc),
        ("解码", "decode=3 a b c" in dec),
        ("长度", "len=3" in run("::glist len cons(a,cons(b,cons(c,nil)))\n")),
        ("空表", "decode=0" in empty and "term=nil" in empty),
        ("非法", "bad_term" in run("::glist decode bad\n")),
        ("消融", "关（AIP_NOLIST=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", enc == run("::glist encode a b c\n")),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irlist 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
