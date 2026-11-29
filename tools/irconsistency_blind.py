#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irconsistency_blind.py — §7.140 直写虚词守卫（consistency）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irconsistency")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def suite(binp):
    env = dict(os.environ, AIP_PREBUILT=binp)
    p = subprocess.run(["sh", "tests/consistency.sh"], cwd=ROOT, capture_output=True,
                       env=env, timeout=600)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        rc, out = suite(b)
        checks.append(("consistency 默认 3：PASS", rc == 0 and "PASS consistency" in out))
        checks.append(("七条垃圾说法一条都没学", "七条垃圾说法一条都没学" in out))
        checks.append(("正例照旧（猫 在 这里）", "正例照旧" in out))
        rc2, out2 = suite(os.path.join(ROOT, "build_aip"))
        checks.append(("consistency 默认 0：PASS", rc2 == 0 and "PASS consistency" in out2))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 虚词守卫首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
