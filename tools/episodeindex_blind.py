#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""episodeindex_blind.py — v0.09h §13.5 合并符号索引/剪枝首跑。"""
import os, shutil, subprocess, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","episodeindex")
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
    prep(); setup="::merge apply e7 8c k\n::episode set e1 猫\n"
    out=run(setup+"::episode index\n::episode prune\n")
    checks=[("索引命中合并键","键=1 项=1 唯一键桶=1 可剪枝=1" in out),("prune 同读数",out.count("键=1 项=1 唯一键桶=1 可剪枝=1")==2)]
    checks.append(("无合并键为0",run("::episode set e1 猫\n::episode index\n").count("键=0")>=1))
    run(setup+"::save e.bin\n")
    checks.append(("存读后索引","键=1 项=1 唯一键桶=1 可剪枝=1" in run("::episode index\n",model="e.bin")))
    checks.append(("消融","集] 关（AIP_NOEPISODE=1" in run("::episode index\n",env_extra={"AIP_NOEPISODE":"1"})))
    checks.append(("语义不变","对 ， 猫 -[属于]-> 动物" in run("猫 属于 动物 吗\n")))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> 合并键索引首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
