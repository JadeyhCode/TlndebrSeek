#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""oldmodelscan_blind.py — v0.09i §14.3 旧模型目录扫描首跑。"""
import os,struct,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=os.path.join(ROOT,"_t","oldmodelscan")
FILES=("model.bin","patterns.txt","frames.txt","relations.txt","relations_beh.txt","dims.txt","relprops.txt","policy.txt")
def prep():
    shutil.rmtree(W,ignore_errors=True); os.makedirs(W,exist_ok=True)
    for f in FILES:
        s=os.path.join(ROOT,f)
        if os.path.isfile(s): shutil.copy2(s,W)
    os.makedirs(os.path.join(W,"models"),exist_ok=True)
    open(os.path.join(W,"models","a14.bin"),"wb").write(struct.pack("<II",0x444D4941,14)+b"\0"*16)
    open(os.path.join(W,"models","b17.bin"),"wb").write(struct.pack("<II",0x444D4941,17)+b"\0"*16)
    open(os.path.join(W,"models","c19.bin"),"wb").write(struct.pack("<II",0x444D4941,19)+b"\0"*16)
    open(os.path.join(W,"models","d.bin"),"wb").write(b"XXXX"+b"\0"*8)
def run(text,env_extra=None):
    e=dict(os.environ)
    if env_extra: e.update(env_extra)
    p=subprocess.run([os.path.join(ROOT,"build_aip"),"--model","model.bin"],input=("::notepad off\n::char off\n"+text.rstrip("\n")+"\n::quit\n").encode(),capture_output=True,cwd=W,timeout=300,env=e)
    return (p.stdout+p.stderr).decode("utf-8","replace")
def main():
    prep(); out=run("::oldmodel scan models\n")
    checks=[("列出四个", "扫描 models：4 个 .bin" in out),("v14/v17 OK","a14.bin" in out and "v14 OK" in out and "v17 OK" in out),("v19 超范围","v19 超范围" in out),("坏 magic","d.bin" in out and "bad magic" in out),("排序确定",out.find("a14.bin")<out.find("b17.bin")<out.find("c19.bin"))]
    checks.append(("消融","旧档] 关（AIP_NOOLDMODEL=1" in run("::oldmodel scan models\n",env_extra={"AIP_NOOLDMODEL":"1"})))
    checks.append(("语义不变","对 ， 猫 -[属于]-> 动物" in run("猫 属于 动物 吗\n")))
    ok=sum(1 for _,g in checks if g)
    for n,g in checks: print("  [%s] %s"%("OK" if g else "FAIL",n))
    print("=> 旧模型扫描首跑：%d/%d"%(ok,len(checks))); return 0 if ok==len(checks) else 1
if __name__=="__main__": sys.exit(main())
