#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quotes_blind.py — v0.09d §9.6 quotes/means 的 use–mention 扩展首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "quotes")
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
    out = run("他说「猫」是什么意思\n::utter 1\n")
    checks.append(("引号里的形式被提到（quotes）", "quotes：猫" in out))
    checks.append(("引用形式有 means 义项", re.search(r"means：.*\[义:", out) is not None))
    normal = run("猫 属于 动物 吗\n::utter 1\n")
    checks.append(("普通使用不产生 quotes", "quotes：-" in normal))
    run("他说「猫」是什么意思\n::save q.bin\n")
    after = run("::utter 1\n", model="q.bin")
    checks.append(("存读后 quotes/means 仍在", "quotes：猫" in after and "means：[义:" in after))
    off = run("他说「猫」是什么意思\n::utter 1\n", env_extra={"AIP_NOQUOTES": "1"})
    checks.append(("AIP_NOQUOTES=1 消融（无 quotes/means）",
                   "quotes：-" in off and "means：-" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("quotes 是普通边（不显示关系名）", "-[quotes]->" not in out))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> quotes/means 首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
