#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""negseam_blind.py — v0.09g §12.2 分层否定只读表示首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "negseam")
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
    out = run("::neg set 不 猫会飞\n::neg set 没 猫会飞\n::neg stats\n::neg 不\n::neg 没\n"
              "::neg set 不 猫会飞\n::neg stats\n")
    checks.append(("两层否定分开登记", "否定标记=2 辖域边=2" in out))
    checks.append(("辖域按否定词可查", "不 的辖域：猫会飞" in out and "没 的辖域：猫会飞" in out))
    checks.append(("重复登记幂等", out.count("否定标记=2 辖域边=2") == 2))
    checks.append(("非法否定词拒绝", "用法：" in run("::neg set 别 猫会飞\n")))
    run("::neg set 不 猫会飞\n::save n.bin\n")
    after = run("::neg stats\n::neg 不\n", model="n.bin")
    checks.append(("存读后否定仍在", "否定标记=1 辖域边=1" in after and "不 的辖域：猫会飞" in after))
    off = run("::neg set 不 猫会飞\n::neg stats\n", env_extra={"AIP_NONEG": "1"})
    checks.append(("AIP_NONEG=1 消融", "否定] 关（AIP_NONEG=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("不参与推理（无 -[否]-> 形式）", "-[否:->" not in out))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 分层否定首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
