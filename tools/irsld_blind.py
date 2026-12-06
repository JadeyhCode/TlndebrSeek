#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irsld_blind.py — v0.11b：ground SLD 反向证明（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irsld")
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
    ok = run("::gsld prove Q(a) | P(a) ; Q(a) :- P(a)\n")
    chain = run("::gsld prove R(a) | P(a) ; Q(a) :- P(a) ; R(a) :- Q(a)\n")
    bad = run("::gsld prove Q(b) | P(a) ; Q(a) :- P(a)\n")
    var = run("::gsld prove Q(a) | P(a) ; Q(?x) :- P(?x)\n")
    off = run("::gsld prove Q(a) | P(a) ; Q(a) :- P(a)\n", {"AIP_NOSLD": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("ground 证明", "status=proved steps=2" in ok),
        ("链式", "status=proved steps=3" in chain),
        ("失败", "status=unknown" in bad and "steps=0" in bad),
        ("变量拒绝", "reason=ground_only" in var),
        ("不伪造", "status=proved" not in bad and "status=proved" not in var),
        ("消融", "关（AIP_NOSLD=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", ok == run("::gsld prove Q(a) | P(a) ; Q(a) :- P(a)\n")),
    ]
    n = sum(1 for _, g in checks if g)
    for name, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", name))
    print("=> irsld 首跑：%d/%d" % (n, len(checks)))
    return 0 if n == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
