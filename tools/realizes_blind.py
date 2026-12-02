#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""realizes_blind.py — v0.09d §9.4 话语 realizes 词形普通边首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "realizes")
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
    out = run("猫 属于 动物 吗\n::utter 1\n::utter 2\n")
    checks.append(("用户话语 realizes 词形", "realizes：猫 属于 动物 吗" in out))
    checks.append(("AI 话语 realizes 词形", "realizes：对 ， 猫 [属于] 动物" in out))
    run("猫 属于 动物 吗\n::save r.bin\n")
    after = run("::utter 1\n::utter 2\n", model="r.bin")
    checks.append(("存读后 realizes 边仍在",
                   "realizes：猫 属于 动物 吗" in after and "realizes：对 ， 猫 [属于] 动物" in after))
    lex = run("猫 属于 动物 吗\n::lexeme 猫\n::utter 1\n")
    checks.append(("realizes 与词形表对齐", "realizes：猫" in lex and "词形 #" in lex))
    off = run("猫 属于 动物 吗\n::utter 1\n", env_extra={"AIP_NOREALIZES": "1"})
    checks.append(("AIP_NOREALIZES=1 消融（无 realizes 边）",
                   "realizes：猫" not in off and "#1 用户" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("普通边不参与关系语义（无 -[realizes]-> 形式）",
                   " -[realizes]-> " not in out and " -[realizes]-> " not in after))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 话语 realizes 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
