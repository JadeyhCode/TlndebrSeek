#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""constructseam_blind.py — v0.09f §11.1 构式只读表示首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "constructseam")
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
    out = run("::construct define 及物 主语 动词 宾语\n::construct stats\n::construct 及物\n")
    checks.append(("定义一条构式", "定义 [构式:及物]，槽位 3 个" in out and "已定义 1 条" in out))
    checks.append(("槽位按序可查", "及物：主语 动词 宾语" in out))
    checks.append(("重复定义幂等", "已定义 1 条" in run("::construct define 及物 主语 动词 宾语\n::construct stats\n")))
    run("::construct define 及物 主语 动词 宾语\n::save c.bin\n")
    after = run("::construct stats\n::construct 及物\n", model="c.bin")
    checks.append(("存读后构式仍在", "已定义 1 条" in after and "及物：主语 动词 宾语" in after))
    off = run("::construct define 及物 主语 动词 宾语\n::construct stats\n", env_extra={"AIP_NOCONSTRUCT": "1"})
    checks.append(("AIP_NOCONSTRUCT=1 消融", "构式] 关（AIP_NOCONSTRUCT=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    rel = run("::construct define 及物 主语 动词 宾语\n::rel [构式:及物]\n")
    checks.append(("构式是普通标记节点", "[构式:及物]" in rel))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 构式表示首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
