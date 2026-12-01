#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""conceptseam_blind.py — v0.09c §8.1 概念/词形分离脚手架首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "conceptseam")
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


def main():
    prep()
    src_h = open(os.path.join(ROOT, "concept.h"), encoding="utf-8").read()
    src_t = open(os.path.join(ROOT, "token.h"), encoding="utf-8").read()
    checks = []
    checks.append(("concept.h 有 ConceptId/LexemeId", "ConceptId" in src_h and "LexemeId" in src_h))
    checks.append(("Token 有独立 concept/lexeme 字段",
                   "concept_id" in src_t and "lexeme_id" in src_t))
    out = run("::concept stats\n::concept 猫\n")
    m = re.search(r"概念 (\d+) / 词形 (\d+)", out)
    checks.append(("stats 报概念/词形计数", bool(m) and int(m.group(1)) > 0 and int(m.group(2)) > 0))
    checks.append(("单轮一概念一形式（首轮脚手架）", bool(m) and m.group(1) == m.group(2)))
    c = re.search(r"猫 ⇒ 概念 #(\d+) · 词形 #(\d+)", out)
    checks.append(("::concept 猫 打出两个 id", bool(c)))
    cid = c.group(1) if c else ""
    run("::concept 猫\n::save c.bin\n")
    after = run("::concept 猫\n", model="c.bin")
    checks.append(("概念 id 跨存读稳定（派生不写档）",
                   bool(cid) and ("概念 #%s " % cid) in after))
    ans = run("::concept stats\n猫 属于 动物 吗\n")
    checks.append(("语义答案不受概念层影响", "对 ， 猫 -[属于]-> 动物" in ans))
    off = run("::concept stats\n猫 属于 动物 吗\n", env_extra={"AIP_NOCONCEPT": "1"})
    checks.append(("AIP_NOCONCEPT=1 消融（只关自省）",
                   "概念] 关（AIP_NOCONCEPT=1" in off and "对 ， 猫 -[属于]-> 动物" in off))
    syn = run("::concept 猫咪\n::concept 猫\n")
    ids = re.findall(r"概念 #(\d+)", syn)
    checks.append(("同义词走适配器边界（猫咪→猫）",
                   "归一到 猫" in syn and len(ids) >= 2 and ids[0] == ids[1]))
    with open(os.path.join(W, "policy.txt"), "w", encoding="utf-8") as f:
        f.write("adapter_syn=0\n")
    nosyn = run("::concept 猫咪\n")
    checks.append(("adapter_syn=0 消融（不归一）", "图里没有「猫咪」" in nosyn))
    pf = os.path.join(W, "policy.txt")
    if os.path.isfile(pf):
        os.remove(pf)
    m1 = run("::concept stats\n::concept merge 猫 狗\n::concept stats\n"
             "::concept merge 猫 狗\n::concept stats\n::concept 猫\n::concept 狗\n")
    nums = re.findall(r"概念 (\d+) / 词形 (\d+)", m1)
    checks.append(("merge 幂等：概念数稳定、标记只加一个词形",
                   len(nums) >= 3 and nums[0][0] == nums[1][0] == nums[2][0]
                   and int(nums[1][1]) == int(nums[0][1]) + 1
                   and nums[1][1] == nums[2][1]))
    ids = re.findall(r"(?:猫|狗) ⇒ 概念 #(\d+)", m1)
    checks.append(("合并后猫/狗同概念", len(ids) >= 2 and ids[0] == ids[1]))
    sem = run("::concept merge 猫 狗\n猫 属于 动物 吗\n")
    checks.append(("合并只动概念层，语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    run("::concept merge 猫 狗\n::save merged.bin\n")
    reload = run("::concept stats\n::concept 猫\n::concept 狗\n", model="merged.bin")
    nr = re.search(r"概念 (\d+) / 词形 (\d+)", reload)
    rids = re.findall(r"(?:猫|狗) ⇒ 概念 #(\d+)", reload)
    checks.append(("合并随图存读（标记重放，猫/狗仍同概念）",
                   bool(nr) and int(nr.group(1)) < int(nr.group(2))
                   and len(rids) >= 2 and rids[0] == rids[1]))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 概念/词形分离脚手架首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
