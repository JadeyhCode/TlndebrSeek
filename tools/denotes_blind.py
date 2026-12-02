#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""denotes_blind.py — v0.09d §9.5 话语 denotes 义项 / use-mention 区分首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "denotes")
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
    out = run("猫 属于 动物 吗\n::utter 1\n::utter 2\n")
    checks.append(("用户话语有 realizes", "realizes：猫 属于 动物 吗" in out))
    checks.append(("用户话语有 denotes 义项", "denotes：[义:" in out))
    checks.append(("realizes 与 denotes 分开两行",
                   "realizes：" in out and "denotes：" in out))
    run("猫 属于 动物 吗\n::save d.bin\n")
    after = run("::utter 1\n", model="d.bin")
    checks.append(("存读后 denotes 边仍在", "denotes：[义:" in after))
    off = run("猫 属于 动物 吗\n::utter 1\n", env_extra={"AIP_NODENOTES": "1"})
    checks.append(("AIP_NODENOTES=1 消融（无 denotes）",
                   "denotes：-" in off and "realizes：猫" in off))
    merge = run("::concept merge 猫 狗\n猫 属于 动物 吗\n::utter 1\n")
    checks.append(("合并后 denotes 用合并后的概念 id",
                   "denotes：[义:" in merge and "[义:54]" in merge))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("denotes 是普通边（不显示关系名）", "-[denotes]->" not in out))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 话语 denotes 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
