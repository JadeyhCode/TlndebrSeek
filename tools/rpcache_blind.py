#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rpcache_blind.py — v0.09c §8.12 RelId→属性视图缓存首跑。"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "rpcache")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
         "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, exist_ok=True)
    for f in FILES:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy2(src, W)


def run(text, env_extra=None):
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    inp = ("::notepad off\n::char off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    src = open(os.path.join(ROOT, "rel.h"), encoding="utf-8").read()
    checks = [
        ("rel.h 有 RelId→视图缓存", "g_rpv" in src and "RELPROP_CACHE_MAX" in src),
        ("缓存有消融口 AIP_NORPCACHE", "AIP_NORPCACHE" in src),
    ]
    q = "甲 认识 乙\n乙 认识 甲 吗\n"
    on = run(q)
    checks.append(("动态关系对称判定照旧", "对 ， 乙 -[认识·对称]-> 甲" in on))
    off = run(q, {"AIP_NORPCACHE": "1"})
    checks.append(("AIP_NORPCACHE=1 消融答案逐字一致", on == off))
    core = "猫 属于 动物 吗\n猫 有 毛 吗\n"
    a = run(core)
    b = run(core, {"AIP_NORPCACHE": "1"})
    checks.append(("核心关系答案不受缓存影响", a == b and "对 ， 猫 -[属于]-> 动物" in a))
    checks.append(("重复查询稳定", run(q) == on))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 属性视图缓存首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
