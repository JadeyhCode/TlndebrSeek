#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""linearseam_blind.py — v0.09g §12.5 线性化顺序只读表示首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "linearseam")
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
    out = run("::linear set 属于 猫 动物\n::linear show 属于\n::linear stats\n")
    checks.append(("顺序可存/可查", "属于 的顺序：猫|动物" in out))
    checks.append(("统计一条", "顺序标记=1" in out))
    second = run("::linear set 属于 猫 动物\n::linear set 属于 动物 猫\n::linear show 属于\n")
    checks.append(("后写覆盖先写", "属于 的顺序：动物|猫" in second))
    run("::linear set 属于 猫 动物\n::save l.bin\n")
    after = run("::linear show 属于\n", model="l.bin")
    checks.append(("存读后顺序仍在", "属于 的顺序：猫|动物" in after))
    miss = run("::linear show 不存在\n")
    checks.append(("无顺序明确失败", "没有" in miss))
    off = run("::linear set 属于 猫 动物\n::linear stats\n", env_extra={"AIP_NOLINEAR": "1"})
    checks.append(("AIP_NOLINEAR=1 消融", "线性] 关（AIP_NOLINEAR=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("不接生成（只读表示）", "不接生成" in out))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 线性化顺序首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
