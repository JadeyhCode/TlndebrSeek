#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irpron_blind.py — §7.148 直答问句也记上一事实（指代；bucketload/pron）首跑。"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "irpron")


def build():
    os.makedirs(W, exist_ok=True)
    b = os.path.join(W, "build_aip3")
    r = subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                        "-DIR_FRONT_DEFAULT=3", "-o", b, "main.c", "-lm"],
                       cwd=ROOT, capture_output=True)
    return r.returncode == 0, b, (r.stdout + r.stderr).decode("utf-8", "replace")


def run_full(binp, text, env_extra=None):
    for f in ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
              "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            subprocess.run(["cp", "-f", src, W], check=False)
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    inp = ("::notepad off\n::char off\n::hypo cache off\n::rel analogy off\n"
           "::rel analogy solver off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([binp, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def last_reply(out):
    reps = []
    for l in out.splitlines():
        k = l.find("AI > ")
        if k >= 0:
            reps.append(l[k + 5:].strip())
    return reps[-1] if reps else ""


def checks_for(binp):
    probe = "猫 属于 动物 吗\n它 属于 动物 吗\n"
    on = last_reply(run_full(binp, probe))
    off = last_reply(run_full(binp, probe, {"AIP_NODATA": "pron"}))
    return [
        ("指代答出「对」", "对" in on and "不 对" not in on),
        ("关 pron 后答复变了（桶承重）", on != off),
    ]


def main():
    checks = []
    okb, b, log = build()
    checks.append(("变体编译（默认 3）", okb))
    if okb:
        for name, g in checks_for(b):
            checks.append((name + "（默认 3）", g))
        for name, g in checks_for(os.path.join(ROOT, "build_aip")):
            checks.append((name + "（默认 0）", g))
    else:
        print(log[-400:])
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> IR 直答指代/消融首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
