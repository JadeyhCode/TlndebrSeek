#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irinteract_blind.py — §7.147 直答也记会话历史/上一事实（interact）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irinteract")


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


def checks_for(binp):
    o_hist = run(binp, "我 喜欢 猫\n我 刚才 说 了 什么\n")
    o_rep = run(binp, "猫 属于 动物\n猫 有 毛 吗\n再 说 一 遍\n")
    o_rev = run(binp, "动物 属于 猫 吗\n猫 属于 动物\n反过来呢\n")
    return [
        ("历史：上一句用户原话", "你 刚才 说 的 是 ： 我 喜欢 猫" in o_hist),
        ("再说一遍：复述上一句答复", "再 说 一 遍" in o_rep or "猫 -[属于·继承]->" in o_rep),
        ("反过来呢：靠上一事实镜像", "动物 不 属于 猫" in o_rev),
    ]


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        for name, g in checks_for(b):
            checks.append((name + "（默认 3）", g))
        for name, g in checks_for(os.path.join(ROOT, "build_aip")):
            checks.append((name + "（默认 0）", g))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 会话历史/镜像首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
