#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gadapt_blind.py — v0.10a 第六刀：统一适配器首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "gadapt")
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
    enc = run("::gadapt encode 猫 属于 动物\n")
    dec = run("::gadapt decode 猫 属于 动物\n")
    empty = run("::gadapt encode\n")
    long = " ".join("w%d" % i for i in range(40))
    too = run("::gadapt encode %s\n" % long)
    off = run("::gadapt encode 猫\n", {"AIP_NOGADAPT": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gadapt encode 猫 属于 动物\n")
    checks = [
        ("编码数", "encode=3" in enc),
        ("词序列", "tokens=猫,属于,动物" in enc),
        ("解码回原文", "decode=3" in dec and "out=猫 属于 动物" in dec),
        ("置信度", "confidence=1.00" in enc),
        ("超长拒绝", "reason=empty_or_too_long" in too),
        ("空输入", "encode=0" in empty),
        ("消融", "关（AIP_NOGADAPT=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem and det == enc),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> gadapt 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
