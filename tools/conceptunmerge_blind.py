#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""conceptunmerge_blind.py — v0.09c §8.16 概念解合（撤销标记）首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "conceptunmerge")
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


def catdog(out):
    return re.findall(r"(?:猫|狗) ⇒ 概念 #(\d+)", out)


def main():
    prep()
    src = open(os.path.join(ROOT, "concept.h"), encoding="utf-8").read()
    checks = [
        ("有 unmerge 撤销标记", "unmerge" in src and "[概念:!" in src),
        ("有原始行 id（解合重落根）", "concept_row_id" in open(os.path.join(ROOT, "token.h"), encoding="utf-8").read()),
    ]
    out = run("::concept merge 猫 狗\n::concept 猫\n::concept 狗\n"
              "::concept unmerge 猫 狗\n::concept 猫\n::concept 狗\n")
    ids = catdog("\n".join(l for l in out.splitlines() if "合并" not in l))
    checks.append(("内存中合并后同概念", len(ids) >= 2 and ids[0] == ids[1]))
    checks.append(("解合后恢复两个概念", len(ids) >= 4 and ids[2] != ids[3]))
    run("::concept merge 猫 狗\n::save m.bin\n")
    run("::concept unmerge 猫 狗\n::save u.bin\n", model="m.bin")
    reload = run("::concept 猫\n::concept 狗\n::concept stats\n", model="u.bin")
    ids2 = catdog(reload)
    checks.append(("存读后解合仍生效", len(ids2) >= 2 and ids2[0] != ids2[1]))
    checks.append(("标记节点在图中", "[概念:!猫=狗]" in run("::rel [概念:!猫=狗]\n", model="u.bin")))
    sem = run("::concept merge 猫 狗\n::concept unmerge 猫 狗\n猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    off = run("::concept merge 猫 狗\n::concept unmerge 猫 狗\n::save o.bin\n",
              env_extra={"AIP_NOCONCEPTPERSIST": "1"})
    checks.append(("消融：不持久化时不生成标记", "概念] 合并" in off))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 概念解合首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
