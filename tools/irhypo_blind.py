#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irhypo_blind.py — §7.136 假设/反事实句不被 IR 抢（hypothesis）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irhypo")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def suite(binp):
    env = dict(os.environ, AIP_PREBUILT=binp)
    p = subprocess.run(["sh", "tests/hypothesis.sh"], cwd=ROOT, capture_output=True,
                       env=env, timeout=600)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        rc, out = suite(b)
        checks.append(("hypothesis 默认 3：PASS", rc == 0 and "PASS hypothesis" in out))
        checks.append(("答复写明「在 假设 下」", "在 假设 下" in out))
        checks.append(("推导链完整（缺口=0）", "缺口=0" in out))
        checks.append(("假设那步被继承用上", "被继承/传递规则用上" in out))
        rc2, out2 = suite(os.path.join(ROOT, "build_aip"))
        checks.append(("hypothesis 默认 0：PASS", rc2 == 0 and "PASS hypothesis" in out2))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 假设层守卫首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
