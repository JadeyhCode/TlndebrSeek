#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irwording_blind.py — §7.126 IR 陈述外壳对齐文本首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "build_aip")
TOOL = os.path.join(ROOT, "tools", "irfront3_decision.py")
W = os.path.join(ROOT, "_t", "irwording")
BASE = open(os.path.join(ROOT, "policy.txt"), encoding="utf-8").read()
CORPUS = "甲 属于 乙\n甲 属于 乙\n"


def run(pol, inp):
    txt = [l for l in BASE.splitlines() if not l.startswith("ir_front=")]
    txt.append("ir_front=%d" % pol)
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
    pre = "::notepad off\n::char off\n"
    off = run(0, pre + CORPUS + "::quit\n")
    on = run(3, pre + CORPUS + "::quit\n")
    checks.append(("新词陈述外壳：记下 了（与文本一致）",
                   "记下 了 ： 甲 属于 乙" in on and "记下 了 ： 甲 属于 乙" in off))
    checks.append(("重复陈述外壳：我 知道（与文本一致）",
                   "我 知道 ： 甲 属于 乙" in on and "我 知道 ： 甲 属于 乙" in off))
    checks.append(("文本/IR 答复逐字一致",
                   [l for l in off.splitlines() if "AI >" in l] ==
                   [l for l in on.splitlines() if "AI >" in l]))

    out = run(3, pre + CORPUS + "::rel 甲\n::quit\n")
    checks.append(("边集不变", "甲 --[属于]--> 乙" in out))

    p = subprocess.run([sys.executable, TOOL, "--quick"], capture_output=True, cwd=ROOT, timeout=600)
    so = (p.stdout + p.stderr).decode("utf-8", "replace")
    m = re.search(r"直接答=(\d+) changed=(\d+)", so)
    checks.append(("50 句差异 ≤3（对齐后；此前 11）", bool(m) and int(m.group(2)) <= 3 and int(m.group(1)) > 0))

    o1 = run(3, pre + CORPUS + "::quit\n")
    o2 = run(3, pre + CORPUS + "::quit\n")
    checks.append(("读数确定（两次一致）", o1 == o2))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> IR 陈述外壳对齐首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
