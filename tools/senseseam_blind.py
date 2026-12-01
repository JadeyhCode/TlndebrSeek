#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""senseseam_blind.py — v0.09d §9.2 Sense 显式记录首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "senseseam")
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


def cat_sense(out):
    m = re.search(r"猫 ⇒ Sense #(\d+) · 概念 #(\d+) · 标签=(\S+)", out)
    return m


def main():
    prep()
    checks = []
    out = run("::sense stats\n::sense 猫\n::concept 猫\n")
    m = re.search(r"Sense (\d+)", out)
    sm = cat_sense(out)
    cm = re.search(r"猫 ⇒ 概念 #(\d+)", out)
    checks.append(("Sense 计数 >0", bool(m) and int(m.group(1)) > 0))
    checks.append(("猫的 Sense/概念对齐", bool(sm and cm and sm.group(2) == cm.group(1))))
    checks.append(("标签=概念名", bool(sm) and sm.group(3) == "猫"))
    merged = run("::concept merge 猫 狗\n::sense 猫\n::sense 狗\n")
    sids = re.findall(r"(?:猫|狗) ⇒ Sense #(\d+)", merged)
    checks.append(("合并后同 Sense", len(sids) >= 2 and sids[0] == sids[1]))
    un = run("::concept merge 猫 狗\n::concept unmerge 猫 狗\n::sense 猫\n::sense 狗\n")
    uids = re.findall(r"(?:猫|狗) ⇒ Sense #(\d+)", un)
    checks.append(("解合后不同 Sense", len(uids) >= 2 and uids[0] != uids[1]))
    run("::sense 猫\n::save s.bin\n")
    after = run("::sense 猫\n", model="s.bin")
    checks.append(("存读后 Sense 稳定", bool(sm) and ("Sense #%s" % sm.group(1)) in after))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    off = run("::sense stats\n猫 属于 动物 吗\n", env_extra={"AIP_NOSENSE": "1"})
    checks.append(("AIP_NOSENSE=1 消融", "义项] 关（AIP_NOSENSE=1" in off and "对 ， 猫" in off))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> Sense 显式记录首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
