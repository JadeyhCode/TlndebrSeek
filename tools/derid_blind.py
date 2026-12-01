#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""derid_blind.py — v0.09c §8.6 证据树按 id 引用（::der ids）首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "derid")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
         "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, exist_ok=True)
    for f in FILES:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy2(src, W)


def run(text, env_extra=None):
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    inp = ("::notepad off\n::char off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    checks = []
    ai_h = open(os.path.join(ROOT, "ai.h"), encoding="utf-8").read()
    checks.append(("DerStep 存 subj_id/obj_id", "subj_id" in ai_h and "obj_id" in ai_h))
    out = run("::concept stats\n猫 有 毛 吗\n::der ids\n::concept 猫\n::concept 毛\n")
    dm = re.search(r"概念#(\d+)/(\d+) 词形#(\d+)/(\d+)（猫 → 毛）", out)
    cm = re.search(r"猫 ⇒ 概念 #(\d+) · 词形 #(\d+)", out)
    mm = re.search(r"毛 ⇒ 概念 #(\d+) · 词形 #(\d+)", out)
    checks.append(("::der ids 打出证据步 ID", bool(dm)))
    checks.append(("猫的证据概念/词形 id 与 ::concept 一致",
                   bool(dm and cm and dm.group(1) == cm.group(1) and dm.group(3) == cm.group(2))))
    checks.append(("毛的证据概念/词形 id 与 ::concept 一致",
                   bool(dm and mm and dm.group(2) == mm.group(1) and dm.group(4) == mm.group(2))))
    text = run("::concept stats\n猫 有 毛 吗\n::der\n")
    checks.append(("文本视图仍按名字渲染",
                   "事实 ✓" in text and "（继承）" in text and "缺口=0" in text))
    off = run("::concept stats\n猫 有 毛 吗\n::der ids\n::concept 猫\n",
              env_extra={"AIP_NOCONCEPT": "1"})
    checks.append(("AIP_NOCONCEPT=1：自省关，证据 ID 仍可用",
                   "概念] 关（AIP_NOCONCEPT=1" in off and "概念#" in off))
    byid = run("::concept stats\n猫 有 毛 吗\n::der\n",
               env_extra={"AIP_DERID_VERIFY": "1", "AIP_DERID_NULLPTR": "1"})
    checks.append(("清空 Token* 后按 id 复核仍 0 缺口",
                   "缺口=0" in byid and "规则 ✓" in byid))
    default_id = run("::concept stats\n猫 有 毛 吗\n::der\n",
                     env_extra={"AIP_DERID_NULLPTR": "1"})
    checks.append(("默认路径就按 id（不设 VERIFY 也过）",
                   "缺口=0" in default_id and "规则 ✓" in default_id))
    ai_h2 = open(os.path.join(ROOT, "ai.h"), encoding="utf-8").read()
    checks.append(("DerStep 固化概念/词形 id 字段",
                   "subj_cid" in ai_h2 and "subj_lex" in ai_h2))
    fixed = run("::concept stats\n猫 有 毛 吗\n::der ids\n"
                "::concept merge 猫 毛\n::der ids\n::concept 猫\n::concept 毛\n")
    ids = re.findall(r"概念#(\d+)/(\d+) 词形#(\d+)/(\d+)", fixed)
    checks.append(("合并概念后证据 ID 不漂移（构造期固化）",
                   len(ids) >= 6 and ids[0:3] == ids[3:6] and "猫 ⇒ 概念 #" in fixed))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 证据树 ID 视图首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
