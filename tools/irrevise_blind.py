#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irrevise_blind.py — §7.139 直写观测改口（revision）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irrevise")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def suite(binp):
    env = dict(os.environ, AIP_PREBUILT=binp)
    p = subprocess.run(["sh", "tests/revision.sh"], cwd=ROOT, capture_output=True,
                       env=env, timeout=900)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        rc, out = suite(b)
        checks.append(("revision 默认 3：PASS", rc == 0 and "PASS revision" in out))
        checks.append(("改口提示「改过来了」", "第二次说反时说了「改过来了」" in out))
        checks.append(("修正标记落地", "修正" in out))
        checks.append(("关闭改口时旧语义保留", "改口提示" in out))
        rc2, out2 = suite(os.path.join(ROOT, "build_aip"))
        checks.append(("revision 默认 0：PASS", rc2 == 0 and "PASS revision" in out2))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 观测改口首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
