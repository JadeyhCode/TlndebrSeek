#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""relseam_blind.py — v0.09c §8.4 关系名只在边界查名（首跑）。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "relseam")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
         "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, exist_ok=True)
    for f in FILES:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy2(src, W)


def run(text):
    inp = ("::notepad off\n::char off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    src_r = open(os.path.join(ROOT, "rel.h"), encoding="utf-8").read()
    src_a = open(os.path.join(ROOT, "adapter.h"), encoding="utf-8").read()
    src_m = open(os.path.join(ROOT, "main.c"), encoding="utf-8").read()
    checks = [
        ("rel.h 有名字归一钩子", "rel_set_name_normalizer" in src_r and "rel_name_norm" in src_r),
        ("适配器实现关系名归一", "adapter_rel_name_normalize" in src_a),
        ("启动时注册钩子", "rel_set_name_normalizer(adapter_rel_name_normalize)" in src_m),
    ]
    out = run("::relbeh 属于\n::relbeh 要不要算\n::relbeh stats\n")
    lines = [l for l in out.splitlines() if "关系schema" in l]
    checks.append(("schema 正常加载", "有效 18 条" in out))
    checks.append(("别名走边界归一（要不要算→属于）",
                   any("属于 id=1" in l for l in lines) and len(lines) >= 2))
    checks.append(("非法行/回退计数仍在", "非法 0 行" in out))
    s2 = open(os.path.join(ROOT, "rel_schema.h"), encoding="utf-8").read()
    checks.append(("RelSchema 存 alias_id（装载时解析）", "alias_id" in s2))
    alias = run("::relbeh 是\n")
    checks.append(("别名显示用 id（是→属于 id=1）", "是别名 → 属于 id=1" in alias))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    with open(os.path.join(W, "policy.txt"), "w", encoding="utf-8") as f:
        f.write("adapter_syn=0\n")
    off = run("::relbeh 要不要算\n")
    checks.append(("adapter_syn=0 消融（不归一）",
                   "无 schema" in off and "要不要算" in off))
    with open(os.path.join(W, "relations_beh.txt"), "w", encoding="utf-8") as f:
        f.write("属于 | trans,excl,subclass | inv=包含 | roles=主体,类别\n"
                "是 | alias=不存在的目标\n")
    bad = run("::relbeh\n")
    checks.append(("非法别名在装载边界拒绝", "非法 1 行" in bad and "目标不存在" in bad))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 关系名边界首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
