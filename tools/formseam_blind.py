#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""formseam_blind.py — v0.09e §10.1 字符 Form 只读地基首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "formseam")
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
    out = run("::form stats\n::form 猫\n::lexeme 猫\n")
    m = re.search(r"Form (\d+) / 字节 (\d+) / 字符 (\d+)", out)
    checks.append(("Form 计数/字节/字符 >0", bool(m) and int(m.group(1)) > 0 and int(m.group(2)) > 0))
    checks.append(("猫是 3 字节 1 字符 U+732B", "字节=3 字符=1：U+732B" in out))
    checks.append(("与词形表对齐", "词形 #" in out))
    run("::form 猫\n::save f.bin\n")
    after = run("::form 猫\n", model="f.bin")
    checks.append(("存读后字符序列稳定", "字节=3 字符=1：U+732B" in after))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    off = run("::form 猫\n猫 属于 动物 吗\n", env_extra={"AIP_NOFORM": "1"})
    checks.append(("AIP_NOFORM=1 消融", "字符] 关（AIP_NOFORM=1" in off and "对 ， 猫" in off))
    checks.append(("字符序列可数（无隐藏字节）", bool(re.search(r"字符=\d+：", out))))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 字符 Form 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
