#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""constructapply_blind.py — v0.09f §11.8 合一执行/回滚首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "constructapply")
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
    out = run("::construct define 及物 主语 动词 宾语\n::construct apply 及物 猫 吃 鱼\n"
              "::construct applied 及物\n")
    checks.append(("apply 写普通标记与绑定边", "[应用:及物:1]" in out and "3 条绑定边" in out))
    checks.append(("applied 1 条生效", "1 条生效 / 0 条回滚" in out))
    log = open(os.path.join(W, "_t", "construct.tsv"), encoding="utf-8").read().splitlines()
    checks.append(("日志记 apply", len(log) >= 1 and "apply" in log[0] and "及物" in log[0]))
    run("::construct define 及物 主语 动词 宾语\n::construct apply 及物 猫 吃 鱼\n::save a.bin\n")
    after = run("::construct applied 及物\n", model="a.bin")
    checks.append(("存读后应用仍在", "1 条生效 / 0 条回滚" in after))
    rb = run("::construct define 及物 主语 动词 宾语\n::construct apply 及物 猫 吃 鱼\n"
             "::construct rollback 及物\n::construct applied 及物\n::construct apply 及物 猫 吃 鱼\n")
    checks.append(("回滚后 0 生效且拒绝重写",
                   "0 条生效 / 1 条回滚" in rb and "已回滚（不重写）" in rb))
    bad = run("::construct define 及物 主语 动词 宾语\n::construct apply 及物 猫 吃\n")
    checks.append(("长度不符不写图", "不写图" in bad and "[应用:" not in bad))
    off = run("::construct define 及物 主语 动词 宾语\n::construct apply 及物 猫 吃 鱼\n",
              env_extra={"AIP_NOAPPLY": "1"})
    checks.append(("AIP_NOAPPLY=1 消融", "apply 关（AIP_NOAPPLY=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 构式合一执行首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
