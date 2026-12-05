#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irscale_bench.py — v0.10f：25M 哈希基准读数（8 项，1M 跑套件/25M 手测）。"""
import os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irscalebench")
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
    b = run("::gscale bench 1000000\n")
    off = run("::gscale bench 1000\n", {"AIP_NOSCALE": "1"})
    sem = run("猫 属于 动物 吗\n")
    m = re.search(r"n=(\d+) mb=([\d.]+) p95_us=([\d.]+) hits=(\d+)/1000", b)
    checks = [
        ("基准输出", bool(m)),
        ("n=1M", m and m.group(1) == "1000000"),
        ("内存约 16MB", m and abs(float(m.group(2)) - 16.0) < 0.5),
        ("p95 > 0", m and float(m.group(3)) > 0),
        ("命中 1000", m and m.group(4) == "1000"),
        ("消融", "关（AIP_NOSCALE=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("可重复", "bench n=1000000" in run("::gscale bench 1000000\n")),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irscale bench：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
