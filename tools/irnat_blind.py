#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irnat_blind.py — v0.11a：自然数 succ/zero 编码（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irnat")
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
    out = run("::gnat encode 3\n::gnat decode succ(succ(succ(zero)))\n"
              "::gnat add 3 4\n::gnat mul 3 4\n")
    bad = run("::gnat encode 65\n::gnat decode succ(zero\n")
    off = run("::gnat encode 3\n", {"AIP_NONAT": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("编码", "encode=3 term=succ(succ(succ(zero)))" in out),
        ("解码", "decode=3" in out),
        ("加法", "add=7" in out),
        ("乘法", "mul=12" in out),
        ("越界", "encode=0 reason=range" in bad),
        ("坏项", "decode=unknown reason=bad_term" in bad),
        ("消融", "关（AIP_NONAT=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irnat 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
