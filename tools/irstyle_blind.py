#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irstyle_blind.py — §7.146 非默认说法风格时 IR 让位（derivation）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irstyle")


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


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        text = ("::style 3\n猫 属于 生物 吗\n::style 0\n::style 1\n::style 2\n::style 3\n")
        for tag, binp in (("默认 3", b), ("默认 0", os.path.join(ROOT, "build_aip"))):
            out = run(binp, text)
            checks.append(("符号化直接回答带两环前提（%s）" % tag,
                           "对 ： 猫 属于 生物  ⇐  猫 属于 动物  ∧  动物 属于 生物" in out))
            checks.append(("风格 0 只给结论（%s）" % tag, "现在这么说：对" in out))
            checks.append(("风格 1 结论+链（%s）" % tag,
                           "现在这么说：对 ， 猫 -[属于·传递]-> 动物" in out))
            checks.append(("风格 2 只给链（%s）" % tag, "现在这么说：猫 -[属于·传递]" in out))
            checks.append(("风格 3 符号化（%s）" % tag, "现在这么说：对 ： 猫 属于 生物  ⇐" in out))
            der = run(binp, "猫 有 毛 吗\n::der\n")
            checks.append(("直答也留结构化链（%s）" % tag,
                           "规则 ✓" in der and "（继承）" in der and "缺口=0" in der))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 说法风格让位首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
