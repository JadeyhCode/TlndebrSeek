#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""formfold_blind.py — v0.09e §10.4 合并作用到字符 Form 折叠视图首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "formfold")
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
    base = run("::form 猫\n")
    checks.append(("未合并时无折叠单元", "折叠：" in base and "{合:" not in base))
    folded = run("::merge apply e7 8c 折叠测试\n::form 猫\n")
    checks.append(("合并后折叠为 {合:e78c}", "{合:e78c}" in folded))
    checks.append(("原字节/字符计数不变", "字节=3 字符=1" in folded))
    run("::merge apply e7 8c 折叠测试\n::save f.bin\n")
    after = run("::form 猫\n", model="f.bin")
    checks.append(("存读后折叠仍生效", "{合:e78c}" in after))
    off = run("::merge apply e7 8c 折叠测试\n::form 猫\n", env_extra={"AIP_NOMERGE": "1"})
    checks.append(("AIP_NOMERGE=1 退回原字节", "折叠：关（AIP_NOMERGE=1" in off and "{合:" not in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("折叠视图确定（两次一致）", run("::merge apply e7 8c 折叠测试\n::form 猫\n") == folded))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> Form 折叠视图首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
