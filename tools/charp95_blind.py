#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""charp95_blind.py — v0.09i §14.4 字符级 p95 探针首跑。"""
import os,re,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","charp95")
FILES=("model.bin","patterns.txt","frames.txt","relations.txt","relations_beh.txt","dims.txt","relprops.txt","policy.txt")
def prep():
    shutil.rmtree(W,ignore_errors=True); os.makedirs(W,exist_ok=True)
    for f in FILES:
        s=os.path.join(ROOT,f)
        if os.path.isfile(s): shutil.copy2(s,W)
def run(text,env_extra=None):
    e=dict(os.environ)
    if env_extra: e.update(env_extra)
    p=subprocess.run([os.path.join(ROOT,"build_aip"),"--model","model.bin"],input=("::notepad off\n::char off\n"+text.rstrip("\n")+"\n::quit\n").encode(),capture_output=True,cwd=W,timeout=300,env=e)
    return (p.stdout+p.stderr).decode("utf-8","replace")
def main():
    prep(); out=run("::charp95\n")
    m=re.search(r"sample=100 p50=(\d+)us p95=(\d+)us",out)
    checks=[("样本/读数存在",bool(m)),("p95>=p50",bool(m) and int(m.group(2))>=int(m.group(1))),("只读标注","只读探针" in out)]
    checks.append(("再次运行读数有效",bool(re.search(r"sample=100 p50=\d+us p95=\d+us",run("::charp95\n")))))
    checks.append(("消融","字符基准] 关（AIP_NOCHARP95=1" in run("::charp95\n",env_extra={"AIP_NOCHARP95":"1"})))
    checks.append(("语义不变","对 ， 猫 -[属于]-> 动物" in run("猫 属于 动物 吗\n")))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> 字符 p95 探针首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
