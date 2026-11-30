#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""releasecheck_blind.py — §7.108 v0.09b 收尾清单审计首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "releasecheck.py")


def run(args):
    p = subprocess.run([sys.executable, TOOL] + args, capture_output=True, cwd=ROOT, timeout=300)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    rc, out = run(["--selftest"])
    checks.append(("自检 3/3", rc == 0 and "收尾清单自检：3/3" in out))
    checks.append(("自检覆盖 done 无证据 / gap 无缺口", "selftest 2" in out and "selftest 3" in out))

    rc, out = run([])
    checks.append(("结构合法（0 错误）", rc == 0 and "FAIL" not in out))
    rows = [l for l in open(os.path.join(ROOT, "docs", "v0.09b-收尾清单.md"), encoding="utf-8")
            if l.startswith("|") and not l.startswith("|---") and "阶段" not in l]
    checks.append(("覆盖 P0–P4 + 路线 + 发布", ("行数 %d" % len(rows)) in out))
    # gap 数随修复变化：以清单里的 gap 行为准，不硬编码 5
    doc = open(os.path.join(ROOT, "docs", "v0.09b-收尾清单.md"), encoding="utf-8").read()
    want_gaps = sum(1 for l in doc.splitlines() if l.startswith("|") and "| gap |" in l)
    if want_gaps:
        checks.append(("诚实报告 gap（数量=清单 gap 行）",
                       out.count("GAP") == want_gaps and "未达 v0.09b 发布" in out))
        checks.append(("gap 含当前真实缺口（核只吃 IR）", "核只吃 IR" in out))
    else:
        checks.append(("诚实报告 0 gap（全部 done）",
                       "gap 0" in out and "全部 done" in out and "GAP" not in out))
        checks.append(("无 gap 时给出可发布判断", "可进入发布评审" in out))

    rc, out2 = run(["--strict"])
    if want_gaps:
        checks.append(("--strict 有 gap ⇒ 发布闸门拒绝（rc=1）",
                       rc == 1 and "发布闸门拒绝" in out2))
    else:
        checks.append(("--strict 无 gap ⇒ 发布闸门放行（rc=0）",
                       rc == 0 and "可进入发布评审" in out2))

    rc2, out3 = run([])
    checks.append(("读数确定（两次一致）", rc2 == 0 and out == out3))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> 收尾清单审计首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
