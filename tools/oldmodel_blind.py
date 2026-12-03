#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""oldmodel_blind.py — v0.09i §14.2 旧模型探针首跑。"""
import os,struct,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","oldmodel")
FILES=("model.bin","patterns.txt","frames.txt","relations.txt","relations_beh.txt","dims.txt","relprops.txt","policy.txt")
def prep():
    shutil.rmtree(W,ignore_errors=True); os.makedirs(W,exist_ok=True)
    for f in FILES:
        s=os.path.join(ROOT,f)
        if os.path.isfile(s): shutil.copy2(s,W)
    open(os.path.join(W,"v17.bin"),"wb").write(struct.pack("<II",0x444D4941,17)+b"\0"*8)
    open(os.path.join(W,"bad.bin"),"wb").write(b"XXXX"+b"\0"*8)
def run(text,env_extra=None):
    e=dict(os.environ)
    if env_extra: e.update(env_extra)
    p=subprocess.run([os.path.join(ROOT,"build_aip"),"--model","model.bin"],input=("::notepad off\n::char off\n"+text.rstrip("\n")+"\n::quit\n").encode(),capture_output=True,cwd=W,timeout=300,env=e)
    return (p.stdout+p.stderr).decode("utf-8","replace")
def main():
    prep(); out=run("::oldmodel model.bin\n::oldmodel v17.bin\n::oldmodel bad.bin\n::oldmodel none.bin\n")
    checks=[("v14 可读","version=v14" in out),("v17 可读","version=v17" in out),("坏 magic 拒绝","magic 不识别" in out),("缺失拒绝","读不开" in out)]
    checks.append(("消融","旧档] 关（AIP_NOOLDMODEL=1" in run("::oldmodel model.bin\n",env_extra={"AIP_NOOLDMODEL":"1"})))
    checks.append(("语义不变","对 ， 猫 -[属于]-> 动物" in run("猫 属于 动物 吗\n")))
    checks.append(("只读确定",out.splitlines()[-3:]==run("::oldmodel model.bin\n::oldmodel v17.bin\n::oldmodel bad.bin\n").splitlines()[-3:]))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> 旧模型探针首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
