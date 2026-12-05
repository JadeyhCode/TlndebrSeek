#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""iruiface_blind.py — v0.11d：适配器规范/跨模态接口（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "iruiface")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt", "relations.schema")


def prep():
    shutil.rmtree(W, ignore_errors=True); os.makedirs(W, exist_ok=True)
    for f in FILES:
        s = os.path.join(ROOT, f)
        if os.path.isfile(s): shutil.copy2(s, W)


def run(text, env=None):
    e = dict(os.environ)
    if env: e.update(env)
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=(text.rstrip("\n") + "\n::quit\n").encode(),
                       capture_output=True, cwd=W, timeout=120, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    chk = run("::gadapt check\n::gadapt encode text a b\n::gadapt encode chars ab\n::gadapt decode text a b\n")
    bad = run("::gadapt encode nope a\n")
    xm = run("::gxmodal add text cat cat\n::gxmodal add vision img1 cat\n::gxmodal verify cat\n"
             "::gxmodal del vision\n::gxmodal verify cat\n")
    off = run("::gadapt check\n", {"AIP_NOGADAPT": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("适配器检查", "check=1 adapters=2 core_modality_branches=0" in chk),
        ("text 往返", "adapter=text roundtrip=1" in chk),
        ("chars 往返", "adapter=chars roundtrip=1" in chk),
        ("双适配器", "adapters=2" in chk),
        ("解码", "decode=2 out=a b" in chk),
        ("跨模态验证", "verify=1 modalities=2" in xm),
        ("删后单模态", "reason=one_modality" in xm),
        ("消融/语义", "关（AIP_NOGADAPT=1" in off and "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> iruiface 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
