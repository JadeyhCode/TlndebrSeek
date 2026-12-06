#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irlearnhorn_blind.py — v0.11c：归纳规则 → Horn 执行（8 项）。"""
import os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irlearnhorn")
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
    out = run("::glearn tohorn Q | + a,b ; + a,c ; - b\n")
    m = re.search(r"horn=(.*)", out)
    rule = m.group(1).strip() if m else ""
    proof = run("::ghorn prove Q(c) | a(c) ; %s\n" % rule) if rule else ""
    bad = run("::glearn tohorn Q | + a,b ; + c,d ; - e\n")
    off = run("::glearn tohorn Q | + a,b ; - b\n", {"AIP_NOLEARN": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("归纳规则", rule == "Q(?x) :- a(?x)"),
        ("Horn 语法", "?x" in rule),
        ("执行", "status=proved" in proof),
        ("规则复用", "R0" in proof or "step" in proof),
        ("负规则", "not e(?x)" in bad),
        ("消融", "关（AIP_NOLEARN=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", out == run("::glearn tohorn Q | + a,b ; + a,c ; - b\n")),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irlearnhorn 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
