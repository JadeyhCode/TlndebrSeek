#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ircleared_blind.py — §7.143 累积修复后三套转绿复核（hypo_frames/natcoin/logic4）首跑。

注意：本套件**不嵌套 tests/all.sh**（那会在门禁沙箱里互踩 `_t/par`）。
它直接对三套各自的核心语义做变体/默认两档抽查；三套本身的整包回归仍由
`tests/suites.txt` 里的原套件在门禁中跑。
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "ircleared")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def run(binp, text):
    for f in ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
              "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            subprocess.run(["cp", "-f", src, W], check=False)
    inp = ("::notepad off\n::char off\n::hypo cache off\n::rel analogy off\n"
           "::rel analogy solver off\n" + text + "\n::quit\n")
    p = subprocess.run([binp, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=300)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def checks_for(oh, on, ol):
    return [
        ("hypo_frames：假设下外推", "在 假设 下" in oh and "猫 -[属于·假设]-> 鸟" in oh),
        ("natcoin：造词并学关系", "记下 了 ： 麒麟 属于 神兽" in on),
        ("natcoin：造词后问得出来", "对 ， 麒麟 -[属于]-> 神兽" in on),
        ("logic4：独占否定", "不 对 ， 猫 -[不 属于·独占]-> 植物" in ol),
        ("logic4：层级不健全处说不知道", "我 不 确定" in ol and "不 编" in ol),
    ]


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        text_h = "如果 猫 属于 鸟\n猫 会 飞 吗\n"
        text_n = "麒麟 属于 神兽\n麒麟 属于 神兽 吗\n"
        text_l = "猫 属于 植物 吗\n猫 属于 鸟 吗\n"
        part = [run(b, text_h), run(b, text_n), run(b, text_l)]
        for name, g in checks_for(*part):
            checks.append((name + "（默认 3）", g))
        b0 = os.path.join(ROOT, "build_aip")
        part0 = [run(b0, text_h), run(b0, text_n), run(b0, text_l)]
        for name, g in checks_for(*part0):
            checks.append((name + "（默认 0）", g))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 累积修复后转绿复核首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
