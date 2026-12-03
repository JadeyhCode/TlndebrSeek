#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""assertaudit_blind.py — v0.09i §14.9 断言盘点首跑。"""
import os,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","assertaudit")
FILES=("model.bin","patterns.txt","frames.txt","relations.txt","relations_beh.txt","dims.txt","relprops.txt","policy.txt")
def prep():
    shutil.rmtree(W,ignore_errors=True); os.makedirs(W,exist_ok=True)
    for f in FILES:
        s=os.path.join(ROOT,f)
        if os.path.isfile(s): shutil.copy2(s,W)
    os.makedirs(os.path.join(W,"ts"),exist_ok=True)
    open(os.path.join(W,"ts","a.sh"),"w").write('if grep -q "对 ，" x; then :; fi\ngrep -q "不 对" x\n')
    open(os.path.join(W,"ts","b.sh"),"w").write('grep -q "abc" y\n')
    open(os.path.join(W,"ts","c_blind.py"),"w").close()
def run(text,env_extra=None):
    e=dict(os.environ)
    if env_extra: e.update(env_extra)
    p=subprocess.run([os.path.join(ROOT,"build_aip"),"--model","model.bin"],input=("::notepad off\n::char off\n"+text.rstrip("\n")+"\n::quit\n").encode(),capture_output=True,cwd=W,timeout=300,env=e)
    return (p.stdout+p.stderr).decode("utf-8","replace")
def main():
    prep(); out=run("::assertaudit ts\n")
    checks=[("计数正确","shell=2 grep行=3 词面候选=2 盲测脚本=1" in out),("只读标注","只读清单，不执行" in out)]
    checks.append(("缺失失败","目录打不开" in run("::assertaudit nope\n")))
    checks.append(("确定",out.splitlines()[-2:]==run("::assertaudit ts\n").splitlines()[-2:]))
    checks.append(("消融","断言] 关（AIP_NOASSERTAUDIT=1" in run("::assertaudit ts\n",env_extra={"AIP_NOASSERTAUDIT":"1"})))
    checks.append(("语义不变","对 ， 猫 -[属于]-> 动物" in run("猫 属于 动物 吗\n")))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> 断言盘点首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
