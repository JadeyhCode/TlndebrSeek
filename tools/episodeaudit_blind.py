#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""episodeaudit_blind.py — v0.09h §13.6 episode 不变量审计首跑。"""
import os,re,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","episodeaudit")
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
def bad0(o):
    m=re.search(r"\*\*违规=(\d+)\*\*",o); return bool(m) and m.group(1)=="0"
def main():
    prep(); checks=[]
    checks.append(("空表0违规",bad0(run("::episode audit\n"))))
    out=run("::episode set e1 猫 鱼\n::episode set e2 猫 狗\n::episode audit\n")
    checks.append(("记录后0违规",bad0(out) and "episode=2 项=4" in out))
    run("::episode set e1 猫 鱼\n::save e.bin\n")
    checks.append(("存读后0违规",bad0(run("::episode audit\n",model="e.bin"))))
    checks.append(("消融","集] 关（AIP_NOEPISODE=1" in run("::episode audit\n",env_extra={"AIP_NOEPISODE":"1"})))
    checks.append(("语义不变","对 ， 猫 -[属于]-> 动物" in run("猫 属于 动物 吗\n")))
    checks.append(("只读一致",run("::episode audit\n")==run("::episode audit\n")))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> episode 审计首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
