#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ircontinual_accept.py — v0.10d 验收：前向/后向/回滚/校准（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "ircontinual2")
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
    out = run("::gcont add 猫 属于 动物 source=user\n"
              "::gcont add 狗 属于 动物 source=user\n"
              "::gcont query 猫 属于\n::gcont query 狗 属于\n"
              "::gcont rollback 狗 属于\n::gcont query 狗 属于\n::gcont query 猫 属于\n"
              "::gcont calib 100 1\n::gcont calib 0 0\n::gcont metrics\n")
    sem = run("猫 属于 动物 吗\n")
    det = run("::gcont add 猫 属于 动物 source=user\n::gcont query 猫 属于\n")
    checks = [
        ("前向", "query=动物 v=1 source=user" in out),
        ("两事实", out.count("added") == 2),
        ("后向不遗忘", out.count("query=动物 v=1 source=user") >= 3),
        ("回滚", "rollback=1 current=(none)" in out),
        ("回滚后无", "query=none" in out),
        ("校准", "calib n=2 ece=0.0000" in out),
        ("消融", "关（AIP_NOCONT=1" in run("::gcont stats\n", {"AIP_NOCONT": "1"})),
        ("语义/确定", "对 ， 猫 -[属于]-> 动物" in sem and "query=动物" in det),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> ircontinual 验收：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
