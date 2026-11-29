#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irattn_blind.py — §7.132 IR 直答/直写也要更新注意力（attention/focuscap）首跑。"""
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irattn")
BASE = open(os.path.join(ROOT, "policy.txt"), encoding="utf-8").read()


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def run(binp, pol, inp):
    for f in ("model.bin", "patterns.txt", "frames.txt", "relations.txt", "relations_beh.txt",
              "dims.txt", "relprops.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            subprocess.run(["cp", "-f", src, W], check=False)
    txt = [l for l in BASE.splitlines() if not l.startswith(("ir_front=", "att_topk="))]
    if pol:
        txt.append(pol)
    open(os.path.join(W, "policy.txt"), "w", encoding="utf-8").write("\n".join(txt) + "\n")
    p = subprocess.run([binp, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=180)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if not okb:
        print(log[-400:])
        print("=> IR 注意力首跑：0/1")
        return 1
    out = run(b, None, "::notepad off\n::char off\n猫 属于 动物 吗\n::att\n::quit\n")
    checks.append(("直答后预算 1.00", "预算 1.00" in out))
    checks.append(("直答后有注意力份额", out.count("份额 ") >= 1))
    checks.append(("每项有来源", "来源 " in out))
    out = run(b, "att_topk=1", "::notepad off\n::char off\n猫 属于 动物 吗\n::att\n::quit\n")
    checks.append(("att_topk=1 生效", out.count("份额 ") == 1))
    out = run(b, None, "::notepad off\n::char off\n猫 属于 动物\n::att\n::quit\n")
    checks.append(("直写陈述也更新注意力", "预算 1.00" in out and out.count("份额 ") >= 1))
    o1 = run(b, None, "::notepad off\n::char off\n猫 属于 动物 吗\n::att\n::quit\n")
    o2 = run(b, None, "::notepad off\n::char off\n猫 属于 动物 吗\n::att\n::quit\n")
    checks.append(("读数确定（两次一致）", o1 == o2))
    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> IR 注意力首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
