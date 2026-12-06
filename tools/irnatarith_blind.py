#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irnatarith_blind.py — v0.11a：自然数 ↔ 算术表达式（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irnatarith")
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
    out = run("::gnat eval (2+3)*4\n::gnat eval 70\n::gnat eval 2+\n"
              "::gnat add 3 4\n::gnat mul 3 4\n")
    off = run("::gnat eval 2+2\n", {"AIP_NONAT": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("表达式求值", "eval=20" in out),
        ("编码项", "term=succ(succ(" in out),
        ("越界", "eval=unknown reason=bad_expr_or_range" in out),
        ("坏表达式", out.count("reason=bad_expr_or_range") >= 2),
        ("加法", "add=7" in out),
        ("乘法", "mul=12" in out),
        ("消融", "关（AIP_NONAT=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irnatarith 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
