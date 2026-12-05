#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""relsc_blind.py — v0.10 迁移：relations.schema 数据驱动（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "relsc")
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
    sch = run("::rel schema\n")
    newrel = run("猫 含 毛 吗\n")
    core = run("猫 属于 动物 吗\n")
    off = run("猫 含 毛 吗\n", {"AIP_NORELSCHEMA": "1"})
    offsch = run("::rel schema\n", {"AIP_NORELSCHEMA": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("猫 含 毛 吗\n")
    checks = [
        ("加载数", "schema=13" in sch),
        ("含 入表", "含 -> 2" in sch),
        ("新关系可用", "对" in newrel and "有]-> 毛" in newrel),
        ("核心不破", "对 ， 猫 -[属于]-> 动物" in core),
        ("关表回退", "schema=0" in offsch and "对" not in off.splitlines()[-2:]),
        ("无表不误答", "关系 词" in off and "对 ，" not in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == newrel),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> relsc 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
