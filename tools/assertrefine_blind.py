#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""assertrefine_blind.py — v0.09i §14.13 词面断言分类器首跑。"""
import os,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","assertrefine")
FILES=("model.bin","patterns.txt","frames.txt","relations.txt","relations_beh.txt","dims.txt","relprops.txt","policy.txt")
def prep():
    shutil.rmtree(W,ignore_errors=True); os.makedirs(W,exist_ok=True)
    for f in FILES:
        s=os.path.join(ROOT,f)
        if os.path.isfile(s): shutil.copy2(s,W)
    os.makedirs(os.path.join(W,"ts"),exist_ok=True)
    open(os.path.join(W,"ts","a.sh"),"w").write('grep -q "对" x\ngrep -q "$want" 对\ngrep -q "内部对话" x\ngrep -q "假设否决" x\ngrep -q "真值=真" x\ngrep -q "abc" x\n')
def run(text,env_extra=None):
    e=dict(os.environ)
    if env_extra: e.update(env_extra)
    p=subprocess.run([os.path.join(ROOT,"build_aip"),"--model","model.bin"],input=("::notepad off\n::char off\n"+text.rstrip("\n")+"\n::quit\n").encode(),capture_output=True,cwd=W,timeout=300,env=e)
    return (p.stdout+p.stderr).decode("utf-8","replace")
def main():
    prep(); out=run("::assertaudit ts\n")
    checks=[("只计字面答案","shell=1 grep行=6 词面候选=1" in out),("变量不算","词面候选=1" in out)]
    checks.append(("缺失失败","目录打不开" in run("::assertaudit nope\n")))
    checks.append(("消融","断言] 关（AIP_NOASSERTAUDIT=1" in run("::assertaudit ts\n",env_extra={"AIP_NOASSERTAUDIT":"1"})))
    checks.append(("语义不变","对 ， 猫 -[属于]-> 动物" in run("猫 属于 动物 吗\n")))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> 词面断言分类器首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
