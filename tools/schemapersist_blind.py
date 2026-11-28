#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""schemapersist_blind.py — §7.119 schema 持久化（图优先 / 文件回退 / NOSCHEMA）首跑。"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "build_aip")
W = os.path.join(ROOT, "_t", "schemapersist")


def run(args, inp, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run([BIN, "--model"] + args, input=inp.encode(),
                       capture_output=True, cwd=W, timeout=180, env=e)
    return (p.stdout + p.stderr).decode("utf-8", "replace")


def flags(out):
    m = re.search(r"\[关系schema\] 属于 id=\d+ line=\d+ flags=([^ ]+)", out)
    return m.group(1) if m else ""


def main():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W)
    shutil.copy(BIN, os.path.join(W, "build_aip"))
    shutil.copy(os.path.join(ROOT, "model.bin"), os.path.join(W, "model.bin"))
    for f in ("patterns.txt", "frames.txt", "relations.txt", "relprops.txt",
              "policy.txt", "relations_beh.txt", "dims.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy(src, os.path.join(W, f))
    checks = []

    base = run(["model.bin"], "::relbeh 属于\n::quit\n")
    fb = flags(base)
    checks.append(("文件基线有 18 行且属于带 trans",
                   "有效 18 条" in base and "trans" in fb))

    out = run(["model.bin"], "::schema save\n::save\n::quit\n")
    checks.append(("save 写入图事实", "已把 18 行 schema 落成图事实" in out and "不改模型版本" in out))
    checks.append(("save 后模型文件存在", os.path.getsize(os.path.join(W, "model.bin")) > 0))

    shutil.copy(os.path.join(W, "model.bin"), os.path.join(W, "graph.bin"))
    shutil.move(os.path.join(W, "relations_beh.txt"), os.path.join(W, "beh.off"))
    out = run(["graph.bin"], "::schema status\n::relbeh 属于\n::quit\n")
    checks.append(("无文件 ⇒ 图优先装载 18 行", "图优先" in out and "从图装载 18 行" in out))
    checks.append(("图里的属于 flags 与文件基线一致", flags(out) == fb and "trans" in fb))
    checks.append(("status 显示 18 行/图事实有", "18 行" in out and "图事实：有" in out))

    out = run(["graph.bin"], "::relbeh 属于\n::quit\n", {"AIP_NOSCHEMA": "1"})
    checks.append(("NOSCHEMA=1 回退 AI_RELS（没有 schema flags 行）",
                   "回退 AI_RELS" in out and "flags=" not in out))

    # 文件被改成只有 excl：图优先应仍显示 trans
    with open(os.path.join(W, "relations_beh.txt"), "w", encoding="utf-8") as f:
        f.write("属于 | excl | inv=包含 | roles=主体,类别 | card=single | evidence=axiom\n")
    out = run(["graph.bin"], "::relbeh 属于\n::quit\n")
    checks.append(("图覆盖文件：文件只有 excl 仍是 trans", "trans" in flags(out)))

    shutil.move(os.path.join(W, "beh.off"), os.path.join(W, "relations_beh.txt"))
    out = run(["model.bin"], "::relbeh 属于\n::quit\n")
    checks.append(("无图事实 ⇒ 文件基线不变", flags(out) == fb))

    o1 = run(["graph.bin"], "::schema status\n::quit\n")
    o2 = run(["graph.bin"], "::schema status\n::quit\n")
    checks.append(("读数确定（两次一致）", o1 == o2))

    ok = sum(1 for _, g in checks if g)
    for name, good in checks:
        print("  [%s] %s" % ("OK" if good else "FAIL", name))
    print("=> schema 持久化首跑：%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
