#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irfullready_blind.py — §7.151 默认 3 整包前置：边读命中 + 陈述主语优先（首跑）。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irfullready")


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
           "::rel analogy solver off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([binp, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=300)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def checks_for(binp):
    out = run(binp, "::edges stats\n::edges stats\n猫 属于 动物 吗\n::edges stats\n")
    import re
    reads = [int(x) for x in re.findall(r"范围 \d+ 条.*?被读过 (\d+)", out)]
    up = len(reads) >= 2 and reads[-1] > reads[0]
    out2 = run(binp, "猫 喜欢 游泳\n狗 喜欢 跑步 吗\n它 喜欢 什么\n")
    replies = [l.split("AI > ", 1)[1] for l in out2.splitlines() if "AI > " in l]
    last = replies[-1] if replies else ""
    ref = "游泳" in last and "跑步" not in last
    src = open(os.path.join(ROOT, "tests", "tokenop.sh"), encoding="utf-8").read()
    return [
        ("直答也记边读（被读过增加）", up),
        ("隔一个问句仍指陈述主语", ref),
        ("tokenop 显式钉 ir_front=0", "ir_front=0" in src and "policy.txt" in src),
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
    print("=> 默认 3 整包前置首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
