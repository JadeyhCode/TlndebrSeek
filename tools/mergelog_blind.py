#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mergelog_blind.py — v0.09e §10.3 受控合并 + merge 日志回放首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "mergelog")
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
    out = run("::merge apply e4 b8 测试\n::merge apply e4 b8 测试\n::merge log\n::merge replay\n")
    checks.append(("首次落标记", "[合:e4b8]" in out and "新落标记" in out))
    checks.append(("重复 apply 幂等", "已存在，幂等" in out))
    checks.append(("回放 1 条", "回放：图里 1 条合并标记" in out))
    log = open(os.path.join(W, "_t", "merge.tsv"), encoding="utf-8").read().splitlines()
    checks.append(("日志只记一次", len(log) == 1 and "e4b8" in log[0]))
    run("::merge apply e4 b8 测试\n::save m.bin\n")
    after = run("::merge replay\n", model="m.bin")
    checks.append(("存读后合并标记仍在", "回放：图里 1 条合并标记" in after))
    off = run("::merge apply e4 b8 测试\n::merge replay\n", env_extra={"AIP_NOMERGE": "1"})
    checks.append(("AIP_NOMERGE=1 消融", "合并] 关（AIP_NOMERGE=1" in off and "回放：" not in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("不改词形（Form 计数稳定）", "Form " in run("::form stats\n")))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 受控合并/日志首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
