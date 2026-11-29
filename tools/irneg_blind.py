#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irneg_blind.py — §7.122 ir_front=3 否定/假值问句直接处理首跑。"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "build_aip")
W = os.path.join(ROOT, "_t", "irneg")
BASE = open(os.path.join(ROOT, "policy.txt"), encoding="utf-8").read()
CORPUS = ("猫 属于 动物\n猫 不 属于 植物\n猫 喜欢 鱼\n")
Q = ("猫 属于 动物 吗\n猫 属于 植物 吗\n猫 不 属于 植物 吗\n猫 不 属于 动物 吗\n"
     "猫 喜欢 鱼 吗\n猫 不 喜欢 鱼 吗\n猫 属于 石头 吗\n")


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
    pre = "::notepad off\n::char off\n" + CORPUS
    def qa(xs):
        out = []
        for x in xs:
            if x.startswith("我 知道"):
                continue
            for p in ("大概，", "估计，", "应该，", "大概 吧，"):
                if x.startswith(p):
                    x = x[len(p):]
                    break
            out.append(x)
        return out
    off = qa(answers(run("ir_front=0", pre + Q + "::quit\n")))
    on3 = qa(answers(run("ir_front=3", pre + Q + "::quit\n")))
    checks.append(("7 问逐字一致", len(off) == 7 and off == on3))
    checks.append(("肯定真：对/正边", on3[0] == "对 ， 猫 -[属于]-> 动物"))
    checks.append(("肯定假：不对/不 属于·独占", on3[1] == "不 对 ， 猫 -[不 属于·独占]-> 植物"))
    checks.append(("否定真：对/不 属于", on3[2] == "对 ， 猫 -[不 属于]-> 植物"))
    checks.append(("否定假：不对/正边", on3[3] == "不 对 ， 猫 -[属于]-> 动物"))
    checks.append(("多值关系否定假：不对/正边", on3[5] == "不 对 ， 猫 -[喜欢]-> 鱼"))

    out = run("ir_front=3", pre + Q + "::irfront show\n::quit\n")
    checks.append(("直接答计数=9（3 陈述 + 6 问）", "直接答 9" in out))

    o1 = run("ir_front=3", pre + Q + "::quit\n")
    o2 = run("ir_front=3", pre + Q + "::quit\n")
    checks.append(("读数确定（两次一致）", o1 == o2))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> IR 否定/假值直答首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
