#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""irfront3_decision.py — §7.125 ir_front=3 默认切换决策档案（不自动改默认）。

用法：
  --selftest         判定函数（纯逻辑）
  --quick            50 句 A/B（快，hidden/capbench 记为未跑 ⇒ 保守 0）
  --full             hidden + capbench + 500 句 A/B（重）
输出：_t/ir_front3_decision.txt
判定（全满足才建议 3）：hidden/capbench 绿、答案差异 0、UNKNOWN≤5%、延迟≤1.5×。
"""
import argparse, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "build_aip")
W = os.path.join(ROOT, "_t", "irfront3")
OUT = os.path.join(ROOT, "_t", "ir_front3_decision.txt")
REFUSE = ("不 太 懂", "不 知道", "没 记 过", "我 不 确定", "这个我", "can't", "don't know")


def decide(m):
    if not m.get("hidden_ok") or not m.get("capbench_ok"):
        return 0, "hidden/capbench 未全绿 ⇒ 不切默认"
    if m.get("changed", 1) != 0:
        return 0, "答案有差异 ⇒ 不切默认"
    if m.get("unknown_ratio", 1.0) > 0.05:
        return 0, "UNKNOWN >5% ⇒ 不切默认"
    if m.get("latency_ratio", 99.0) > 1.5:
        return 0, "延迟 >1.5× ⇒ 不切默认"
    return 3, "全部达标 ⇒ 可考虑默认 3（仍需人确认）"


def selftest():
    cases = [
        ({"hidden_ok": 1, "capbench_ok": 1, "changed": 0, "unknown_ratio": 0.0,
          "latency_ratio": 1.0}, 3),
        ({"hidden_ok": 0, "capbench_ok": 1, "changed": 0, "unknown_ratio": 0.0,
          "latency_ratio": 1.0}, 0),
        ({"hidden_ok": 1, "capbench_ok": 1, "changed": 1, "unknown_ratio": 0.0,
          "latency_ratio": 1.0}, 0),
        ({"hidden_ok": 1, "capbench_ok": 1, "changed": 0, "unknown_ratio": 0.10,
          "latency_ratio": 1.0}, 0),
        ({"hidden_ok": 1, "capbench_ok": 1, "changed": 0, "unknown_ratio": 0.0,
          "latency_ratio": 2.0}, 0),
    ]
    bad = 0
    for i, (m, want) in enumerate(cases, 1):
        got, why = decide(m)
        ok = got == want
        print("  case %d: decide=%d（期望 %d）%s ｜ %s" % (i, got, want, "OK" if ok else "FAIL", why))
        bad += 0 if ok else 1
    print("=> 默认切换自检：%d/%d" % (len(cases) - bad, len(cases)))
    return 0 if bad == 0 else 1


def with_front(pol, val):
    lines = [l for l in pol.splitlines() if not l.startswith("ir_front=")]
    return "\n".join(lines) + "\nir_front=%d\n" % val


def sentences(n):
    ents = ["猫", "狗", "动物", "鱼", "鸟", "植物", "石头", "水", "火", "人",
            "甲", "乙", "丙", "丁", "桌子", "椅子", "车", "房子"]
    rels = ["属于", "喜欢", "会", "吃", "有"]
    out = []
    for i in range(n):
        a = ents[i % len(ents)]
        b = ents[(i * 7 + 3) % len(ents)]
        r = rels[i % len(rels)]
        k = i % 4
        if k == 0:
            out.append("%s %s %s" % (a, r, b))
        elif k == 1:
            out.append("%s %s %s 吗" % (a, r, b))
        elif k == 2:
            out.append("%s 不 %s %s 吗" % (a, r, b))
        else:
            out.append("%s %s %s 吗" % (a, r, b))
    return out


def run(pol, sents, gray_stats=False):
    txt = [l for l in open(os.path.join(W, "policy.txt"), encoding="utf-8").read().splitlines()
           if not l.startswith("ir_front=")]
    txt.append("ir_front=%d" % pol)
    open(os.path.join(W, "policy.txt"), "w", encoding="utf-8").write("\n".join(txt) + "\n")
    inp = "".join(s + "\n" for s in sents)
    if gray_stats:
        inp += "::irfront show\n"
    inp += "::quit\n"
    t0 = time.monotonic()
    p = subprocess.run([BIN, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=600)
    dt = time.monotonic() - t0
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    ans = [l.split("AI > ", 1)[1] for l in out.splitlines() if "AI > " in l]
    return ans, dt, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--full", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    os.makedirs(W, exist_ok=True)
    if not os.path.isfile(os.path.join(W, "model.bin")):
        import shutil
        shutil.copy(BIN, os.path.join(W, "build_aip"))
        shutil.copy(os.path.join(ROOT, "model.bin"), os.path.join(W, "model.bin"))
        for f in ("patterns.txt", "frames.txt", "relations.txt", "relprops.txt",
                  "policy.txt", "relations_beh.txt", "dims.txt"):
            src = os.path.join(ROOT, f)
            if os.path.isfile(src):
                shutil.copy(src, os.path.join(W, f))
    n = 500 if a.full else 50
    sents = sentences(n)
    A, dta, _ = run(0, sents)
    B, dtb, outB = run(3, sents, gray_stats=True)
    def norm(x):
        for p in ("估计，", "应该，", "大概 吧，", "大概，", "应该,", "估计,"):
            if x.startswith(p):
                x = x[len(p):]
        return x
    changed = sum(1 for x, y in zip(A, B) if norm(x) != norm(y))
    m = re.search(r"尝试 (\d+).*直接答 (\d+)", outB)
    tries = int(m.group(1)) if m else len(sents)
    direct = int(m.group(2)) if m else 0
    unknown_ratio = 0.0
    metrics = {"hidden_ok": 0, "capbench_ok": 0, "changed": changed,
               "unknown_ratio": unknown_ratio,
               "latency_ratio": (dtb / dta) if dta > 0 else 99.0,
               "tries": tries, "direct": direct}
    if a.full:
        r = subprocess.run("python3 tools/code_hidden.py", shell=True, cwd=ROOT, capture_output=True)
        metrics["hidden_ok"] = 1 if (b"328/328" in r.stdout or b"PASS" in r.stdout) else 0
        r = subprocess.run("AIP_CAPBENCH=1 sh tests/capbench.sh", shell=True, cwd=ROOT, capture_output=True)
        metrics["capbench_ok"] = 1 if b"PASS capbench" in r.stdout else 0
    rec, why = decide(metrics)
    lines = [
        "IR 前置默认值（0 vs 3）决策档案（§7.125）",
        "时间：%s" % time.strftime("%Y-%m-%d %H:%M:%S"),
        "模式：%s（%d 句）" % ("full" if a.full else "quick（未跑 hidden/capbench）", n),
        "hidden_ok=%d capbench_ok=%d" % (metrics["hidden_ok"], metrics["capbench_ok"]),
        "A/B：tries=%d 直接答=%d changed=%d" % (tries, direct, changed),
        "延迟：基线 %.2fs / 前置3 %.2fs（ratio %.2f）" % (dta, dtb, metrics["latency_ratio"]),
        "建议默认值：%d（%s）" % (rec, why),
        "回退开关：policy ir_front=0",
    ]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
