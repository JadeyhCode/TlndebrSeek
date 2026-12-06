#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irv11axis_blind.py — v0.11g：通用性分轴证据（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irv11axis")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt", "relations.schema")


def prep():
    shutil.rmtree(W, ignore_errors=True); os.makedirs(W, exist_ok=True)
    for f in FILES:
        s = os.path.join(ROOT, f)
        if os.path.isfile(s): shutil.copy2(s, W)


def run(text):
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=(text.rstrip("\n") + "\n::quit\n").encode(),
                       capture_output=True, cwd=W, timeout=120)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    rep = run("::ggeneral report\n::ggeneral release\n")
    rep2 = run("::ggeneral report\n")
    ev = run("::gadapt check\n::gterm unify f(?x) = f(a)\n"
             "::gtsearch prove f(f(a)) => a | f(?x) => ?x\n"
             "::gfol prove Q | P ; ~P v Q\n"
             "::ghorn prove Q(a) | P(a) ; Q(?x) :- P(?x)\n"
             "::glearn induce Q | + a,b ; - b\n"
             "::gxmodal add text cat cat\n::gxmodal add vision img cat\n::gxmodal verify cat\n"
             "::gcont add 猫 属于 动物 source=user\n::gcont query 猫 属于\n::gcont rollback 猫 属于\n")
    checks = [
        ("七轴", rep.count("axis=") == 7),
        ("不合并总分", "total_score=forbidden" in rep),
        ("发布待确认", "release=NO user_confirm_required=1" in rep),
        ("表示", "term" in rep and "UTM" in rep),
        ("推理", "命题归结" in rep),
        ("学习", "规则归纳" in rep),
        ("接口", "text/chars/vision" in rep),
        ("证据运行", "check=1" in ev and "unify=1" in ev and "status=proved" in ev and "verify=1" in ev),
        ("确定性", [l for l in rep.splitlines() if "axis=" in l] == [l for l in rep2.splitlines() if "axis=" in l]),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irv11axis 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
