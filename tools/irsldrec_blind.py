#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irsldrec_blind.py — v0.11b：递归 SLD/fresh rename（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irsldrec")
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


G = "N(zero) ; N(succ(?x)) :- N(?x)"


def main():
    prep()
    one = run("::gsld prove N(succ(zero)) | %s\n" % G)
    two = run("::gsld prove N(succ(succ(zero))) | %s\n" % G)
    three = run("::gsld prove N(succ(succ(succ(zero)))) | %s\n" % G)
    bad = run("::gsld prove N(succ(zero)) | N(succ(succ(zero))) ; N(succ(?x)) :- N(?x)\n")
    dep = run("::gsld prove N(succ(succ(zero))) | %s depth=1\n" % G)
    off = run("::gsld prove N(succ(zero)) | %s\n" % G, {"AIP_NOSLD": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("一步", "status=proved steps=2" in one),
        ("递归两步", "status=proved steps=3" in two),
        ("递归三步", "status=proved steps=4" in three),
        ("坏基例", "status=unknown" in bad),
        ("深度", "status=unknown" in dep),
        ("消融", "关（AIP_NOSLD=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", two == run("::gsld prove N(succ(succ(zero))) | %s\n" % G)),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irsldrec 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
