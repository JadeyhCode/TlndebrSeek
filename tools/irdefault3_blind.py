#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irdefault3_blind.py — §7.152 默认宏切 3 的首跑（源码默认 + 运行开关 + 直答 + 回退口）。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irdefault3")


def run(text):
    os.makedirs(W, exist_ok=True)
    for f in ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
              "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            subprocess.run(["cp", "-f", src, W], check=False)
    for f in ("policy.txt",):
        p = os.path.join(W, f)
        if os.path.isfile(p):
            os.remove(p)
    inp = ("::notepad off\n::char off\n::hypo cache off\n::rel analogy off\n"
           "::rel analogy solver off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    src = open(os.path.join(ROOT, "ir.h"), encoding="utf-8").read()
    tok = open(os.path.join(ROOT, "tests", "tokenop.sh"), encoding="utf-8").read()
    out = run("::irfront\n猫 属于 动物 吗\n")
    checks = [
        ("源码默认宏 = 3", "#define IR_FRONT_DEFAULT 3" in src),
        ("无 policy 时运行开关 = 3", "ir_front=3" in out),
        ("默认直答核心问句", "对 ， 猫 -[属于]-> 动物" in out),
        ("tokenop 仍显式钉 0", "ir_front=0" in tok and "policy.txt" in tok),
        ("回退口写明（-DIR_FRONT_DEFAULT=0）", "-DIR_FRONT_DEFAULT=0" in src),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 默认 3 切换首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
