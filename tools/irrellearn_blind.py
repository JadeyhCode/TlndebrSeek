#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irrellearn_blind.py — §7.138 直写/直答补关系层副作用（relations）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irrellearn")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def suite(binp):
    env = dict(os.environ, BIN=binp)
    p = subprocess.run(["sh", "tests/relations.sh"], cwd=ROOT, capture_output=True,
                       env=env, timeout=900)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        rc, out = suite(b)
        checks.append(("relations 默认 3：PASS", rc == 0 and "PASS relations" in out))
        checks.append(("relinfer off 尊重", "::relinfer off 时不再推理" in out))
        checks.append(("没有/否定写法照旧", "「没有」那条路照旧" in out))
        checks.append(("来源标签 relation/fallback",
                       "来源标签 relation" in out and "来源标签 fallback" in out))
        rc2, out2 = suite(os.path.join(ROOT, "build_aip"))
        checks.append(("relations 默认 0：PASS", rc2 == 0 and "PASS relations" in out2))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 关系学习副作用首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
