#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irfront3decision_blind.py — §7.125 ir_front=3 默认切换决策档案首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "irfront3_decision.py")
OUT = os.path.join(ROOT, "_t", "ir_front3_decision.txt")


def run(args):
    p = subprocess.run([sys.executable, TOOL] + args, capture_output=True, cwd=ROOT, timeout=900)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    rc, out = run(["--selftest"])
    checks.append(("自检 5/5", rc == 0 and "默认切换自检：5/5" in out))
    checks.append(("隐藏红/差异/UNKNOWN/延迟各判 0",
                   out.count("decide=0（期望 0）OK") == 4))

    rc, o1 = run(["--quick"])
    rc2, o2 = run(["--quick"])
    def stable(s):
        return [l for l in s.splitlines()
                if not l.startswith("时间：") and not l.startswith("延迟：")]
    checks.append(("quick 可重复（除时间/延迟）", rc == 0 and rc2 == 0 and stable(o1) == stable(o2)))
    checks.append(("quick 保守建议 0（未跑 hidden/capbench）", "建议默认值：0" in o1))
    checks.append(("读数含 tries/直接答/changed",
                   all(k in o1 for k in ("tries=", "直接答=", "changed="))))

    rows = open(OUT, encoding="utf-8").read() if os.path.isfile(OUT) else ""
    checks.append(("决策档案落盘且含回退开关",
                   "建议默认值：" in rows and "回退开关：policy ir_front=0" in rows))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> 默认切换决策首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
