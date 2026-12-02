#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""constructdepth_blind.py — v0.09f §11.4 嵌套深度上限/合失败降级首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "constructdepth")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
         "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, exist_ok=True)
    for f in FILES:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy2(src, W)


def run(text, env_extra=None, policy=None):
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    if policy is not None:
        with open(os.path.join(W, "policy.txt"), "w", encoding="utf-8") as f:
            f.write(policy)
    inp = ("::notepad off\n::char off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    checks = []
    out = run("::construct define 及物 主语 动词 宾语\n::construct define 双及物 主语 及物\n::construct depth 双及物\n")
    checks.append(("两层嵌套可定义", "（嵌套深度 1）" in out and "（嵌套深度 2）" in out))
    checks.append(("depth 报 2", "双及物 的嵌套深度=2（上限 2）" in out))
    over = run("::construct define 及物 主语 动词 宾语\n::construct define 双及物 主语 及物\n"
               "::construct define 三及物 主语 双及物\n::construct depth 三及物\n")
    checks.append(("超限拒绝且不产物", "拒绝定义 三及物：嵌套深度 3" in over and "降级：不产生构式" in over))
    checks.append(("拒绝后 depth 0", "三及物 的嵌套深度=0" in over))
    cyc = run("::construct define 自环 自环\n")
    checks.append(("自环拒绝", "指向自身" in cyc and "降级" in cyc))
    raised = run("::construct define 及物 主语 动词 宾语\n::construct define 双及物 主语 及物\n"
                 "::construct define 三及物 主语 双及物\n::construct depth 三及物\n",
                 policy="construct_max_depth=3\n")
    checks.append(("放宽上限后可定义三层", "（嵌套深度 3）" in raised and "三及物 的嵌套深度=3" in raised))
    off = run("::construct define 及物 主语 动词 宾语\n", env_extra={"AIP_NOCONSTRUCT": "1"})
    checks.append(("AIP_NOCONSTRUCT=1 消融", "构式] 关（AIP_NOCONSTRUCT=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("只读语义（不自动合一）", "合一完成" not in out))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 构式嵌套深度首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
