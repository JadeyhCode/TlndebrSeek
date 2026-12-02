#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""constructsubgraph_blind.py — v0.09f §11.5 子图替换只读模拟首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "constructsubgraph")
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
    out = run("::construct define 及物 主语 动词 宾语\n::construct subgraph 及物 猫 吃 鱼\n")
    checks.append(("子图计数正确", "槽=3 节点=4 边=3" in out))
    checks.append(("三条绑定边按槽序", all(x in out for x in ["-[主语]-> 猫", "-[动词]-> 吃", "-[宾语]-> 鱼"])))
    checks.append(("绑定带概念/词形 id", "概念#" in out and "词形#" in out))
    bad = run("::construct define 及物 主语 动词 宾语\n::construct subgraph 及物 猫 吃\n")
    checks.append(("长度不符不产物", "未产出子图" in bad and "边1" not in bad))
    unk = run("::construct define 及物 主语 动词 宾语\n::construct subgraph 及物 猫 吃 恐龙\n")
    checks.append(("词缺失不产物", "不在图里" in unk and "边1" not in unk))
    run("::construct define 及物 主语 动词 宾语\n::save s.bin\n")
    after = run("::construct subgraph 及物 猫 吃 鱼\n", model="s.bin")
    checks.append(("存读后子图一致", "槽=3 节点=4 边=3" in after and "-[主语]-> 猫" in after))
    off = run("::construct define 及物 主语 动词 宾语\n::construct subgraph 及物 猫 吃 鱼\n",
              env_extra={"AIP_NOCONSTRUCT": "1"})
    checks.append(("AIP_NOCONSTRUCT=1 消融", "构式] 关（AIP_NOCONSTRUCT=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("只读模拟稳定",
                   run("::construct define 及物 主语 动词 宾语\n::construct subgraph 及物 猫 吃 鱼\n") == out))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 构式子图模拟首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
