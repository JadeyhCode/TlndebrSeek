#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irpolicywords_blind.py — §7.149 语气尾词/问句尾词 policy 时 IR 让位（policywords）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irpolicywords")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def run(binp, text, policy=None):
    for f in ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
              "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            subprocess.run(["cp", "-f", src, W], check=False)
    if policy is not None:
        with open(os.path.join(W, "policy.txt"), "w", encoding="utf-8") as f:
            f.write(policy)
    inp = ("::notepad off\n::char off\n::hypo cache off\n::rel analogy off\n"
           "::rel analogy solver off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([binp, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=300)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def checks_for(binp):
    d = run(binp, "鸟 吃 石头 吗\n::curious\n")
    t_on = run(binp, "鸟 吃 石头 呢\n::curious\n", "curious_question_tail=呢\n")
    t_off = run(binp, "鸟 吃 石头 吗\n::curious\n", "curious_question_tail=呢\n")
    return [
        ("默认 吗 问句入队", "鸟 吃 石头 吗" in d),
        ("尾词=呢 时 呢 句入队", "鸟 吃 石头 呢" in t_on),
        ("尾词=呢 时仍走文本（不崩）", "好奇" in t_off or "队列" in t_off),
    ]


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        for name, g in checks_for(b):
            checks.append((name + "（默认 3）", g))
        for name, g in checks_for(os.path.join(ROOT, "build_aip")):
            checks.append((name + "（默认 0）", g))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 问句尾词 policy 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
