#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""conceptaudit_blind.py — v0.09c §8.17 概念层不变量审计首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "conceptaudit")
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


def bad0(out):
    m = re.search(r"\*\*违规=(\d+)\*\*", out)
    return bool(m) and m.group(1) == "0"


def main():
    prep()
    checks = []
    base = run("::concept audit\n")
    checks.append(("出厂模型 0 违规", bad0(base)))
    merged = run("::concept merge 猫 狗\n::concept audit\n")
    checks.append(("合并后 0 违规", bad0(merged)))
    unmerged = run("::concept merge 猫 狗\n::concept unmerge 猫 狗\n::concept audit\n")
    checks.append(("解合后 0 违规", bad0(unmerged)))
    run("::concept merge 猫 狗\n::save a.bin\n")
    reload = run("::concept audit\n::concept 猫\n::concept 狗\n", model="a.bin")
    checks.append(("存读合并后 0 违规且同概念",
                   bad0(reload) and len(re.findall(r"概念 #(\d+)", reload)) >= 2))
    sem = run("::concept merge 猫 狗\n猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    off = run("::concept audit\n", env_extra={"AIP_NOCONCEPT": "1"})
    checks.append(("AIP_NOCONCEPT=1 关闭审计", "概念] 关（AIP_NOCONCEPT=1" in off))
    checks.append(("审计只读：再审计读数一致", run("::concept audit\n") == base))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 概念层审计首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
