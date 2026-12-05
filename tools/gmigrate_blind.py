#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gmigrate_blind.py — v0.10 图迁移盘点（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "gmigrate")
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
    out = run("::gmigrate scan\n::gmigrate verify\n")
    off = run("::gmigrate scan\n", {"AIP_NOGMIGRATE": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gmigrate scan\n")
    checks = [
        ("节点", "nodes=1274" in out or "nodes=1285" in out),
        ("边", "edges=41198" in out),
        ("知识边", "knowledge=238" in out),
        ("动态", "dyn=2" in out),
        ("可映射", "unmapped=0" in out),
        ("目标完好", "bad_target=0" in out),
        ("校验", "verify=1" in out),
        ("消融/语义", "关（AIP_NOGMIGRATE=1" in off and "对 ， 猫 -[属于]-> 动物" in sem and "scan nodes=" in det),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> gmigrate 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
