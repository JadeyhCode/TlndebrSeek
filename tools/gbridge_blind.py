#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gbridge_blind.py — v0.10 迁移：生产问答并行路径对拍（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "gbridge")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True); os.makedirs(W, exist_ok=True)
    for f in FILES:
        s = os.path.join(ROOT, f)
        if os.path.isfile(s): shutil.copy2(s, W)


def ask(text, bridge):
    e = dict(os.environ)
    if bridge: e["AIP_GBRIDGE"] = "1"
    else: e.pop("AIP_GBRIDGE", None)
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=(text + "\n::quit\n").encode(), capture_output=True,
                       cwd=W, timeout=120, env=e)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    lines = [l.split("AI > ", 1)[1] for l in out.splitlines() if "AI > " in l]
    return lines[0] if lines else ""


def main():
    prep()
    qs = ["猫 属于 动物 吗", "狗 属于 动物 吗", "鸟 会 飞 吗", "猫 怕 狗 吗"]
    def verdict(x):
        return "对" if x.startswith("对") else ("不 对" if x.startswith("不 对") else x)
    pairs = [(q, ask(q, False), ask(q, True)) for q in qs]
    trans = "猫 属于 生物 吗"
    t0, t1 = ask(trans, False), ask(trans, True)
    neg = "猫 属于 鸟 吗"
    n0, n1 = ask(neg, False), ask(neg, True)
    off = ask("猫 属于 动物 吗", False)
    checks = [
        ("直接边 1", verdict(pairs[0][1]) == verdict(pairs[0][2]) and "--[" in pairs[0][2]),
        ("直接边 2", verdict(pairs[1][1]) == verdict(pairs[1][2]) and "--[" in pairs[1][2]),
        ("直接边 3", verdict(pairs[2][1]) == verdict(pairs[2][2]) and "--[" in pairs[2][2]),
        ("直接边 4", verdict(pairs[3][1]) == verdict(pairs[3][2]) and "--[" in pairs[3][2]),
        ("传递回退", t0 == t1 and "传递" in t1 and "--[" not in t1),
        ("否定一致", verdict(n0) == verdict(n1)),
        ("默认关", off == pairs[0][1] and "--[" not in off),
        ("无 panic", "panic" not in off.lower()),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> gbridge 对拍：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
