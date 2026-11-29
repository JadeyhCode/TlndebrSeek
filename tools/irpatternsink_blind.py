#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irpatternsink_blind.py — §7.142 数据消融时 IR 让位（patternsink）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irpatternsink")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def run(binp, inp, env=None):
    for f in ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
              "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            subprocess.run(["cp", "-f", src, W], check=False)
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run([binp, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=180, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        out = run(b, "::notepad off\n::char off\n猫 属于 动物 吗\n::quit\n")
        checks.append(("正常无消融：直答", "对 ， 猫 -[属于]-> 动物" in out))
        out = run(b, "::notepad off\n::char off\n猫 属于 动物 吗\n::irfront show\n::quit\n",
                  {"AIP_NODATA": "1"})
        checks.append(("AIP_NODATA=1：IR 让位（直接答 0）", "直接答 0" in out))
        out = run(b, "::notepad off\n::char off\n猫 会 飞 吗\n::quit\n", {"AIP_NODATA": "say"})
        checks.append(("AIP_NODATA=say：不让直答补判词", "不 对 ， 猫 -[不 会]-> 飞" not in out))
        out = run(b, "::notepad off\n::char off\n猫 属于 动物 吗\n::quit\n", {"AIP_NODATA": "say"})
        checks.append(("AIP_NODATA=say：关系问句仍回退文本", "对 ， 猫 -[属于]-> 动物" not in out))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 数据消融让位首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
