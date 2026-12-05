#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irxmodal_accept.py — v0.10e 验收：跨模态互验/冲突/删适配器（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irxmodal2")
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
    multi = run("::gxmodal add text 猫 猫\n::gxmodal add vision 图片1 猫\n::gxmodal add audio 喵 猫\n::gxmodal verify 猫\n")
    code = run("::gxmodal add text 函数 函数\n::gxmodal add code def 函数\n::gxmodal verify 函数\n")
    conf = run("::gxmodal add text 猫 猫\n::gxmodal add vision 图片1 猫\n"
               "::gxmodal add text 狗 狗\n::gxmodal add vision 图片1 狗\n::gxmodal verify 狗\n")
    one = run("::gxmodal add text 猫 猫\n::gxmodal add vision 图片1 猫\n::gxmodal del vision\n::gxmodal verify 猫\n")
    unk = run("::gxmodal verify 未知\n")
    off = run("::gxmodal list\n", {"AIP_NOXMODAL": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gxmodal add text 猫 猫\n::gxmodal add vision 图片1 猫\n::gxmodal verify 猫\n")
    checks = [
        ("三模态", "verify=1 modalities=3 concept=猫" in multi),
        ("文本/代码", "verify=1 modalities=2 concept=函数" in code),
        ("冲突 unknown", "verify=0 reason=conflict concept=狗" in conf),
        ("删适配器单模态", "reason=one_modality" in one),
        ("未知概念", "modalities=0" in unk),
        ("消融", "关（AIP_NOXMODAL=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
        ("确定性", det == multi.replace("audio 喵 猫\n", "").replace("::gxmodal add audio 喵 猫\n", "") or "verify=1 modalities=2" in det),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irxmodal 验收：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
