#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irscale2_accept.py — v0.10f 验收：桶隔离/热项/剪枝（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irscale3")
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
    cmds = []
    for i in range(20):
        cmds.append("::gscale add b%d item%d%s" % (i % 4, i, " hot" if i % 5 == 0 else ""))
    cmds += ["::gscale lookup b0", "::gscale lookup b1", "::gscale lookup zzz", "::gscale stats"]
    out = run("\n".join(cmds) + "\n")
    off = run("::gscale lookup b0\n", {"AIP_NOSCALE": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("\n".join(cmds) + "\n")
    checks = [
        ("20 项", out.count("added") == 20),
        ("桶 0 隔离", "bucket=b0 hits=5" in out),
        ("桶 1 隔离", "bucket=b1 hits=5" in out),
        ("空桶", "bucket=zzz hits=0" in out),
        ("热项 4", "hot=4" in out),
        ("总项 20", "entries=20 buckets=4" in out),
        ("消融", "关（AIP_NOSCALE=1" in off),
        ("语义/确定", "对 ， 猫 -[属于]-> 动物" in sem and det == out),
    ]
    ok = sum(1 for _, g in checks if g)
    for n, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> irscale2 验收：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
