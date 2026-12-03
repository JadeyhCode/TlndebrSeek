#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""semaudit_blind.py — v0.09g §12.8 语义/生成表示审计首跑。"""
import os, re, shutil, subprocess, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","semaudit")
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
    checks.append(("空表 0 违规",bad0(run("::semaudit\n"))))
    setup=("::quant set 每 猫\n::neg set 不 猫会飞\n::dim time 点 2026\n::dim cmp 大于 5 3\n"
           "::realize set 属于 {主语} 属于 {宾语}\n::linear set 属于 猫 动物\n::score set 猫 90\n"
           "猫 属于 动物 吗\n::discourse set 因果 1 2\n::semaudit\n")
    out=run(setup)
    checks.append(("全部类型登记后 0 违规",bad0(out)))
    checks.append(("计数齐全","量词=1 否定=1 维度=2 模板=1 线性=1 话语=1 评分=1" in out))
    run(setup.split("::semaudit")[0]+"::save s.bin\n")
    after=run("::semaudit\n",model="s.bin")
    checks.append(("存读后 0 违规",bad0(after)))
    off=run("::semaudit\n",env_extra={"AIP_NOSEMANTICAUDIT":"1"})
    checks.append(("AIP_NOSEMANTICAUDIT=1 消融","语义审计] 关（AIP_NOSEMANTICAUDIT=1" in off))
    sem=run("猫 属于 动物 吗\n"); checks.append(("语义答案不变","对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("审计只读（两次一致）",run("::semaudit\n")==run("::semaudit\n")))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> 语义表示审计首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
