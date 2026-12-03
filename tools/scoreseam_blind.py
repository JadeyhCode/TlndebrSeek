#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scoreseam_blind.py — v0.09g §12.7 评分只读表示首跑。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","scoreseam")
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
    prep(); base="::score set 猫 80\n::score set 猫 90\n"
    out=run(base+"::score get 猫\n::score stats\n")
    checks=[("后写覆盖", "猫 = 90" in out),("统计两条", "评分标记=2" in out)]
    run(base+"::save s.bin\n")
    after=run("::score get 猫\n",model="s.bin")
    checks.append(("存读后评分仍在","猫 = 90" in after))
    checks.append(("越界拒绝","用法：" in run("::score set 猫 101\n")))
    checks.append(("无评分明确失败","没有" in run("::score get 不存在\n")))
    off=run("::score set 猫 80\n::score stats\n",env_extra={"AIP_NOSCORE":"1"})
    checks.append(("AIP_NOSCORE=1 消融","评分] 关（AIP_NOSCORE=1" in off))
    sem=run("猫 属于 动物 吗\n"); checks.append(("语义答案不变","对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("不接生成","不接生成" in out))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> 评分首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
