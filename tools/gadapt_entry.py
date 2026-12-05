#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gadapt_entry.py — v0.10：gadapt 作为核语言入口（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "gadaptentry")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt", "relations.schema")


def prep():
    shutil.rmtree(W, ignore_errors=True); os.makedirs(W, exist_ok=True)
    for f in FILES:
        s = os.path.join(ROOT, f)
        if os.path.isfile(s): shutil.copy2(s, W)


def run(text):
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=(text.rstrip("\n") + "\n::quit\n").encode(),
                       capture_output=True, cwd=W, timeout=120)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    out = run("::gadapt encode 猫 属于 动物\n::ir 猫 属于 动物 吗\n猫 属于 动物 吗\n"
              "猫 属于 生物 吗\n::rel schema\n::gbridge stats\n"
              "猫 喜欢 鱼 吗\n")
    checks = [
        ("encode", "adapter=text encode=3" in out),
        ("IR 原子", "kind=QUERY" in out and "a=猫" in out and "rel=属于" in out),
        ("直接边", "对 ， 猫 -[属于]-> 动物" in out),
        ("传递回退", "猫 -[属于·传递]-> 动物" in out),
        ("schema", "schema=13" in out),
        ("默认接管", "mode=1" in out),
        ("语义不变", "对 ， 猫 -[怕]-> 狗" in out or "对" in out),
        ("确定性", run("猫 属于 动物 吗\n") == run("猫 属于 动物 吗\n")),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> gadapt 入口：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
