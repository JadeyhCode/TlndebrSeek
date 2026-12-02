#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""utterance_blind.py — v0.09d §9.3 Utterance 显式节点首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "utterance")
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
    checks = []
    out = run("猫 属于 动物 吗\n::utter stats\n::utter 1\n::utter 2\n")
    m = re.search(r"Utterance (\d+)（用户 (\d+) / AI (\d+)", out)
    checks.append(("用户+直答各一条", bool(m) and m.group(1) == "2" and m.group(2) == "1" and m.group(3) == "1"))
    checks.append(("用户原文可查", "#1 用户：猫 属于 动物 吗" in out))
    checks.append(("AI 答复可查", "#2 AI：对 ， 猫 -[属于]-> 动物" in out))
    run("猫 属于 动物 吗\n::save u.bin\n")
    after = run("::utter stats\n::utter 1\n", model="u.bin")
    checks.append(("存读后话语仍在", "Utterance 2（用户 1 / AI 1" in after and "#1 用户：猫 属于 动物 吗" in after))
    multi = run("猫 属于 动物 吗\n猫 有 毛 吗\n::utter stats\n")
    checks.append(("多轮顺序编号", "Utterance 4（用户 2 / AI 2" in multi))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    off = run("猫 属于 动物 吗\n::utter stats\n", env_extra={"AIP_NOUTTER": "1"})
    checks.append(("AIP_NOUTTER=1 消融",
                   "话] 关（AIP_NOUTTER=1" in off and "对 ， 猫 -[属于]-> 动物" in off))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 话语显式节点首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
