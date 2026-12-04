#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""proof_blind.py — v0.10a 第四刀：证明对象首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "proof")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt")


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
    good = run("::gproof make 猫 属于 动物 = 猫 -[属于]-> 动物 ; 传递\n")
    good2 = run("::gproof make 猫 属于 动物 = 猫 -[属于]-> 动物 ; 传递\n")
    ref = run("::gproof refute 猫 属于 鱼 = 反例 猫 吃 鱼\n")
    unk = run("::gproof unknown 没有证据\n")
    empty = run("::gproof make 猫 属于 动物 =\n")
    off = run("::gproof make 猫 属于 动物 = 一步\n", {"AIP_NOPROOF": "1"})
    sem = run("猫 属于 动物 吗\n")
    checks = [
        ("证明状态", "status=proved" in good),
        ("步数", "steps=2" in good and "step 2: 传递" in good),
        ("确定性哈希", good.splitlines()[-3:] == good2.splitlines()[-3:]),
        ("反驳理由", "status=refuted" in ref and "反例" in ref),
        ("unknown 理由", "status=unknown" in unk and "没有证据" in unk),
        ("空步 unknown", "status=unknown" in empty and "没有证明步" in empty),
        ("消融", "关（AIP_NOPROOF=1" in off),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> gproof 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
