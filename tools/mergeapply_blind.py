#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mergeapply_blind.py — v0.09e §10.6 批量执行 + 撤销首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "mergeapply")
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
    out = run("::merge batch 3 --apply\n::merge replay\n")
    checks.append(("批量执行 3 条", "批量执行 3 条" in out and "回放：图里 3 条" in out))
    logs = open(os.path.join(W, "_t", "merge.tsv"), encoding="utf-8").read().splitlines()
    checks.append(("日志逐条记 3 行", len(logs) == 3))
    fold = run("::merge apply e7 8c 折叠\n::form 猫\n::merge undo e7 8c\n::form 猫\n")
    checks.append(("apply 后折叠、undo 后不折叠",
                   fold.count("{合:e78c}") == 1 and "折叠：e7 8c ab" in fold))
    run("::merge apply e7 8c 折叠\n::merge undo e7 8c\n::save u.bin\n")
    after = run("::merge replay\n::form 猫\n", model="u.bin")
    checks.append(("存读后撤销仍生效", "回放：图里 0 条" in after and "{合:e78c}" not in after))
    cap = run("::merge batch 100 --apply\n::merge replay\n")
    n = len(re.findall(r"回放：图里 (\d+) 条", cap))
    checks.append(("批量执行也受预算（≤8）", n == 1 and int(re.search(r"图里 (\d+) 条", cap).group(1)) <= 8))
    off = run("::merge batch 3 --apply\n", env_extra={"AIP_NOMERGE": "1"})
    checks.append(("AIP_NOMERGE=1 消融", "合并] 关（AIP_NOMERGE=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 批量执行/撤销首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
