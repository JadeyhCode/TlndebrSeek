#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mergestats_blind.py — v0.09e §10.8 合并统计/预算读数首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "mergestats")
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
    out = run("::merge apply e4 b8 a\n::merge apply e5 a4 b\n::merge undo e5 a4\n::merge stats\n")
    m = re.search(r"合并标记=(\d+) 撤销=(\d+) 生效=(\d+) ｜ 折叠增益≈(\d+) 字节 ｜ 日志行=(\d+)", out)
    checks.append(("apply/undo 计数一致", bool(m) and m.group(1) == "2" and m.group(2) == "1"
                   and m.group(3) == "1"))
    checks.append(("增益与日志行 >0", bool(m) and int(m.group(4)) > 0 and int(m.group(5)) == 3))
    checks.append(("报双预算", "预算：条数=8 增益上限=0" in out))
    run("::merge apply e4 b8 a\n::merge apply e5 a4 b\n::merge undo e5 a4\n::save s.bin\n")
    after = run("::merge stats\n", model="s.bin")
    checks.append(("存读后统计稳定", "合并标记=2 撤销=1 生效=1" in after))
    off = run("::merge stats\n", env_extra={"AIP_NOMERGE": "1"})
    checks.append(("AIP_NOMERGE=1 消融", "合并] 关（AIP_NOMERGE=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("统计只读（再来一次不变）", run("::merge stats\n") == run("::merge stats\n")))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 合并统计首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
