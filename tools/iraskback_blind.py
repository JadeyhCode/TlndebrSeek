#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""iraskback_blind.py — §7.134 IR 直答也挂追问/未解（askback/unsolved）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "iraskback")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def run(binp):
    env = dict(os.environ, BIN=binp, AIP_BIN=binp)
    a = subprocess.run(["sh", "tests/askback.sh"], cwd=ROOT, capture_output=True,
                       env=env, timeout=600)
    u = subprocess.run([sys.executable, "tools/unsolved_blind.py"], cwd=ROOT,
                       capture_output=True, env=env, timeout=600)
    return (a.returncode, (a.stdout + a.stderr).decode("utf-8", "replace"),
            u.returncode, (u.stdout + u.stderr).decode("utf-8", "replace"))


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        rc1, o1, rc2, o2 = run(b)
        checks.append(("askback 默认 3：PASS", rc1 == 0 and "PASS askback" in o1))
        checks.append(("unsolved 默认 3：4/4", rc2 == 0 and "4/4" in o2))
        rc3, o3, rc4, o4 = run(os.path.join(ROOT, "build_aip"))
        checks.append(("askback 默认 0：PASS", rc3 == 0 and "PASS askback" in o3))
        checks.append(("unsolved 默认 0：4/4", rc4 == 0 and "4/4" in o4))
        checks.append(("两档答案标签一致",
                       o1.strip().splitlines()[-1] == o3.strip().splitlines()[-1] and
                       o2.strip().splitlines()[-1] == o4.strip().splitlines()[-1]))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 追问/未解首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
