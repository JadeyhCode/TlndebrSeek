#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irgeneral_blind.py — v0.10h：通用性分轴首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irgeneral")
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
    axes = run("::ggeneral axes\n")
    rep = run("::ggeneral report\n")
    mark = run("::ggeneral mark scale unknown 未做 2.5B\n")
    bad = run("::ggeneral mark nope done\n")
    rel = run("::ggeneral release\n")
    off = run("::ggeneral report\n", {"AIP_NOGENERAL": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::ggeneral report\n")
    checks = [
        ("七轴", "axes=7" in axes and "representation" in axes and "scale" in axes),
        ("逐轴报告", rep.count("axis=") == 7),
        ("不合并总分", "total_score=forbidden" in rep and "total_score=0" not in rep),
        ("可标记", "marked axis=scale status=unknown" in mark),
        ("未知轴", "未知 axis" in bad),
        ("发布待确认", "release=NO user_confirm_required=1" in rel),
        ("消融", "关（AIP_NOGENERAL=1" in off),
        ("语义不变/确定", "对 ， 猫 -[属于]-> 动物" in sem and det == rep),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irgeneral 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
