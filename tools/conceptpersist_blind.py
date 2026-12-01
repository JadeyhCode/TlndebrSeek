#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""conceptpersist_blind.py — v0.09c §8.15 概念合并随图持久化首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "conceptpersist")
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


def ids(out):
    return re.findall(r"(?:猫|狗) ⇒ 概念 #(\d+)", out)


def main():
    prep()
    src = open(os.path.join(ROOT, "concept.h"), encoding="utf-8").read()
    checks = [
        ("合并写成普通标记节点", "[概念:" in src and "concept_restore_merges" in src),
        ("有 AIP_NOCONCEPTPERSIST 消融", "AIP_NOCONCEPTPERSIST" in src),
    ]
    run("::concept merge 猫 狗\n::save p.bin\n")
    after = run("::concept 猫\n::concept 狗\n::concept stats\n", model="p.bin")
    a = ids(after)
    checks.append(("存读后猫/狗仍同概念", len(a) >= 2 and a[0] == a[1]))
    m = re.search(r"概念 (\d+) / 词形 (\d+)", after)
    checks.append(("标记计入词形（概念<词形）", bool(m) and int(m.group(1)) < int(m.group(2))))
    run("::concept merge 猫 狗\n::save p2.bin\n", env_extra={"AIP_NOCONCEPTPERSIST": "1"})
    off = run("::concept 猫\n::concept 狗\n::concept stats\n", model="p2.bin",
              env_extra={"AIP_NOCONCEPTPERSIST": "1"})
    b = ids(off)
    checks.append(("AIP_NOCONCEPTPERSIST=1：合并不落盘", len(b) >= 2 and b[0] != b[1]))
    sem = run("::concept merge 猫 狗\n猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    marker = run("::rel [概念:猫=狗]\n", model="p.bin")
    checks.append(("标记节点在图里", "[概念:猫=狗]" in marker))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 概念合并持久化首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
