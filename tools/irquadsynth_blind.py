#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irquadsynth_blind.py — v0.11pre：参数化原子 + 新 tactic 合成（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irquadsynth")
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
    out = run("::gquad synth\n::gquad derive\n::gquad derive\n")
    forget = run("::gquad synth\n::gquad forget_synth\n::gquad derive\n")
    off = run("::gquad synth\n", {"AIP_NOQUAD": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("项枚举", "candidate1=P" in out and "candidates=300" in out),
        ("构造出项", "found_t=(P/2)*(P/2) depth=2" in out and "new_tactic=complete_by_add" in out),
        ("直接复用", "tactic=complete_by_add" in out),
        ("零搜索", "attempts=0" in out and "reused=1" in out),
        ("计数", "uses=2" in out),
        ("遗忘后回退", "synth tactic forgotten" in forget),
        ("消融", "关（AIP_NOQUAD=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irquadsynth 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
