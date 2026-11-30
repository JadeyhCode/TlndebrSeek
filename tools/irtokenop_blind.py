#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irtokenop_blind.py — §7.150 文本模板层套件显式钉 ir_front=0（tokenop）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irtokenop")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def suite(binp):
    env = dict(os.environ)
    if binp:
        env["AIP_PREBUILT"] = binp
    p = subprocess.run(["sh", "tests/tokenop.sh"], cwd=ROOT, capture_output=True,
                       env=env, timeout=900)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        src = open(os.path.join(ROOT, "tests", "tokenop.sh"), encoding="utf-8").read()
        checks.append(("suite 显式钉 ir_front=0", "ir_front=0" in src and "policy.txt" in src))
        rc, out = suite(b)
        checks.append(("tokenop 默认 3 变体：PASS", rc == 0 and "PASS tokenop" in out))
        checks.append(("模板/格式层断言仍在跑", "改口提示" in out or "行为表" in out))
        rc2, out2 = suite(None)
        checks.append(("tokenop 默认 0：PASS", rc2 == 0 and "PASS tokenop" in out2))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 文本模板层钉默认 0 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
