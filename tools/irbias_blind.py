#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irbias_blind.py — §7.137 直答也记因果协变（biases）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irbias")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def suite(binp):
    env = dict(os.environ, AIP_PREBUILT=binp)
    p = subprocess.run(["sh", "tests/biases.sh"], cwd=ROOT, capture_output=True,
                       env=env, timeout=900)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        rc, out = suite(b)
        checks.append(("biases 默认 3：PASS", rc == 0 and "PASS biases" in out))
        checks.append(("因果一次=暂时", "hits=1、状态=1" in out))
        checks.append(("协变升格", "升格成「可信的猜想」" in out))
        checks.append(("猜想没进关系表", "没有变成关系知识" in out or "反复出现的猜想" in out))
        rc2, out2 = suite(os.path.join(ROOT, "build_aip"))
        checks.append(("biases 默认 0：PASS", rc2 == 0 and "PASS biases" in out2))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 因果协变首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
