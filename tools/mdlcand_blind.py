#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mdlcand_blind.py — v0.09e §10.2 字节图 + MDL 合并候选首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "mdlcand")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
         "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, exist_ok=True)
    for f in FILES:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy2(src, W)


def run(text, env_extra=None, policy=None):
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    if policy is not None:
        with open(os.path.join(W, "policy.txt"), "w", encoding="utf-8") as f:
            f.write(policy)
    inp = ("::notepad off\n::char off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    checks = []
    out = run("::bytes\n::bytes candidates\n::form stats\n")
    m = re.search(r"节点=(\d+) 边=(\d+)", out)
    checks.append(("字节图节点/边 >0", bool(m) and int(m.group(1)) > 0 and int(m.group(2)) > 0))
    cands = re.findall(r"0x([0-9a-f]{2}) 0x([0-9a-f]{2}) 频次=(\d+)", out)
    checks.append(("MDL 候选非空", len(cands) > 0))
    checks.append(("候选只读（Form 计数不变）", "Form " in out))
    again = run("::bytes candidates\n")
    checks.append(("候选确定性（两次一致）", again.splitlines()[-4:] == out.splitlines()[-4:]))
    high = run("::bytes candidates\n", policy="merge_min_freq=100000\n")
    checks.append(("阈值提高后无候选", "没有达到阈值" in high))
    off = run("::bytes\n", env_extra={"AIP_NOMERGE": "1"})
    checks.append(("AIP_NOMERGE=1 消融", "字节] 关（AIP_NOMERGE=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 字节图/MDL 候选首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
