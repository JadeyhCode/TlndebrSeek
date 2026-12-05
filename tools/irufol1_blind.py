#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irufol1_blind.py — v0.11b：一阶 Horn 前向链（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irufol1")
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
    fact = run("::ghorn prove P(a) | P(a)\n")
    rule = run("::ghorn prove Q(a) | P(a) ; Q(?x) :- P(?x)\n")
    chain = run("::ghorn prove R(a) | P(a) ; Q(?x) :- P(?x) ; R(?y) :- Q(?y)\n")
    fail = run("::ghorn prove Q(b) | P(a) ; Q(?x) :- P(?x)\n")
    off = run("::ghorn prove P(a) | P(a)\n", {"AIP_NOHORN": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::ghorn prove Q(a) | P(a) ; Q(?x) :- P(?x)\n")
    checks = [
        ("事实", "status=proved facts=1" in fact),
        ("规则", "status=proved" in rule and "Q(a)" in rule),
        ("链式", "status=proved" in chain and "R(a)" in chain),
        ("变量合一", "Q(a)" in rule),
        ("失败 unknown", "status=unknown" in fail and "reason=no_derivation" in fail),
        ("消融", "关（AIP_NOHORN=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == rule),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irufol1 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
