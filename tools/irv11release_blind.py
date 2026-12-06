#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irv11release_blind.py — v0.11g：发布门槛核对（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irv11release")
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
    out = run("::grel11 check\n::grel11 axes\n")
    off = run("::grel11 check\n", {"AIP_NOREL11": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("v0.10 待确认", "v0.10 code=complete release=NO user_confirm_required=1" in out),
        ("v0.11 未发布", "v0.11 code=partial release=NO" in out),
        ("七轴", "axes=7" in out),
        ("规模边界", "scale_2.5b=deferred_v0.12" in out),
        ("不自动发布", "release_action=NONE" in out),
        ("轴名", "representation reasoning learning interface continual auditable scale" in out),
        ("消融", "关（AIP_NOREL11=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irv11release 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
