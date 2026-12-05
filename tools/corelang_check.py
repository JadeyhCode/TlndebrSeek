#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""corelang_check.py — 守住“核内无领域词”的静态检查（v0.10 迁移）。"""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEADERS = ("gcore.h", "pat.h", "rw.h", "proof.h", "search.h", "gadapt.h",
           "compose.h", "meta.h", "general.h", "utm.h", "scale.h",
           "gbridge.h", "gmigrate.h", "irhook.h")
WORDS = re.compile(r"猫|狗|鸟|鱼|动物|属于|喜欢|讨厌|害怕|吃|飞|游泳|毛")


def main():
    bad = []
    for h in HEADERS:
        p = os.path.join(ROOT, h)
        if not os.path.isfile(p):
            bad.append((h, "missing")); continue
        s = open(p, encoding="utf-8", errors="replace").read()
        for m in WORDS.finditer(s):
            line = s.count("\n", 0, m.start()) + 1
            bad.append((h, "line %d: %s" % (line, m.group(0))))
    ir = open(os.path.join(ROOT, "ir.h"), encoding="utf-8", errors="replace").read()
    if re.search(r"(?<![A-Za-z0-9_])rel_parse\(", ir):
        bad.append(("ir.h", "直接调用 rel_parse，应走 adapter_rel_parse"))
    if re.search(r"(?<![A-Za-z0-9_])ai_tokenize\(", ir):
        bad.append(("ir.h", "直接调用 ai_tokenize，应走 adapter_tokenize"))
    if re.search(r"(?<![A-Za-z0-9_])adapter_parse_relation\(", ir):
        bad.append(("ir.h", "直接调用 adapter_parse_relation，应走 gadapt_parse_relation"))
    mc = open(os.path.join(ROOT, "main.c"), encoding="utf-8", errors="replace").read()
    rows = [(m.group(1), m.group(2)) for m in re.finditer(
        r'\{ "([a-z0-9_]+)", "([^"]*)", [0-9]+', mc)]
    names = {n for n, _ in rows}
    for n, alias in rows:
        if alias and alias in names and alias != n:
            bad.append(("main.c", "命令 %s 的 alias=%s 与命令名冲突，会抢同名的旧命令" % (n, alias)))
    if bad:
        for h, why in bad[:20]: print("  [FAIL] %s %s" % (h, why))
        print("=> corelang：%d 处违规" % len(bad))
        return 1
    print("=> corelang：%d 个核头文件无领域词；IR 走 adapter 入口 PASS" % len(HEADERS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
