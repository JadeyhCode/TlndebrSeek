#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irurep_blind.py — v0.11a：函数符号/嵌套项/合一（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irurep")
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
    parse = run("::gterm parse f(g(x),a)\n")
    unify = run("::gterm unify f(?x,b) = f(a,?y)\n")
    occurs = run("::gterm unify ?x = f(?x)\n")
    clash = run("::gterm unify f(a) = g(a)\n")
    off = run("::gterm parse f(x)\n", {"AIP_NOTERM": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("嵌套解析", "term=f(g(x),a)" in parse),
        ("节点数", "nodes=4" in parse),
        ("合一成功", "unify=1 bindings=2" in unify),
        ("绑定 ?x", "?x -> a" in unify and "?y -> b" in unify),
        ("occurs", "unify=0" in occurs),
        ("符号冲突", "unify=0" in clash),
        ("消融", "关（AIP_NOTERM=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irurep 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
