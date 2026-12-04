#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irmodal_blind.py — v0.10a 玩具领域：两适配器同一证明 + 预算 unknown（8 项）。"""
import os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irmodal")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt")
HEADERS = ("gcore.h", "pat.h", "rw.h", "proof.h", "search.h", "gadapt.h")


def prep():
    shutil.rmtree(W, ignore_errors=True); os.makedirs(W, exist_ok=True)
    for f in FILES:
        s = os.path.join(ROOT, f)
        if os.path.isfile(s): shutil.copy2(s, W)


def run(text, env=None):
    e = dict(os.environ)
    if env: e.update(env)
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=(text.rstrip("\n") + "\n::quit\n").encode(),
                       capture_output=True, cwd=W, timeout=120, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    text_dec = run("::gadapt decode 甲 到 乙\n")
    chars_dec = run("::gadapt decode chars 甲,到,乙\n")
    search = run("::gsearch run 甲 => 丁 | 甲 => 乙 ; 乙 => 丙 ; 丙 => 丁 depth=4\n")
    t = re.search(r"out=(.*)", text_dec)
    c = re.search(r"out=(.*)", chars_dec)
    ts = t.group(1).strip() if t else "?"
    cs = c.group(1).strip() if c else "?"
    proof_t = run("::gproof make %s = 甲 到 乙 ; 乙 到 丙 ; 丙 到 丁\n" % ts)
    proof_c = run("::gproof make %s = 甲 到 乙 ; 乙 到 丙 ; 丙 到 丁\n" % cs)
    unk = run("::gsearch run 甲 => 戊 | 甲 => 乙 depth=1\n")
    off = run("::gsearch run 甲 => 乙 | 甲 => 乙\n", {"AIP_NOSEARCH": "1"})
    sem = run("猫 属于 动物 吗\n")
    leak = []
    for h in HEADERS:
        s = open(os.path.join(ROOT, h), encoding="utf-8", errors="replace").read()
        if re.search(r"(猫|狗|鱼|鸟|动物|属于|喜欢)", s): leak.append(h)
    checks = [
        ("text surface", "out=甲 到 乙" in text_dec),
        ("chars surface", "out=甲 到 乙" in chars_dec),
        ("toy 搜索", "found=1" in search and "depth=3" in search),
        ("两适配器同哈希", "status=proved" in proof_t and proof_t == proof_c),
        ("预算 unknown", "found=0" in unk and "reason=depth" in unk),
        ("消融", "关（AIP_NOSEARCH=1" in off),
        ("核内无领域词", not leak),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irmodal 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
