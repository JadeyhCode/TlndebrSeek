#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""suiteaudit_blind.py — v0.09i §14.5 套件清单审计首跑。"""
import os,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","suiteaudit")
FILES=("model.bin","patterns.txt","frames.txt","relations.txt","relations_beh.txt","dims.txt","relprops.txt","policy.txt")
def prep():
    shutil.rmtree(W,ignore_errors=True); os.makedirs(W,exist_ok=True)
    for f in FILES:
        s=os.path.join(ROOT,f)
        if os.path.isfile(s): shutil.copy2(s,W)
    open(os.path.join(W,"list.txt"),"w",encoding="utf-8").write("# c\n\na|python3 tools/a.py\nb|sh tests/b.sh\nc|python3 tools/c.py\nd|sh tests/d.sh\n")
def run(text,env_extra=None):
    e=dict(os.environ)
    if env_extra: e.update(env_extra)
    p=subprocess.run([os.path.join(ROOT,"build_aip"),"--model","model.bin"],input=("::notepad off\n::char off\n"+text.rstrip("\n")+"\n::quit\n").encode(),capture_output=True,cwd=W,timeout=300,env=e)
    return (p.stdout+p.stderr).decode("utf-8","replace")
def main():
    prep(); out=run("::suiteaudit list.txt\n")
    checks=[("总数/分布","套件=4 Python=2 Shell=2" in out),("注释空行","注释=1 空行=1" in out),("只读标注","只读清单，不执行" in out)]
    checks.append(("缺失失败","读不开" in run("::suiteaudit nope.txt\n")))
    checks.append(("确定",out.splitlines()[-2:]==run("::suiteaudit list.txt\n").splitlines()[-2:]))
    checks.append(("消融","套件] 关（AIP_NOSUITEAUDIT=1" in run("::suiteaudit list.txt\n",env_extra={"AIP_NOSUITEAUDIT":"1"})))
    checks.append(("语义不变","对 ， 猫 -[属于]-> 动物" in run("猫 属于 动物 吗\n")))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> 套件清单审计首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
