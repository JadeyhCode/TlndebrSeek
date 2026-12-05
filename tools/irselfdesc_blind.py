#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irselfdesc_blind.py — v0.11a：行为库自描述（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irselfdesc")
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
    out = run("::gcompose learn m1 a => e gain=4\n::gcompose add a composes e\n"
              "::gself behaviors\n::gself query m1\n::gself query nope\n::gself stats\n")
    off = run("::gself behaviors\n", {"AIP_NOSELF": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gcompose learn m1 a => e gain=4\n::gself behaviors\n")
    checks = [
        ("行为项", "behavior(m1,a,e,gain=4,uses=0,alive=1)" in out),
        ("计数", "behaviors=1" in out),
        ("查询", "query=1" in out and "steps=2" in out),
        ("缺失 unknown", "query=unknown" in out),
        ("边/缺口统计", "links=1" in out and "gaps=0" in out),
        ("消融", "关（AIP_NOSELF=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", "behavior(m1,a,e" in det and det == run("::gcompose learn m1 a => e gain=4\n::gself behaviors\n")),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irselfdesc 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
