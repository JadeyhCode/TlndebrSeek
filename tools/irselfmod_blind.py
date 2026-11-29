#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irselfmod_blind.py — §7.141 直写补感知账 + 补丁发送（selfmod）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irselfmod")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def suite(binp):
    env = dict(os.environ, AIP_PREBUILT=binp)
    p = subprocess.run(["sh", "tests/selfmod.sh"], cwd=ROOT, capture_output=True,
                       env=env, timeout=900)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        rc, out = suite(b)
        checks.append(("selfmod 默认 3：PASS", rc == 0 and "PASS selfmod" in out))
        checks.append(("写入账感知档照记", "写入账照记" in out))
        checks.append(("补丁编辑后发送", "编辑 + 发送" in out))
        rc2, out2 = suite(os.path.join(ROOT, "build_aip"))
        checks.append(("selfmod 默认 0：PASS", rc2 == 0 and "PASS selfmod" in out2))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 感知账/补丁发送首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
