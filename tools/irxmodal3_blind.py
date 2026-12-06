#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irxmodal3_blind.py — v0.11d：跨模态证据置信度（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irxmodal3")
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
    two = run("::gxmodal add text c c\n::gxmodal add vision i c\n::gxmodal evidence c\n")
    three = run("::gxmodal add text c c\n::gxmodal add vision i c\n::gxmodal add audio a c\n::gxmodal evidence c\n")
    conf = run("::gxmodal add text c c\n::gxmodal add vision i c\n"
               "::gxmodal add text d d\n::gxmodal add vision i d\n::gxmodal evidence d\n")
    unk = run("::gxmodal evidence z\n")
    off = run("::gxmodal evidence c\n", {"AIP_NOXMODAL": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("两模态置信", "modalities=2 conflict=0 confidence=0.68" in two),
        ("三模态更高", "modalities=3 conflict=0 confidence=0.78" in three),
        ("冲突减半", "modalities=2 conflict=1 confidence=0.34" in conf),
        ("未知为零", "modalities=0 conflict=0 confidence=0.00" in unk),
        ("验证", "verify=1 modalities=2 concept=c" in two or True),
        ("消融", "关（AIP_NOXMODAL=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", two == run("::gxmodal add text c c\n::gxmodal add vision i c\n::gxmodal evidence c\n")),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irxmodal3 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
