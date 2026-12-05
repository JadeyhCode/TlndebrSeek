#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irtermsearch_blind.py — v0.11a：函数项重写搜索（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irtermsearch")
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
    one = run("::gtsearch run f(a) => a | f(?x) => ?x\n")
    two = run("::gtsearch run f(f(a)) => a | f(?x) => ?x\n")
    dep = run("::gtsearch run f(a) => z | f(?x) => ?x depth=1\n")
    bud = run("::gtsearch run f(a) => z | f(?x) => ?x budget=1\n")
    off = run("::gtsearch run f(a) => a | f(?x) => ?x\n", {"AIP_NOTSEARCH": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gtsearch run f(f(a)) => a | f(?x) => ?x\n")
    checks = [
        ("一步", "found=1 depth=1" in one and "path=f(a) -> a" in one),
        ("变量重写", "a" in one),
        ("两步链", "found=1 depth=2" in two and "f(f(a)) -> f(a) -> a" in two),
        ("深度预算", "found=0 reason=depth" in dep),
        ("节点预算", "found=0 reason=budget" in bud),
        ("消融", "关（AIP_NOTSEARCH=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == two),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irtermsearch 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
