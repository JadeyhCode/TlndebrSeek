#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""benchbabi.py — §7.117 P4 bAbI qa1 子集适配（20 条：前 4 story × 5 问）。

流程：每条问题先按时间顺序教 context 里的英文陈述，再问；按“期望单词是否出现”判分。
明确拒绝算 refuse，其余 wrong。附 adapter_en=0 消融与问题逐字/5-gram 污染检查。
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "build_aip")
DATA = os.path.join(ROOT, "tests", "data", "babi_qa1_20.jsonl")
W = os.path.join(ROOT, "_t", "benchbabi")
REFUSE = ("can't solve this word problem", "won't guess", "don't know", "do not know",
          "no [syn]", "not in my graph", "不知道", "不 知道", "only answer")


def items():
    return [json.loads(l) for l in open(DATA, encoding="utf-8") if l.strip()]


def fresh():
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W)
    shutil.copy(BIN, os.path.join(W, "build_aip"))
    shutil.copy(os.path.join(ROOT, "model.bin"), os.path.join(W, "model.bin"))
    for f in ("patterns.txt", "frames.txt", "relations.txt", "relprops.txt",
              "policy.txt", "relations_beh.txt", "dims.txt"):
        src = os.path.join(ROOT, f)
        if os.path.isfile(src):
            shutil.copy(src, os.path.join(W, f))


def set_policy(extra):
    pol = open(os.path.join(ROOT, "policy.txt"), encoding="utf-8").read()
    lines = [l for l in pol.splitlines() if not l.startswith("adapter_en=")]
    lines.append(extra)
    open(os.path.join(W, "policy.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def ask_run(it):
    inp = "".join(c + "\n" for c in it["context"]) + it["question"] + "\n::quit\n"
    p = subprocess.run([BIN, "--model", "model.bin"], input=inp.encode(),
                       capture_output=True, cwd=W, timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    las = [l.split("AI > ", 1)[1] for l in out.splitlines() if "AI > " in l]
    return las[-1] if las else ""


VOCAB = set()


def layer_of(ans, verdict):
    """失败归因：语言层=没读懂/没映射；思考层=答里出现故事实体/地点但记错/推错。"""
    if verdict == "pass":
        return "-"
    low = ans.lower()
    if verdict == "refuse":
        return "language" if any(r in low for r in REFUSE) else "thought"
    words = set(re.findall(r"[a-z]+", low))
    return "thought" if words & VOCAB else "language"


def grade(ans, want):
    w = want.lower().strip()
    if w and re.search(r"\b%s\b" % re.escape(w), ans.lower()):
        return "pass"
    low = ans.lower()
    if any(r in low for r in REFUSE):
        return "refuse"
    return "wrong"


def batch(tag):
    res = []
    for i, it in enumerate(items(), 1):
        ans = ask_run(it)
        v = grade(ans, it["answer"])
        if v == "pass":
            VOCAB.update(re.findall(r"[a-z]+", (it["answer"] + " " + " ".join(it["context"])).lower()))
        res.append((i, it["answer"], ans, v, layer_of(ans, v)))
    np = sum(1 for r in res if r[3] == "pass")
    nr = sum(1 for r in res if r[3] == "refuse")
    nw = sum(1 for r in res if r[3] == "wrong")
    lang = sum(1 for r in res if r[4] == "language")
    thought = sum(1 for r in res if r[4] == "thought")
    print("[benchbabi] %s：pass %d / refuse %d / wrong %d（共 %d）" % (tag, np, nr, nw, len(res)))
    print("[benchbabi] 分层：语言层 %d / 思考层 %d（非 pass 合计 %d）" % (lang, thought, nr + nw))
    return res, np, nr, nw


def contamination(qs):
    exact, hit = 0, set()
    skip = {os.path.abspath(DATA)}
    for base, _, files in os.walk(ROOT):
        if ".git" in base or "_t" in base.split(os.sep):
            continue
        for fn in files:
            if not fn.endswith((".h", ".c", ".md", ".txt", ".py", ".sh", ".jsonl")):
                continue
            fp = os.path.join(base, fn)
            if os.path.abspath(fp) in skip:
                continue
            try:
                if os.path.getsize(fp) > 2_000_000:
                    continue
                txt = re.sub(r"\s+", " ", open(fp, encoding="utf-8", errors="replace").read().lower())
            except OSError:
                continue
            for q in qs:
                if q in txt:
                    exact += 1
                    hit.add(os.path.relpath(fp, ROOT))
    scope = []
    for rel in ("patterns.txt", "relations.txt", "docs", "tools"):
        p = os.path.join(ROOT, rel)
        if os.path.isdir(p):
            for base, _, files in os.walk(p):
                scope.extend(os.path.join(base, f) for f in files
                             if f.endswith((".md", ".txt", ".py", ".h", ".c")))
        elif os.path.isfile(p):
            scope.append(p)
    blob = ""
    for fp in scope:
        try:
            if os.path.getsize(fp) < 2_000_000:
                blob += " " + open(fp, encoding="utf-8", errors="replace").read().lower()
        except OSError:
            pass
    blob = re.sub(r"\s+", " ", blob)
    gram = sum(1 for q in qs if len(q.split()) >= 5 and " ".join(q.split()[:5]) in blob)
    return exact, sorted(hit), gram


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-ablate", action="store_true")
    a = ap.parse_args()
    its = items()
    qs = [re.sub(r"\s+", " ", it["question"].lower()).strip() for it in its]
    fresh()
    set_policy("adapter_en=1")
    res, np, nr, nw = batch("bAbI qa1 子集 20 题（前 4 story × 5 问）")
    tsv = os.path.join(ROOT, "_t", "benchbabi.tsv")
    with open(tsv, "w", encoding="utf-8") as f:
        for i, want, ans, v, layer in res:
            f.write("%d\t%s\t%s\t%s\t%s\n" % (i, want, v, ans.replace("\t", " "), layer))
    print("[benchbabi] TSV：%s" % os.path.relpath(tsv, ROOT))
    if not a.no_ablate:
        set_policy("adapter_en=0")
        _, ap, _, _ = batch("消融 adapter_en=0")
        print("[benchbabi] 消融变化：pass %d → %d（应不增）" % (np, ap))
        set_policy("adapter_en=1")
    exact, hit, gram = contamination(qs)
    print("[benchbabi] 污染：问题逐字命中 %d 处 %s；5-gram 命中 %d 题（patterns/relations/docs/tools）" %
          (exact, ("(" + ",".join(hit) + ")") if hit else "", gram))
    print("[benchbabi] 注意：bAbI 子集是**官方任务格式**；pass 低是如实结果，不调题、不改判分。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
