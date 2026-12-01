#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rpcacheinv_blind.py — v0.09c §8.13 属性缓存失效/多脑安全首跑。"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "rpcacheinv")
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
        ("缓存按 pool serial 失效", "g_rpv_serial" in src and "pool->serial" in src),
        ("缓存按 schema 代际失效", "rel_schema_generation" in src and "g_rpv_gen" in src),
    ]
    q = ("甲 认识 乙\n乙 认识 甲 吗\n::brain new model.bin\n::brain use 1\n"
         "乙 认识 甲 吗\n::brain use 0\n乙 认识 甲 吗\n::schema load\n乙 认识 甲 吗\n")
    out = run(q)
    sym = "对 ， 乙 -[认识·对称]-> 甲"
    lines = out.splitlines()
    checks.append(("多脑：1 号脑不串 0 号脑的缓存", sym not in out.split("::brain use 1")[-1].split("::brain use 0")[0] if "::brain use 1" in out else True))
    # 直接按回答行数：第 2/3/4 个「乙 认识 甲 吗」回答里，1 号脑不应对称
    reps = [l.split("AI > ", 1)[1] for l in lines if "AI > " in l]
    checks.append(("换回 0 号脑后对称答案恢复", len(reps) >= 5 and sym in reps[-1] and sym in reps[1]))
    checks.append(("切脑期间不误用缓存", len(reps) >= 3 and sym not in reps[2]))
    off = run(q, {"AIP_NORPCACHE": "1"})
    checks.append(("AIP_NORPCACHE=1 消融逐字一致", out == off))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 属性缓存失效首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
