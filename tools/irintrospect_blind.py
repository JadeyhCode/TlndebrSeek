#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irintrospect_blind.py — v0.11pre：自省轨迹首跑（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irintrospect")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt", "relations.schema")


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
    empty = run("::mind\n")
    full = run("猫 属于 动物 吗\n::mind\n::did\n::trace\n")
    reset = run("猫 属于 动物 吗\n::introspect reset\n::mind\n")
    off = run("::mind\n", {"AIP_NOINTRO": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("猫 属于 动物 吗\n::mind\n")
    checks = [
        ("空轨迹", "unknown(未记录)" in empty),
        ("目标", "goal=猫 属于 动物 吗" in full),
        ("答复", "last_say=对 ， 猫 -[属于]-> 动物 source=ir" in full),
        ("did", "said=对 ， 猫 -[属于]-> 动物 source=ir" in full),
        ("trace", "n=2" in full and "thought" in full and "say" in full),
        ("reset", "unknown(未记录)" in reset),
        ("消融", "关（AIP_NOINTRO=1" in off),
        ("语义/确定", "对 ， 猫 -[属于]-> 动物" in sem and "goal=猫 属于 动物 吗" in det),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irintrospect 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
