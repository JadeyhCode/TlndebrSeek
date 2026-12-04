#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irscale2_blind.py — v0.10f：索引/分片首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irscale2")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt")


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
    out = run("::gscale add a x\n::gscale add a y hot\n::gscale lookup a\n::gscale lookup b\n::gscale stats\n")
    off = run("::gscale lookup a\n", {"AIP_NOSCALE": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gscale add a x\n::gscale lookup a\n")
    checks = [
        ("加项", "added a/x hot=0" in out),
        ("热项", "hot=1" in out),
        ("桶内命中", "hit bucket=a item=x" in out and "hits=2" in out),
        ("空桶", "bucket=b hits=0" in out),
        ("统计", "entries=2 buckets=1 hot=1" in out),
        ("消融", "关（AIP_NOSCALE=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", "hit bucket=a item=x" in det),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irscale2 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
