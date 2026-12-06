#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irhornfun_blind.py — v0.11b：Horn 函数项合一（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irhornfun")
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
    hit = run("::ghorn prove Q(a) | P(f(a)) ; Q(?x) :- P(f(?x))\n")
    miss = run("::ghorn prove Q(b) | P(f(a)) ; Q(?x) :- P(f(?x))\n")
    nested = run("::ghorn prove Q(a) | P(f(g(a))) ; Q(?x) :- P(f(g(?x)))\n")
    off = run("::ghorn prove Q(a) | P(f(a)) ; Q(?x) :- P(f(?x))\n", {"AIP_NOHORN": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("函数项匹配", "status=proved" in hit and "Q(a)" in hit),
        ("绑定值", "R0: Q(a)" in hit),
        ("不匹配", "status=unknown" in miss),
        ("嵌套函数", "status=proved" in nested),
        ("不伪造", "status=proved" not in miss),
        ("消融", "关（AIP_NOHORN=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", hit == run("::ghorn prove Q(a) | P(f(a)) ; Q(?x) :- P(f(?x))\n")),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irhornfun 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
