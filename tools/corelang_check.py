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
    if bad:
        for h, why in bad[:20]: print("  [FAIL] %s %s" % (h, why))
        print("=> corelang：%d 处领域词" % len(bad))
        return 1
    print("=> corelang：%d 个核头文件无领域词 PASS" % len(HEADERS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
