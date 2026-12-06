#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irgram_blind.py — v0.11a：CFG 编码/识别（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irgram")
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


G = ("S -> NP VP ; NP -> Det N ; Det -> the ; N -> cat ; N -> fish ; "
     "VP -> V NP ; V -> sees")


def main():
    prep()
    good = run("::ggrammar parse %s | the cat sees the fish\n" % G)
    bad = run("::ggrammar parse %s | cat the sees\n" % G)
    off = run("::ggrammar parse %s | the cat sees the fish\n" % G, {"AIP_NOGRAM": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::ggrammar parse %s | the cat sees the fish\n" % G)
    checks = [
        ("识别", "parse=1" in good),
        ("拒绝", "parse=0" in bad),
        ("词数", "tokens=5" in good),
        ("规则数", "rules=7" in good),
        ("不伪造", "parse=1" not in bad),
        ("消融", "关（AIP_NOGRAM=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == good),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irgram 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
