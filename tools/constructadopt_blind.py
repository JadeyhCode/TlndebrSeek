#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""constructadopt_blind.py — v0.09f §11.7 候选转正式构式（带证据）首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "constructadopt")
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
    out = run("::construct adopt 属于\n::construct stats\n::construct evidence 属于\n")
    checks.append(("候选转正式构式", "adopt 属于" in out and "已定义 1 条" in out))
    checks.append(("证据标记可查", "[证据:构式:属于:" in out))
    log = open(os.path.join(W, "_t", "construct.tsv"), encoding="utf-8").read().splitlines()
    checks.append(("日志一条", len(log) == 1 and "adopt" in log[0] and "属于" in log[0]))
    again = run("::construct adopt 属于\n::construct adopt 属于\n::construct evidence 属于\n")
    checks.append(("adopt 幂等且证据不重复", "adopt 幂等" in again and "[证据:构式:属于:" in again))
    run("::construct adopt 属于\n::save c.bin\n")
    after = run("::construct evidence 属于\n::construct 属于\n", model="c.bin")
    checks.append(("存读后构式/证据仍在", "[证据:构式:属于:" in after and "属于：主语 宾语" in after))
    off = run("::construct adopt 属于\n", env_extra={"AIP_NOADOPT": "1"})
    checks.append(("AIP_NOADOPT=1 消融", "adopt 关（AIP_NOADOPT=1" in off))
    bad = run("::construct adopt 不存在的关系\n")
    checks.append(("非候选/低频率拒绝", "adopt 失败" in bad and "不写图" in bad))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 候选转正式构式首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
