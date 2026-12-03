#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""episodesupport_blind.py — v0.09h §13.4 支持度−反例首跑。"""
import os, shutil, subprocess, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","episodesupport")
FILES=("model.bin","patterns.txt","frames.txt","relations.txt","relations_beh.txt","dims.txt","relprops.txt","policy.txt")
def prep():
    shutil.rmtree(W,ignore_errors=True); os.makedirs(W,exist_ok=True)
    for f in FILES:
        s=os.path.join(ROOT,f)
        if os.path.isfile(s): shutil.copy2(s,W)
def run(text,model="model.bin",env_extra=None):
    e=dict(os.environ)
    if env_extra: e.update(env_extra)
    p=subprocess.run([os.path.join(ROOT,"build_aip"),"--model",model],input=("::notepad off\n::char off\n"+text.rstrip("\n")+"\n::quit\n").encode(),capture_output=True,cwd=W,timeout=300,env=e)
    return (p.stdout+p.stderr).decode("utf-8","replace")
def main():
    prep(); base="::episode set e1 猫 鱼\n::episode set e2 猫 狗\n::episode set e3 鱼 狗\n"
    out=run(base+"::episode support 猫 鱼\n::episode support 猫\n")
    checks=[("支持+两侧反例","support=1 反例A=1 反例B=1 总=3" in out),("单项支持","支持 猫：support=2 反例A=0 反例B=0 总=3" in out)]
    run(base+"::save e.bin\n")
    checks.append(("存读后支持","support=1 反例A=1 反例B=1" in run("::episode support 猫 鱼\n",model="e.bin")))
    checks.append(("空集0","support=0 反例A=0 反例B=0 总=0" in run("::episode support 猫 鱼\n")))
    checks.append(("消融","集] 关（AIP_NOEPISODE=1" in run("::episode support 猫 鱼\n",env_extra={"AIP_NOEPISODE":"1"})))
    checks.append(("语义不变","对 ， 猫 -[属于]-> 动物" in run("猫 属于 动物 吗\n")))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> 支持度−反例首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
