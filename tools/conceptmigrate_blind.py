#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""conceptmigrate_blind.py — v0.09c §8.9 旧档词节点→concept/lexeme 迁移视图首跑。"""
import os, re, shutil, struct, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "conceptmigrate")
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


def cat_id(out):
    m = re.search(r"猫 ⇒ 概念 #(\d+)", out)
    return m.group(1) if m else ""


def main():
    prep()
    checks = []
    with open(os.path.join(W, "model.bin"), "rb") as f:
        hdr = f.read(8)
    checks.append(("出厂 model.bin 是旧档 v14", len(hdr) >= 8 and struct.unpack("<I", hdr[4:8])[0] == 14))
    first = run("::concept 猫\n")
    cid = cat_id(first)
    checks.append(("旧档装载即建立迁移视图（猫 id 非 1）", bool(cid) and cid != "1"))
    again = run("::concept 猫\n::concept stats\n")
    checks.append(("先查猫与全表扫描同 id", cat_id(again) == cid))
    loaded = run("::concept 猫\n::load model.bin\n::concept 猫\n")
    ids = re.findall(r"猫 ⇒ 概念 #(\d+)", loaded)
    checks.append(("::load 旧档后 id 稳定", len(ids) >= 2 and ids[0] == ids[1]))
    run("::concept 猫\n::save m2.bin\n")
    after = run("::concept 猫\n", model="m2.bin")
    checks.append(("存读后 id 仍稳定（迁移视图派生）", cat_id(after) == cid))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    off = run("猫 属于 动物 吗\n::concept 猫\n", env_extra={"AIP_NOCONCEPT": "1"})
    checks.append(("AIP_NOCONCEPT=1 消融（只关自省）",
                   "概念] 关（AIP_NOCONCEPT=1" in off and "对 ， 猫 -[属于]-> 动物" in off))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 旧档概念迁移首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
