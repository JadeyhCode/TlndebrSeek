#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""realizeseam_blind.py — v0.09g §12.4 realization 模板只读渲染首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "realizeseam")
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
    out = run("::realize set 属于 {主语} 属于 {宾语}\n::realize show 属于\n"
              "::realize apply 属于 猫 动物\n::realize stats\n")
    checks.append(("模板可存/可查", "属于 的模板：{主语} 属于 {宾语}" in out))
    rline = next((l for l in out.splitlines() if "猫 属于 动物" in l), "")
    checks.append(("占位符渲染", bool(rline) and "{主语}" not in rline and "{宾语}" not in rline))
    checks.append(("统计有文本模板", "模板=1 有文本=1" in out))
    second = run("::realize set 属于 {主语} 属于 {宾语}\n::realize set 属于 {主语} 是 {宾语}\n"
                 "::realize apply 属于 猫 动物\n")
    checks.append(("同一关系后写模板生效", "猫 是 动物" in second))
    run("::realize set 属于 {主语} 属于 {宾语}\n::save r.bin\n")
    after = run("::realize show 属于\n::realize apply 属于 猫 动物\n", model="r.bin")
    checks.append(("存读后模板仍在", "属于 的模板" in after and "猫 属于 动物" in after))
    miss = run("::realize apply 不存在 猫 动物\n")
    checks.append(("无模板明确失败", "没有" in miss and "模板" in miss))
    off = run("::realize set 属于 {主语} 属于 {宾语}\n::realize stats\n",
              env_extra={"AIP_NOREALIZE": "1"})
    checks.append(("AIP_NOREALIZE=1 消融", "实现] 关（AIP_NOREALIZE=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("模板只读（不接回复）", "只读渲染，不接回复" in out))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> realization 模板首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
