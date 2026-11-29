#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irfronttestfix_blind.py — §7.131 irfront-test 四套改显式 policy，在默认 0/3 下都过。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irtestfix")
TOOLS = ["irfront", "irfrontdiff", "irfrontgray", "irfrontstats"]


def build_variant():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def run_tool(name, binp=None):
    env = dict(os.environ)
    if binp:
        env["AIP_BIN"] = binp
    p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", name + "_blind.py")],
                       capture_output=True, cwd=ROOT, timeout=600, env=env)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    for name in TOOLS:
        src = open(os.path.join(ROOT, "tools", name + "_blind.py"), encoding="utf-8").read()
        checks.append(("%s 用显式 with_front" % name, "def with_front" in src and "AIP_BIN" in src))

    okb, b, log = build_variant()
    checks.append(("变体编译（-DIR_FRONT_DEFAULT=3）", okb))
    if not okb:
        print(log[-400:])
        for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
        print("=> IR 测试显式 policy 首跑：%d/%d" % (sum(g for _, g in checks), len(checks)))
        return 1

    for name in TOOLS:
        rc, out = run_tool(name, None)
        checks.append(("%s 默认 0：通过" % name, rc == 0 and "=>" in out))
    for name in TOOLS:
        rc, out = run_tool(name, b)
        checks.append(("%s 默认 3 变体：通过" % name, rc == 0 and "=>" in out))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> IR 测试显式 policy 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
