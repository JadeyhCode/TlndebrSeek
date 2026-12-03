#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""blindcalib_blind.py — v0.09i §14.6 盲测校准入口首跑。"""
import os,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","blindcalib")
FILES=("model.bin","patterns.txt","frames.txt","relations.txt","relations_beh.txt","dims.txt","relprops.txt","policy.txt")
def prep():
    shutil.rmtree(W,ignore_errors=True); os.makedirs(W,exist_ok=True)
    for f in FILES:
        s=os.path.join(ROOT,f)
        if os.path.isfile(s): shutil.copy2(s,W)
    os.makedirs(os.path.join(W,"bs"),exist_ok=True)
    for n in ("a_blind.py","b_blind.py","c_blind.py"): open(os.path.join(W,"bs",n),"w").close()
    open(os.path.join(W,"bs","notblind.py"),"w").close()
def run(text,env_extra=None):
    e=dict(os.environ)
    if env_extra: e.update(env_extra)
    p=subprocess.run([os.path.join(ROOT,"build_aip"),"--model","model.bin"],input=("::notepad off\n::char off\n"+text.rstrip("\n")+"\n::quit\n").encode(),capture_output=True,cwd=W,timeout=300,env=e)
    return (p.stdout+p.stderr).decode("utf-8","replace")
def main():
    prep(); out=run("::blindcalib bs\n")
    checks=[("计数三个","a_blind.py" in out and "c_blind.py" in out and "共 3 个盲测脚本" in out),("排除非盲测","notblind.py" not in out),("只读标注","只读清单，不执行" in out)]
    checks.append(("缺失失败","目录打不开" in run("::blindcalib nope\n")))
    checks.append(("确定",out.splitlines()[-2:]==run("::blindcalib bs\n").splitlines()[-2:]))
    checks.append(("消融","盲测] 关（AIP_NOBLINDCALIB=1" in run("::blindcalib bs\n",env_extra={"AIP_NOBLINDCALIB":"1"})))
    checks.append(("语义不变","对 ， 猫 -[属于]-> 动物" in run("猫 属于 动物 吗\n")))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> 盲测校准首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
