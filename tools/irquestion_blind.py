#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irquestion_blind.py — §7.129 IR 直写陈述的开放问句守卫首跑。"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "build_aip")
W = os.path.join(ROOT, "_t", "irquestion")
BASE = open(os.path.join(ROOT, "policy.txt"), encoding="utf-8").read()


def run(pol, inp):
    txt = [l for l in BASE.splitlines() if not l.startswith("ir_front=")]
    txt.append("ir_front=%d" % pol)
    open(os.path.join(W, "policy.txt"), "w", encoding="utf-8").write("\n".join(txt) + "\n")
    p = subprocess.run([BIN, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=180)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def ans(out):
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
    pre = "::notepad off\n::char off\n"
    o3 = run(3, pre + "他属于什么\n::quit\n")
    checks.append(("开放问句不被当陈述学（无 记下 了）", "记下 了" not in o3))
    checks.append(("开放问句回退文本拒答（没记过/不编）",
                   "没 记 过" in o3 or "不 编" in o3))

    o0 = run(0, pre + "他属于什么\n::quit\n")
    checks.append(("文本/IR 对开放问句答复一致", ans(o0) == ans(o3)))

    o3 = run(3, pre + "猫 属于 什么\n::rel 猫\n::quit\n")
    checks.append(("问句不写 猫→什么 边", "什么" not in "".join(
        l for l in o3.splitlines() if "猫 --[" in l)))

    o3 = run(3, pre + "猫 属于 动物 吗\n::quit\n")
    checks.append(("正常是非问仍直答", "对 ， 猫 -[属于]-> 动物" in o3))

    o1 = run(3, pre + "他属于什么\n::quit\n")
    o2 = run(3, pre + "他属于什么\n::quit\n")
    checks.append(("读数确定（两次一致）", o1 == o2))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> 开放问句守卫首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
