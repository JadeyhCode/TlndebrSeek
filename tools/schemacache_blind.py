#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""schemacache_blind.py — v0.09c §8.14 动态关系 schema id 缓存首跑。"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "_t", "schemacache")
FILES = ("model.bin", "patterns.txt", "frames.txt", "relations.txt",
         "relations_beh.txt", "dims.txt", "relprops.txt", "policy.txt")


def prep():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W, exist_ok=True)
    for f in FILES:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy2(src, W)


def run(text, env_extra=None):
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    inp = ("::notepad off\n::char off\n" + text.rstrip("\n") + "\n::quit\n")
    p = subprocess.run([os.path.join(ROOT, "build_aip"), "--model", "model.bin"],
                       input=inp.encode(), capture_output=True, cwd=W, timeout=300, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def main():
    prep()
    src = open(os.path.join(ROOT, "rel.h"), encoding="utf-8").read()
    checks = [
        ("rel_schema_of 有 id 缓存", "g_rss" in src and "RELSCHEMA_CACHE_MAX" in src),
        ("缓存有消融口 AIP_NOSCHEMACACHE", "AIP_NOSCHEMACACHE" in src),
    ]
    q = "甲 认识 乙\n乙 认识 甲 吗\n::schema load\n乙 认识 甲 吗\n::relbeh 包含\n"
    on = run(q)
    checks.append(("动态关系对称 + schema load 后仍成立",
                   on.count("对 ， 乙 -[认识·对称]-> 甲") >= 2))
    checks.append(("schema 行仍可见", "包含 id=8" in on))
    off = run(q, {"AIP_NOSCHEMACACHE": "1"})
    checks.append(("AIP_NOSCHEMACACHE=1 消融逐字一致", on == off))
    nos = run("::relbeh 包含\n", {"AIP_NOSCHEMA": "1"})
    checks.append(("AIP_NOSCHEMA=1 回退 AI_RELS", "回退 AI_RELS" in nos))
    checks.append(("重复查询稳定", run(q) == on))
    ok = sum(1 for _, g in checks if g)
    for n, g in checks:
        print("  [%s] %s" % ("OK" if g else "FAIL", n))
    print("=> 动态 schema 缓存首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
