#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irmach_blind.py — v0.11a：状态机编码/执行（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irmach")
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
    ab = run("::gmachine run q0,a,q1;q1,b,q2 ab\n")
    aa = run("::gmachine run q0,a,q1;q1,b,q2 aa\n")
    acc = run("::gmachine run q0,a,q1;q1,b,q2 ab accept=q1\n")
    off = run("::gmachine run q0,a,q1 a\n", {"AIP_NOMACH": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gmachine run q0,a,q1;q1,b,q2 ab\n")
    checks = [
        ("接受", "accept=1 state=q2" in ab),
        ("拒绝无转移", "accept=0 reason=no_transition" in aa),
        ("路径", "path=q0>q1>q2" in ab),
        ("指定接受态", "accept=0 state=q2" in acc),
        ("长度", "len=2" in ab),
        ("消融", "关（AIP_NOMACH=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == ab),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irmach 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
