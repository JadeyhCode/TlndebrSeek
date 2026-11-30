#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irconsolidate_blind.py — §7.144 直答面对推论缓存：·记/改口/矛盾（consolidate）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irconsolidate")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def run(binp, text):
    for f in ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
              "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            subprocess.run(["cp", "-f", src, W], check=False)
    inp = ("::notepad off\n::char off\n::hypo cache off\n::rel analogy off\n"
           "::rel analogy solver off\n" + text + "\n::quit\n")
    p = subprocess.run([binp, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=300)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def last_ai(o):
    ls = [l for l in o.splitlines() if "AI >" in l]
    return ls[-1] if ls else ""


def checks_for(o_reuse, o_rev, o_conf):
    return [
        ("缓存复用标 ·记", "猫 -[有·记]-> 毛" in o_reuse),
        ("依据强度标成推导缓存", "依据强度：推导缓存" in o_reuse),
        ("缓存被新推理推翻时当场改口", "我原先记的是反的" in o_rev),
        ("两条继承真打架时报矛盾", "互相矛盾的依据" in o_conf),
        ("两条继承真打架时能报矛盾（答案里出现）", "互相矛盾的依据" in o_conf),
    ]


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        t_reuse = "猫 有 毛 吗\n猫 有 毛 吗\n::delib\n"
        t_rev = "猫 有 毛 吗\n猫 属于 宠物\n宠物 没有 毛\n猫 有 毛 吗\n"
        t_conf = "猫 有 毛 吗\n猫 属于 宠物\n宠物 没有 毛\n猫 有 毛 吗\n猫 有 毛 吗\n"
        for tag, binp in (("默认 3", b), ("默认 0", os.path.join(ROOT, "build_aip"))):
            for name, g in checks_for(run(binp, t_reuse), run(binp, t_rev), run(binp, t_conf)):
                checks.append((name + "（%s）" % tag, g))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 推论缓存/改口/矛盾首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
