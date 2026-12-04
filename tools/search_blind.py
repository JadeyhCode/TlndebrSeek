#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""search_blind.py — v0.10a 第五刀：有界重写搜索首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "search")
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
    one = run("::gsearch run a => b | a => b depth=2\n")
    multi = run("::gsearch run a => d | a => b ; b => c ; c => d depth=4\n")
    no = run("::gsearch run a => z | a => b depth=4\n")
    depth = run("::gsearch run a => d | a => b ; b => c depth=1\n")
    budget = run("::gsearch run a => z | a => b budget=1\n")
    off = run("::gsearch run a => b | a => b\n", {"AIP_NOSEARCH": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gsearch run a => d | a => b ; b => c ; c => d depth=4\n")
    checks = [
        ("一步", "found=1" in one and "path=a -> b" in one),
        ("三步", "found=1" in multi and "depth=3" in multi and "path=a -> b -> c -> d" in multi),
        ("无路径", "found=0" in no and "no_path" in no),
        ("深度预算", "found=0" in depth and "reason=depth" in depth),
        ("节点预算", "found=0" in budget and "reason=budget" in budget),
        ("消融", "关（AIP_NOSEARCH=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == multi),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> gsearch 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
