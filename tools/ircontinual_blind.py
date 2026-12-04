#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ircontinual_blind.py — v0.10d：版本化事实/来源/回滚首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "ircontinual")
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
              "::gcont add 猫 属于 动物 source=book\n"
              "::gcont history 猫 属于\n"
              "::gcont query 猫 属于\n"
              "::gcont rollback 猫 属于\n"
              "::gcont query 猫 属于\n")
    off = run("::gcont stats\n", {"AIP_NOCONT": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gcont add 猫 属于 动物 source=user\n::gcont query 猫 属于\n")
    checks = [
        ("首版", "added 猫 属于=动物 v=1 source=user" in out),
        ("新版", "added 猫 属于=动物 v=2 source=book" in out),
        ("旧版不生效", "v1 属于=动物 source=user active=0" in out),
        ("当前版", "query=动物 v=2 source=book" in out),
        ("回滚", "rollback=1 current=动物 v=1" in out),
        ("回滚后", "query=动物 v=1 source=user" in out),
        ("消融", "关（AIP_NOCONT=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem and "source=user" in det),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> ircontinual 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
