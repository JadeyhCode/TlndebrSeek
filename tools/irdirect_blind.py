#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irdirect_blind.py — §7.120 核直接吃 IR（ir_front=3，仅核心肯定真问句）首跑。"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "build_aip")
W = os.path.join(ROOT, "_t", "irdirect")
BASE = open(os.path.join(ROOT, "policy.txt"), encoding="utf-8").read()


def run(pol, inp):
    txt = [l for l in BASE.splitlines() if not l.startswith("ir_front=")]
    if pol:
        txt.append(pol)
    open(os.path.join(W, "policy.txt"), "w", encoding="utf-8").write("\n".join(txt) + "\n")
    p = subprocess.run([BIN, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=180)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def answers(out):
    return [l.split("AI > ", 1)[1] for l in out.splitlines() if "AI > " in l]


def main():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W)
    shutil.copy(BIN, os.path.join(W, "build_aip"))
    shutil.copy(os.path.join(ROOT, "model.bin"), os.path.join(W, "model.bin"))
    for f in ("patterns.txt", "frames.txt", "relations.txt", "relprops.txt",
              "relations_beh.txt", "dims.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy(src, os.path.join(W, f))
    checks = []
    q = ("猫 属于 动物 吗\n猫 属于 植物 吗\n猫 不 属于 植物 吗\n"
         "甲测 谓测 乙测 吗\n::quit\n")

    off = answers(run("ir_front=0", q))
    on3 = answers(run("ir_front=3", q))
    checks.append(("只读 4 问", len(off) == 4 and len(on3) == 4))
    checks.append(("直接答与文本路径逐字一致", off == on3))
    checks.append(("肯定真问句格式保持", on3 and on3[0] == "对 ， 猫 -[属于]-> 动物"))

    out = run("ir_front=3", "猫 属于 动物 吗\n::irfront show\n::quit\n")
    checks.append(("直接答计数=1", "直接答 1" in out))
    out = run("ir_front=3", "猫 属于 植物 吗\n::irfront show\n::quit\n")
    checks.append(("假问句（有负边）直接答：不对 + 直接答 1", "直接答 1" in out and "不 对" in out))
    out = run("ir_front=3", "猫 属于 石头 吗\n::irfront show\n::quit\n")
    checks.append(("无边问句回退：直接答 0", "直接答 0" in out and "不 太 懂" in out))

    out = run("ir_front=3", "猫 属于 动物\n::rel 猫\n::quit\n")
    checks.append(("陈述句仍走文本学习（::rel 有边）", "猫 --[属于]--> 动物" in out))

    o1 = run("ir_front=3", q)
    o2 = run("ir_front=3", q)
    checks.append(("读数确定（两次一致）", o1 == o2))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> 核直接吃 IR 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
