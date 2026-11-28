#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""benchlayers_blind.py — §7.118 评测失败归因（语言层/思考层）首跑。"""
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = {"gsm8k": os.path.join(ROOT, "tools", "benchadapt.py"),
         "babi": os.path.join(ROOT, "tools", "benchbabi.py")}
TSV = {"gsm8k": os.path.join(ROOT, "_t", "benchadapt_gsm8k.tsv"),
       "babi": os.path.join(ROOT, "_t", "benchbabi.tsv")}


def run(path):
    p = subprocess.run([sys.executable, path], capture_output=True, cwd=ROOT, timeout=1500)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    outs = {}
    for name, path in TOOLS.items():
        rc, out = run(path)
        outs[name] = out
        checks.append(("%s 工具正常退出" % name, rc == 0))
        m = re.search(r"pass (\d+) / refuse (\d+) / wrong (\d+)（共 (\d+)）", out)
        l = re.search(r"语言层 (\d+) / 思考层 (\d+)（非 pass 合计 (\d+)）", out)
        checks.append(("%s 有分层行且和=非 pass" % name,
                       bool(m) and bool(l) and
                       int(l.group(1)) + int(l.group(2)) == int(l.group(3)) and
                       int(l.group(3)) == int(m.group(2)) + int(m.group(3))))
        lines = open(TSV[name], encoding="utf-8").read().splitlines()
        checks.append(("%s TSV 5 列且 layer 合法" % name,
                       len(lines) == 20 and all(
                           len(x.split("\t")) == 5 and
                           (x.split("\t")[4] in ("language", "thought") or
                            (x.split("\t")[2] == "pass" and x.split("\t")[4] == "-"))
                           for x in lines)))

    rc1, o1 = run(TOOLS["gsm8k"])
    rc2, o2 = run(TOOLS["gsm8k"])
    lay = lambda s: re.search(r"语言层 (\d+) / 思考层 (\d+)", s).groups()
    checks.append(("归因可重复（两次一致）", rc1 == 0 and rc2 == 0 and lay(o1) == lay(o2)))
    checks.append(("如实说明低分不调题", "不调题、不改判分" in outs["gsm8k"] and
                   "不调题、不改判分" in outs["babi"]))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> 评测分层归因首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
