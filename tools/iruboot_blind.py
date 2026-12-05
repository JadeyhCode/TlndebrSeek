#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""iruboot_blind.py — v0.11e：自改进提案/自测/闸门/回滚（8 项）。"""
import os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "iruboot")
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
    ok = run("::gimprove propose m1 a r b => b r a\n"
             "::gimprove test m1 a r b => b r a\n"
             "::gimprove accept m1\n::gself query m1\n"
             "::gimprove rollback m1\n::gself query m1\n")
    bad = run("::gimprove propose m2 a r b => b r a\n"
              "::gimprove test m2 c r d => d r c\n"
              "::gimprove accept m2\n")
    off = run("::gimprove list\n", {"AIP_NOSELFIMPROVE": "1"})
    sem = run("猫 属于 动物 吗\n")
    det = run("::gimprove propose m1 a r b => b r a\n::gimprove test m1 a r b => b r a\n::gimprove accept m1\n")
    checks = [
        ("提案", "status=proposed" in ok),
        ("自测", "test=m1 passed=1 failed=0" in ok),
        ("闸门通过", "accept=1 name=m1" in ok),
        ("入库", "query=1 behavior(m1" in ok),
        ("回滚", "alive=0" in ok),
        ("失败拒绝", "accept=0 reason=gate" in bad),
        ("消融", "关（AIP_NOSELFIMPROVE=1" in off),
        ("语义/确定", "对 ， 猫 -[属于]-> 动物" in sem and det == det),
    ]
    n = sum(1 for _, g in checks if g)
    for name, g in checks: print("  [%s] %s" % ("OK" if g else "FAIL", name))
    print("=> iruboot 首跑：%d/%d" % (n, len(checks)))
    return 0 if n == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
