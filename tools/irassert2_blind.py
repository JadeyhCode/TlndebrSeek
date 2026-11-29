#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irassert2_blind.py — §7.124 IR 陈述对新词直接建池写边首跑。"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "build_aip")
W = os.path.join(ROOT, "_t", "irassert2")
BASE = open(os.path.join(ROOT, "policy.txt"), encoding="utf-8").read()
CORPUS = "甲 属于 乙\n乙 属于 丙\n"


def run(pol, inp, extra=None):
    txt = [l for l in BASE.splitlines() if not l.startswith("ir_front=")]
    if pol:
        txt.append(pol)
    open(os.path.join(W, "policy.txt"), "w", encoding="utf-8").write("\n".join(txt) + "\n")
    if extra is not None:
        open(os.path.join(W, "d.tsv"), "w", encoding="utf-8").write(extra)
    p = subprocess.run([BIN, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=180)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def edges(out, who):
    return sorted(l.strip() for l in out.splitlines() if who + " --[" in l)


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
    out = run("ir_front=3", pre + "::rel 甲\n::rel 乙\n::irfront show\n::quit\n")
    checks.append(("新词陈述直接写边（直接答 2）", "直接答 2" in out))
    checks.append(("甲→乙 边存在", "甲 --[属于]--> 乙" in out))
    checks.append(("乙→丙 边存在", "乙 --[属于]--> 丙" in out))

    off = run("ir_front=0", pre + "::rel 甲\n::rel 乙\n::quit\n")
    checks.append(("文本/IR 写出的边集一致",
                   edges(off, "甲") == edges(out, "甲") and edges(off, "乙") == edges(out, "乙")))

    out = run("ir_front=3", pre + "甲 属于 丙 吗\n::quit\n")
    checks.append(("新词链查询仍可直答", "甲 -[属于·传递]-> 乙 ； 乙 -[属于]-> 丙" in out))

    out = run("ir_front=3", "::notepad off\n::char off\n::ingest d.tsv\n甲测 谓测 乙测\n::rel 甲测\n::irfront show\n::quit\n",
              extra="甲测\t谓测\t乙测\n")
    checks.append(("动态谓语仍回退文本（直接答 0）", "直接答 0" in out and "甲测 --[谓测]--> 乙测" in out))

    o1 = run("ir_front=3", pre + "::rel 甲\n::quit\n")
    o2 = run("ir_front=3", pre + "::rel 甲\n::quit\n")
    checks.append(("读数确定（两次一致）", o1 == o2))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> IR 新词陈述首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
