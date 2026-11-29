#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irtrans_blind.py — §7.123 ir_front=3 传递/继承真值直答（给链）首跑。"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "build_aip")
W = os.path.join(ROOT, "_t", "irtrans")
BASE = open(os.path.join(ROOT, "policy.txt"), encoding="utf-8").read()
CORPUS = "甲 属于 乙\n乙 属于 丙\n"
CHAIN = "对 ， 甲 -[属于·传递]-> 乙 ； 乙 -[属于]-> 丙"


def run(pol, inp):
    txt = [l for l in BASE.splitlines() if not l.startswith("ir_front=")]
    if pol:
        txt.append(pol)
    open(os.path.join(W, "policy.txt"), "w", encoding="utf-8").write("\n".join(txt) + "\n")
    p = subprocess.run([BIN, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=180)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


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
    out = run("ir_front=3", pre + "甲 属于 丙 吗\n::quit\n")
    checks.append(("传递真值直接给链（逐字）", CHAIN in out))
    out3 = run("ir_front=3", pre + "甲 属于 丙 吗\n::irfront show\n::quit\n")
    checks.append(("直接答计数=3（2 新词陈述 + 1 链）", "直接答 3" in out3))

    off = run("ir_front=0", pre + "甲 属于 丙 吗\n::quit\n")
    checks.append(("文本路径同一条链", CHAIN in off))

    out = run("ir_front=3", pre + "丙 属于 甲 吗\n::irfront show\n::quit\n")
    checks.append(("反向不可证回退（直接答 2=两条陈述，无链）", "直接答 2" in out))

    out = run("ir_front=3", pre + "甲 喜欢 丙 吗\n::quit\n")
    checks.append(("非传递关系不强推（不问链）", CHAIN not in out and "属于·传递" not in out))

    o1 = run("ir_front=3", pre + "甲 属于 丙 吗\n::quit\n")
    o2 = run("ir_front=3", pre + "甲 属于 丙 吗\n::quit\n")
    checks.append(("读数确定（两次一致）", o1 == o2))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> IR 传递真值直答首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
