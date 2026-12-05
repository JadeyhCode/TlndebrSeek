#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irufol_blind.py — v0.11b：命题归结首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irufol")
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
    mp = run("::gfol prove Q | P ; ~P v Q\n")
    ch = run("::gfol prove R | P ; ~P v Q ; ~Q v R\n")
    bad = run("::gfol prove Q | P ; ~P v R\n")
    off = run("::gfol prove Q | P ; ~P v Q\n", {"AIP_NOFOL": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gfol prove Q | P ; ~P v Q\n")
    checks = [
        ("肯定前件", "status=proved" in mp),
        ("链式", "status=proved" in ch),
        ("证明步", "空子句" in mp),
        ("失败 unknown", "status=unknown" in bad and "reason=no_contradiction" in bad),
        ("不伪造", "status=proved" not in bad),
        ("消融", "关（AIP_NOFOL=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == mp),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irufol 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
