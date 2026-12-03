#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""episoderecall_blind.py — v0.09h §13.2 episode 检索键首跑。"""
import os, shutil, subprocess, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","episoderecall")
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
    prep(); base="::episode set e1 猫 鱼\n::episode set e2 猫 狗\n"
    out=run(base+"::episode find 猫\n::episode find 鱼\n::episode find 鸟\n")
    checks=[("多命中","猫：e1 e2（2 命中）" in out),("单命中","鱼：e1（1 命中）" in out),("无命中","猫" in out and "0 命中" in out)]
    run(base+"::save e.bin\n")
    checks.append(("存读后检索","猫：e1 e2" in run("::episode find 猫\n",model="e.bin")))
    checks.append(("消融","集] 关（AIP_NOEPISODE=1" in run("::episode find 猫\n",env_extra={"AIP_NOEPISODE":"1"})))
    checks.append(("语义不变","对 ， 猫 -[属于]-> 动物" in run("猫 属于 动物 吗\n")))
    checks.append(("检索只读（重复一致）",run("::episode find 猫\n")==run("::episode find 猫\n")))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> episode 检索首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
