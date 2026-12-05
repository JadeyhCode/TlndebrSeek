#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irhornneg_blind.py — v0.11b：Horn 分层否定（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irhornneg")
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
    pos = run("::ghorn prove Q(a) | P(a) ; Q(?x) :- P(?x), not R(?x)\n")
    neg = run("::ghorn prove Q(a) | P(a) ; R(a) ; Q(?x) :- P(?x), not R(?x)\n")
    bad = run("::ghorn prove P(a) | P(?x) :- not P(?x)\n")
    off = run("::ghorn prove P(a) | P(a)\n", {"AIP_NOHORN": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::ghorn prove Q(a) | P(a) ; Q(?x) :- P(?x), not R(?x)\n")
    checks = [
        ("Naf 通过", "status=proved" in pos and "Q(a)" in pos),
        ("Naf 排除", "status=unknown" in neg and "reason=no_derivation" in neg),
        ("非分层", "reason=non_stratified" in bad),
        ("不伪造", "status=proved" not in bad),
        ("事实计数", "facts=2" in pos),
        ("消融", "关（AIP_NOHORN=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == pos),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irhornneg 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
