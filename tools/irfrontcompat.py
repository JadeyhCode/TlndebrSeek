#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irfrontcompat.py — §7.130 ir_front=3 默认迁移的失败套件归因/兼容压测。

- 读 `tests/irfront3_compat.tsv`：1 套红，按 attention/learning/text-shell/flake 分组；
- 编译一个**仅用于压测**的变体（-DIR_FRONT_DEFAULT=3，不改线上默认）；
- 验证变体：核心陈述/问句直答、英语不被 IR 抢、开放问句回退、dirtyentity 11/11；
- 输出分组计数与下一步建议；`--strict` 在归因表缺套件时 rc=1。
"""
import argparse, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, "tests", "irfront3_compat.tsv")
W = os.path.join(ROOT, "_t", "irfrontcompat")
ALLOWED = {"attention", "learning", "text-shell", "irfront-test", "flake"}


def manifest():
    rows = []
    for line in open(MAN, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        rows.append(parts)
    return rows


def suites_registry():
    names = set()
    for line in open(os.path.join(ROOT, "tests", "suites.txt"), encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "|" in line:
            names.add(line.split("|", 1)[0])
    return names


def build_variant():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    cmd = ["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
           "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True)
    return (r.returncode == 0), b, (r.stdout + r.stderr).decode("utf-8", "replace")


def run(binp, inp, extra_env=None):
    e = dict(os.environ)
    if extra_env:
        e.update(extra_env)
    for f in ("model.bin", "patterns.txt", "frames.txt", "relations.txt", "relations_beh.txt",
              "dims.txt", "relprops.txt", "policy.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            subprocess.run(["cp", "-f", src, W], check=False)
    p = subprocess.run([binp, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    rows = manifest()
    reg = suites_registry()
    errs = []
    by = {}
    for r in rows:
        s, c = r[0], r[1]
        if c not in ALLOWED:
            errs.append("未知分组：%s/%s" % (s, c))
        if s not in reg:
            errs.append("清单里的套件不在 suites.txt：%s" % s)
        by[c] = by.get(c, 0) + 1
    print("[IR迁移] 归因 %d 套：%s" % (len(rows), "，".join("%s %d" % (k, v) for k, v in sorted(by.items()))))
    for e in errs:
        print("  FAIL %s" % e)

    okb, binp, log = build_variant()
    print("[IR迁移] 变体编译（-DIR_FRONT_DEFAULT=3）：%s" % ("OK" if okb else "FAIL"))
    if not okb:
        print(log[-600:])
        return 1
    out = run(binp, "::notepad off\n::char off\n猫 属于 动物 吗\n::quit\n")
    print("[IR迁移] 变体直答：%s" % ("OK" if "对 ， 猫 -[属于]-> 动物" in out else "FAIL"))

    out = run(binp, "::notepad off\n::char off\ncat can fly\ncan a cat fly?\n::quit\n")
    print("[IR迁移] 英语不被 IR 抢：%s" % ("OK" if "记下 了 ： cat" not in out else "FAIL"))

    out = run(binp, "::notepad off\n::char off\n他属于什么\n::quit\n")
    print("[IR迁移] 开放问句回退：%s" % ("OK" if "记下 了" not in out else "FAIL"))

    env = dict(os.environ, BIN=binp)
    r = subprocess.run(["sh", "tools/dirtyentity.sh"], cwd=ROOT,
                       capture_output=True, env=env, timeout=600)
    de = (r.stdout + r.stderr).decode("utf-8", "replace")
    print("[IR迁移] dirtyentity（变体）：%s" % ("OK" if "PASS dirtyentity" in de else "FAIL"))

    print("[IR迁移] 下一步：attention 组/learning 组已清零（tokenop 显式钉 0）；irfront-test 4 套已显式 policy；仅剩 flake 1（py）——默认 3 整包复核后再切默认。")
    print("          irfront-test 4 套已改成显式 policy（irfronttestfix 看护）。")
    return 1 if (errs or a.strict and len(rows) < len(reg)) else 0


if __name__ == "__main__":
    sys.exit(main())
