#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lexemeseam_blind.py — v0.09d §9.1 Lexeme/Form 显式记录首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "lexemeseam")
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
    out = run("::lexeme stats\n::lexeme 猫\n::concept 猫\n")
    m = re.search(r"Lexeme (\d+) / Form (\d+) / 概念 (\d+)", out)
    checks.append(("Lexeme/Form 计数一致", bool(m) and m.group(1) == m.group(2) and int(m.group(1)) > 0))
    lm = re.search(r"猫 ⇒ 词形 #(\d+) · 形式=猫 · 概念 #(\d+)", out)
    cm = re.search(r"猫 ⇒ 概念 #(\d+) · 词形 #(\d+)", out)
    checks.append(("猫的词形/概念与 ::concept 对齐",
                   bool(lm and cm and lm.group(1) == cm.group(2) and lm.group(2) == cm.group(1))))
    checks.append(("形式就是 surface", bool(lm) and "形式=猫" in out))
    merge = run("::concept merge 猫 狗\n::lexeme 猫\n::lexeme 狗\n")
    ids = re.findall(r"(?:猫|狗) ⇒ 词形 #(\d+) · 形式=(?:猫|狗) · 概念 #(\d+)", merge)
    checks.append(("同概念可有多词形（合并后词形 id 不同、概念 id 同）",
                   len(ids) >= 2 and ids[0][0] != ids[1][0] and ids[0][1] == ids[1][1]))
    un = run("::concept merge 猫 狗\n::concept unmerge 猫 狗\n::lexeme 猫\n::lexeme 狗\n")
    uid = re.findall(r"(?:猫|狗) ⇒ 词形 #\d+ · 形式=(?:猫|狗) · 概念 #(\d+)", un)
    checks.append(("解合后两词形回到不同概念", len(uid) >= 2 and uid[0] != uid[1]))
    run("::lexeme 猫\n::save l.bin\n")
    after = run("::lexeme 猫\n", model="l.bin")
    checks.append(("存读后词形 id 稳定", lm and ("词形 #%s" % lm.group(1)) in after))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    off = run("::lexeme stats\n猫 属于 动物 吗\n", env_extra={"AIP_NOLEXEME": "1"})
    checks.append(("AIP_NOLEXEME=1 消融", "词形] 关（AIP_NOLEXEME=1" in off and "对 ， 猫" in off))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 词形/形式显式记录首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
