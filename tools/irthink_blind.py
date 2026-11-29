#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irthink_blind.py — §7.135 IR 直答也走思维循环并沉淀（thinking）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irthink")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def run(binp):
    for f in ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
              "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            subprocess.run(["cp", "-f", src, W], check=False)
    inp = ("::notepad off\n::char off\n猫 有 毛 吗\n::delib\n::mod\n::rel 猫\n::quit\n")
    p = subprocess.run([binp, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=180)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        out = run(b)
        checks.append(("每轮想：想过 1 轮", "想过 1 轮" in out))
        checks.append(("思维有目标/停止原因", "立目标（关系问题）" in out and "停止原因" in out))
        checks.append(("推理沉淀：沉淀 1", "沉淀 1" in out))
        checks.append(("来源标记：推出来的可撤", "毛（推出来的，可撤）" in out))
        checks.append(("没当成观测写关系：打关系 0", "打关系 0" in out))
        out0 = run(os.path.join(ROOT, "build_aip"))
        checks.append(("默认 0 与默认 3 关键读数一致",
                       "沉淀 1" in out0 and "想过 1 轮" in out0 and
                       "毛（推出来的，可撤）" in out0))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 思维循环首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
