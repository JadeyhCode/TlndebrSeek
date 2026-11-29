#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irassert_blind.py — §7.121 IR 吃陈述（ir_front=3 核心关系直接写边）首跑。"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "build_aip")
W = os.path.join(ROOT, "_t", "irassert")
BASE = open(os.path.join(ROOT, "policy.txt"), encoding="utf-8").read()
CORPUS = "猫 属于 动物\n猫 不 属于 植物\n猫 属于 动物\n"


def run(pol, inp, extra=None):
    txt = [l for l in BASE.splitlines() if not l.startswith("ir_front=")]
    if pol:
        txt.append(pol)
    open(os.path.join(W, "policy.txt"), "w", encoding="utf-8").write("\n".join(txt) + "\n")
    if extra:
        open(os.path.join(W, "d.tsv"), "w", encoding="utf-8").write(extra)
    p = subprocess.run([BIN, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=180)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def edges(out):
    return sorted(l.strip() for l in out.splitlines() if "猫 --[" in l)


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

    off = run("ir_front=0", "::notepad off\n::char off\n" + CORPUS + "::rel 猫\n::quit\n")
    on = run("ir_front=3", "::notepad off\n::char off\n" + CORPUS + "::rel 猫\n::quit\n")
    checks.append(("陈述：文本与 IR 写出的边逐字一致", edges(off) == edges(on) and edges(on)))
    checks.append(("陈述：都显示了 属于/不 属于",
                   "猫 --[属于]--> 动物" in on and "猫 --[不 属于]--> 植物" in on))

    out = run("ir_front=3", "::notepad off\n::char off\n" + CORPUS + "::irfront show\n::quit\n")
    checks.append(("直接写边计数=3", "直接答 3" in out))

    out = run("ir_front=3", "::notepad off\n::char off\n猫 属于 动物\n猫 属于 动物 吗\n::quit\n")
    checks.append(("IR 写边后 IR 问句可直接答", "对 ， 猫 -[属于]-> 动物" in out))

    out = run("ir_front=3", "::notepad off\n::char off\n::ingest d.tsv\n甲测 谓测 乙测\n::rel 甲测\n::quit\n",
              extra="甲测\t谓测\t乙测\n")
    checks.append(("动态谓语仍回退文本学习（::rel 甲测 有边）", "甲测 --[谓测]--> 乙测" in out))

    o1 = run("ir_front=3", "::notepad off\n::char off\n" + CORPUS + "::rel 猫\n::quit\n")
    o2 = run("ir_front=3", "::notepad off\n::char off\n" + CORPUS + "::rel 猫\n::quit\n")
    checks.append(("读数确定（两次一致）", o1 == o2))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> IR 吃陈述首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
