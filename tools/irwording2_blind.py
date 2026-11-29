#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irwording2_blind.py — §7.127 独占冲突提示对齐首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "build_aip")
TOOL = os.path.join(ROOT, "tools", "irfront3_decision.py")
W = os.path.join(ROOT, "_t", "irwording2")
BASE = open(os.path.join(ROOT, "policy.txt"), encoding="utf-8").read()
CORPUS = "::notepad off\n::char off\n动物 属于 生物\n动物 属于 房子\n"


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
    off = run(0, CORPUS + "::quit\n")
    on = run(3, CORPUS + "::quit\n")
    checks.append(("冲突提示逐字一致（还记着 生物/跟它冲突）",
                   "另外 我 这 儿 还 记 着 动物 属于 生物" in on and
                   "另外 我 这 儿 还 记 着 动物 属于 生物" in off and
                   "要 我 改 掉 旧 的 吗" in on))
    checks.append(("文本/IR 两整句逐字一致",
                   [l for l in off.splitlines() if "AI >" in l] ==
                   [l for l in on.splitlines() if "AI >" in l]))

    out = run(3, CORPUS + "动物 属于 房子\n::quit\n")
    checks.append(("重复同对 ⇒ 我 知道", "我 知道 ： 动物 属于 房子" in out))

    # 包含关系不算冲突：猫 属于 动物 后学 猫 属于 鱼（鱼 属于 动物）
    off2 = run(0, "::notepad off\n::char off\n猫 属于 鱼\n::quit\n")
    on2 = run(3, "::notepad off\n::char off\n猫 属于 鱼\n::quit\n")
    checks.append(("包含关系不提示冲突（文本/IR 一致）",
                   "冲突" not in on2 and
                   [l for l in off2.splitlines() if "AI >" in l] ==
                   [l for l in on2.splitlines() if "AI >" in l]))

    out = run(3, CORPUS + "::rel 动物\n::quit\n")
    checks.append(("边集不变（生物/房子都在）",
                   "动物 --[属于]--> 生物" in out and "动物 --[属于]--> 房子" in out))

    p = subprocess.run([sys.executable, TOOL, "--quick"], capture_output=True, cwd=ROOT, timeout=600)
    so = (p.stdout + p.stderr).decode("utf-8", "replace")
    m = re.search(r"直接答=(\d+) changed=(\d+)", so)
    checks.append(("50 句差异 =0（对齐后；此前 11）", bool(m) and int(m.group(2)) == 0))

    o1 = run(3, CORPUS + "::quit\n")
    o2 = run(3, CORPUS + "::quit\n")
    checks.append(("读数确定（两次一致）", o1 == o2))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> 独占冲突提示对齐首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
