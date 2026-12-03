#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""constructaudit_blind.py — v0.09f §11.9 构式不变量审计首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "constructaudit")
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


def bad0(out):
    m = re.search(r"\*\*违规=(\d+)\*\*", out)
    return bool(m) and m.group(1) == "0"


def main():
    prep()
    checks = []
    checks.append(("出厂 0 违规", bad0(run("::construct audit\n"))))
    defined = run("::construct define 及物 主语 动词 宾语\n::construct audit\n")
    checks.append(("define 后 0 违规", bad0(defined)))
    adopted = run("::construct adopt 属于\n::construct apply 属于 猫 动物\n"
                  "::construct rollback 属于\n::construct audit\n")
    checks.append(("adopt/apply/rollback 后 0 违规", bad0(adopted)))
    checks.append(("应用计数被审计到", "应用=" in adopted))
    run("::construct define 及物 主语 动词 宾语\n::construct adopt 属于\n::save a.bin\n")
    after = run("::construct audit\n", model="a.bin")
    checks.append(("存读后 0 违规", bad0(after) and "构式=2" in after))
    off = run("::construct audit\n", env_extra={"AIP_NOCONSTRUCT": "1"})
    checks.append(("AIP_NOCONSTRUCT=1 消融", "构式] 关（AIP_NOCONSTRUCT=1" in off))
    sem = run("猫 属于 动物 吗\n")
    checks.append(("语义答案不变", "对 ， 猫 -[属于]-> 动物" in sem))
    checks.append(("审计只读（两次一致）", run("::construct audit\n") == run("::construct audit\n")))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 构式审计首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
