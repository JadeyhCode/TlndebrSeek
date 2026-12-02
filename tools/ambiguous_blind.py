#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ambiguous_blind.py — v0.09d §9.7 ambiguous-with 多义视图首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "ambiguous")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
         "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, exist_ok=True)
    for f in FILES:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy2(src, W)


def run(text, model="model.bin", env_extra=None):
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    inp = ("::notepad off\n::char off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", model],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    checks = []
    base = run("::sense 猫\n")
    checks.append(("默认单义 歧义度=1", "歧义度=1" in base))
    out = run("::sense alt 猫 家猫\n::sense alt 猫 猫科动物\n::sense 猫\n")
    checks.append(("两个备选 → 歧义度=3", "歧义度=3" in out))
    checks.append(("备选标签可见", "备选=家猫" in out and "备选=猫科动物" in out))
    run("::sense alt 猫 家猫\n::sense alt 猫 猫科动物\n::save a.bin\n")
    after = run("::sense 猫\n", model="a.bin")
    checks.append(("存读后歧义度仍在", "歧义度=3" in after and "备选=家猫" in after))
    off = run("::sense alt 猫 家猫\n::sense 猫\n", env_extra={"AIP_NOAMBIG": "1"})
    checks.append(("AIP_NOAMBIG=1 消融（备选加不上）",
                   "备选没加上" in off and "歧义度=" not in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("多义是普通边（不显示关系名）", "-[ambiguous" not in out))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> ambiguous-with 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
