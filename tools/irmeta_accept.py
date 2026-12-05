#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irmeta_accept.py — v0.10g 验收：策略/预算/失败复用（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irmeta2")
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
    out = run("::gmeta choose 1 9\n::gmeta choose 9 9\n::gmeta choose 5 3\n::gmeta choose 5 1\n"
              "::gmeta gap 缺前提\n::gmeta gap 缺前提\n::gmeta gaps\n::gmeta selftest\n")
    off = run("::gmeta selftest\n", {"AIP_NOMETA": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gmeta choose 1 9\n")
    checks = [
        ("低难 BFS", "strategy=bfs budget=16" in out),
        ("高难 DFS", "strategy=dfs budget=128" in out),
        ("低置信 ask", "strategy=ask budget=10" in out),
        ("极低 giveup", "strategy=giveup budget=0" in out),
        ("自测", "selftest=1" in out),
        ("失败复用", "gaps=2" in out),
        ("消融", "关（AIP_NOMETA=1" in off),
        ("语义/确定", "对 ， 猫 -[属于]-> 动物" in sem and "strategy=bfs budget=16" in det),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irmeta 验收：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
