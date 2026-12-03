#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""discourseseam_blind.py — v0.09g §12.6 话语关系只读表示首跑。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "discourseseam")
FILES = ("model.bin","patterns.txt","frames.txt","relations.txt","relations_beh.txt","dims.txt","relprops.txt","policy.txt")
def prep():
    shutil.rmtree(W, ignore_errors=True); os.makedirs(W, exist_ok=True)
    for f in FILES:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src): shutil.copy2(src, W)
def run(text, model="model.bin", env_extra=None):
    e = dict(os.environ)
    if env_extra: e.update(env_extra)
    inp = "::notepad off\n::char off\n" + text.rstrip("\n") + "\n::quit\n"
    p = subprocess.run([os.path.join(ROOT,"build_aip"),"--model",model],input=inp.encode(),capture_output=True,cwd=W,timeout=300,env=e)
    return (p.stdout+p.stderr).decode("utf-8","replace")
def main():
    prep()
    base = "猫 属于 动物 吗\n猫 有 毛 吗\n"
    out = run(base + "::discourse set 因果 1 2\n::discourse show 因果\n::discourse stats\n")
    checks = [("关系可存/可查","[话系:因果:1]" in out and "因果：[话系:因果:1]" in out),
              ("统计一条","关系标记=1" in out)]
    run(base + "::discourse set 因果 1 2\n::save d.bin\n")
    after = run("::discourse show 因果\n", model="d.bin")
    checks.append(("存读后关系仍在","[话系:因果:1]" in after))
    bad = run(base + "::discourse set 因果 1 99\n")
    checks.append(("句不存在不写图","失败" in bad and "不写图" in bad))
    inv = run(base + "::discourse set 因为 1 2\n")
    checks.append(("非法关系拒绝","用法：" in inv))
    off = run(base + "::discourse set 因果 1 2\n::discourse stats\n", env_extra={"AIP_NODISCOURSE":"1"})
    checks.append(("AIP_NODISCOURSE=1 消融","话语] 关（AIP_NODISCOURSE=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变","对 ， 猫 -[属于]-> 动物" in sem))
    ok = sum(1 for _, g in checks if g)
    for n,g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 话语关系首跑：%d/%d" % (ok,len(checks)))
    return 0 if ok==len(checks) else 1
if __name__ == "__main__": sys.exit(main())
