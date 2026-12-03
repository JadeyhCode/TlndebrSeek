#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dimseam_blind.py — v0.09g §12.3 时间/比较维度只读表示首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "dimseam")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
         "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, exist_ok=True)
    for f in FILES:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy2(src, W)


def run(text, model="model.bin", env_extra=None):
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    inp = ("::notepad off\n::char off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", model],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    checks = []
    out = run("::dim time 点 2026\n::dim cmp 大于 5 3\n::dim stats\n"
              "::dim 时 点\n::dim 比 大于\n::dim time 点 2026\n::dim stats\n")
    checks.append(("登记时间/比较", "时间标记=1 比较标记=1" in out))
    checks.append(("时间值可查", "时 点：2026" in out))
    checks.append(("比较两侧可查", "比 大于：5 3" in out))
    checks.append(("重复登记幂等", out.count("时间标记=1 比较标记=1") == 2))
    checks.append(("非法时间类型拒绝", "用法：" in run("::dim time 刻 2026\n")))
    checks.append(("非法比较符拒绝", "用法：" in run("::dim cmp 约等于 5 3\n")))
    run("::dim time 点 2026\n::save d.bin\n")
    after = run("::dim stats\n::dim 时 点\n", model="d.bin")
    checks.append(("存读后维度仍在", "时间标记=1 比较标记=0" in after and "时 点：2026" in after))
    off = run("::dim time 点 2026\n::dim stats\n", env_extra={"AIP_NODIM": "1"})
    checks.append(("AIP_NODIM=1 消融", "维度] 关（AIP_NODIM=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("不参与推理（无 -[比]-> 形式）", "-[比:->" not in out))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 时间/比较维度首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
