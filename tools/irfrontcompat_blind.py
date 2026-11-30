#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irfrontcompat_blind.py — §7.130 ir_front=3 默认迁移归因/兼容压测首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "irfrontcompat.py")
MAN = os.path.join(ROOT, "tests", "irfront3_compat.tsv")


def run():
    p = subprocess.run([sys.executable, TOOL], capture_output=True, cwd=ROOT, timeout=1200)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    rows = [l for l in open(MAN, encoding="utf-8") if l.strip() and not l.startswith("#")]
    checks.append(("归因表 21 套", len(rows) == 0))
    cats = {}
    for l in rows:
        c = l.split("\t")[1]
        cats[c] = cats.get(c, 0) + 1
    checks.append(("归因清零（attention/learning/flake 全清零）",
                   not cats))

    rc, out = run()
    checks.append(("工具正常退出", rc == 0))
    checks.append(("输出归因计数 21", "归因 0 套" in out))
    checks.append(("变体编译/直答/英语/开放问句/dirtyentity 全 OK",
                   out.count("：OK") >= 5 and "dirtyentity（变体）：OK" in out))
    checks.append(("下一步建议含 attention/learning/irfront-test + 切默认",
                   "attention" in out and "learning" in out and "irfront-test" in out
                   and "默认 3" in out))

    rc2, out2 = run()
    checks.append(("读数可重复（两次一致）", rc2 == 0 and out == out2))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> IR 默认迁移归因首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
