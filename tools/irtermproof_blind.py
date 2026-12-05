#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irtermproof_blind.py — v0.11a：项搜索生成证明（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irtermproof")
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
    ok = run("::gtsearch prove f(f(a)) => a | f(?x) => ?x\n")
    ok2 = run("::gtsearch prove f(f(a)) => a | f(?x) => ?x\n")
    fail = run("::gtsearch prove f(a) => z | f(?x) => ?x depth=1\n")
    off = run("::gtsearch prove f(a) => a | f(?x) => ?x\n", {"AIP_NOTSEARCH": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("proved", "status=proved" in ok),
        ("步数", "steps=2" in ok),
        ("哈希", "hash=" in ok and len(ok.split("hash=")[1].split()[0]) == 16),
        ("路径", "f(f(a)) -> f(a) -> a" in ok),
        ("失败 unknown", "status=unknown reason=depth" in fail),
        ("不伪造证明", "status=proved" not in fail),
        ("消融", "关（AIP_NOTSEARCH=1" in off),
        ("语义/确定", "对 ， 猫 -[属于]-> 动物" in sem and ok == ok2),
    ]
    n = sum(1 for _, g in checks if g)
    for name, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", name))
    print("=> irtermproof 首跑：%d/%d" % (n, len(checks)))
    return 0 if n == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
