#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""iremerge_accept.py — v0.10b 验收：真实宏块化 + 搜索深度下降（8 项）。"""
import os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "iremerge2")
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
    base = run("::gsearch run a => e | a => b ; b => c ; c => d ; d => e depth=6\n")
    blocked = run("::gsearch run a => e | a => b ; b => c ; c => d ; d => e depth=6 macro=m1\n"
                  "::gcompose score m1\n")
    macro = run("::gsearch run a => e | a => e depth=2\n")
    rollback = run("::gcompose learn m1 a => e gain=4\n::gcompose counter m1\n::gcompose use m1\n")
    sem = run("猫 属于 动物 吗\n")
    bd = re.search(r"depth=(\d+)", base)
    md = re.search(r"depth=(\d+)", macro)
    drop = (int(bd.group(1)) - int(md.group(1))) / int(bd.group(1)) if bd and md else 0
    checks = [
        ("基线深度", "found=1 depth=4" in base),
        ("自动块化", "blocked=m1 rule=a => e depth=4" in blocked),
        ("宏规则", "rule=a => e" in blocked),
        ("复用深度", "found=1 depth=1" in macro),
        ("下降≥30%", drop >= 0.30),
        ("宏分", "score=4 gain=4" in blocked),
        ("反例回滚", "alive=0" in rollback and "没有可用宏" in rollback),
        ("语义不变", "对 ， 猫 -[属于]-> 动物" in sem),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> iremerge 验收：%d/%d；深度 %s -> %s（下降 %.0f%%）" %
          (ok, len(checks), bd.group(1) if bd else "?",
           md.group(1) if md else "?", drop * 100))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
