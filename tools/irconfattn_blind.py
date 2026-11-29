#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irconfattn_blind.py — §7.133 IR 直写冲突进 conflict.tsv/注意力（conflictattn）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irconfattn")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def suite(binp):
    env = dict(os.environ, AIP_BIN=binp)
    p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "conflict_attn_blind.py")],
                       capture_output=True, cwd=ROOT, timeout=600, env=env)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        rc, out = suite(b)
        checks.append(("conflictattn 默认 3：5/5", rc == 0 and "5/5" in out))
        checks.append(("冲突写进 tsv 且来源=冲突",
                       "冲突写进 conflict.tsv" in out and "来源标「冲突」" in out))
        rc2, out2 = suite(os.path.join(ROOT, "build_aip"))
        checks.append(("conflictattn 默认 0：5/5", rc2 == 0 and "5/5" in out2))
        checks.append(("两档读数一致", out.splitlines()[-1] == out2.splitlines()[-1]))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 冲突注意力首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
