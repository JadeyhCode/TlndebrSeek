#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quantseam_blind.py — v0.09g §12.1 量词辖域只读表示首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "quantseam")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
         "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, exist_ok=True)
    for f in FILES:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy2(src, W)


def run(text, model="model.bin", env_extra=None):
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    inp = ("::notepad off\n::char off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", model],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    checks = []
    out = run("::quant set 每 猫\n::quant stats\n::quant 每\n::quant set 每 猫\n::quant stats\n")
    checks.append(("登记量词/辖域", "量词标记=1 辖域边=1" in out))
    checks.append(("辖域可查", "每 的辖域：猫" in out))
    checks.append(("重复登记幂等", out.count("量词标记=1 辖域边=1") == 2))
    checks.append(("非法量词拒绝", "用法：" in run("::quant set 一些 猫\n")))
    run("::quant set 每 猫\n::save q.bin\n")
    after = run("::quant stats\n::quant 每\n", model="q.bin")
    checks.append(("存读后辖域仍在", "量词标记=1 辖域边=1" in after and "每 的辖域：猫" in after))
    off = run("::quant set 每 猫\n::quant stats\n", env_extra={"AIP_NOQUANT": "1"})
    checks.append(("AIP_NOQUANT=1 消融", "量词] 关（AIP_NOQUANT=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("不参与推理（无 -[量]-> 形式）", "-[量:->" not in out))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 量词辖域首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
