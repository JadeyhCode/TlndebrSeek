/* bytes.h — v0.09e 第二刀：**字节图 + MDL 合并候选（只读）**
 *
 * 从词形名字统计相邻字节二元组（字节图的一阶边），用“频次 × 可省字节”作为
 * MDL 增益的粗粒度代理；只输出候选，不执行合并、不改词形/存档。
 * 确定性：按 (增益降序, 字节对升序) 排序；`AIP_NOMERGE=1` 消融。
 * 真合并/merge 日志回放留给 e 第三刀。
 */
#ifndef BYTES_H
#define BYTES_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#include <sys/stat.h>

#define BYTES_PAIR_MAX 65536
typedef struct { uint8_t a, b; uint32_t count; uint32_t gain; } ByteCand;

static uint32_t g_bigram[BYTES_PAIR_MAX];

static inline void bytes_scan(TokenPool *p) {
    if (!p) return;
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (!t || !t->name || t->name[0] == '[') continue;
        const unsigned char *s = (const unsigned char *)t->name;
        for (size_t k = 0; s[k] && s[k + 1]; ++k)
            g_bigram[(unsigned)s[k] * 256u + s[k + 1]]++;
    }
}

static inline int bytes_enabled(void) {
    const char *off = getenv("AIP_NOMERGE");
    return !(off && off[0]);
}

static inline int bytes_cand_cmp(const void *x, const void *y) {
    const ByteCand *a = (const ByteCand *)x, *b = (const ByteCand *)y;
    if (a->gain != b->gain) return a->gain > b->gain ? -1 : 1;
    if (a->a != b->a) return a->a < b->a ? -1 : 1;
    if (a->b != b->b) return a->b < b->b ? -1 : 1;
    return 0;
}

static inline size_t bytes_candidates(size_t maxn) {
    long minf = aip_policy_int("merge_min_freq", 32);
    size_t n = 0;
    ByteCand *out = (ByteCand *)calloc(BYTES_PAIR_MAX, sizeof *out);
    if (!out) return 0;
    for (uint32_t k = 0; k < BYTES_PAIR_MAX; ++k) {
        if (!g_bigram[k] || g_bigram[k] < (uint32_t)minf) continue;
        out[n].a = (uint8_t)(k >> 8);
        out[n].b = (uint8_t)(k & 0xFF);
        out[n].count = g_bigram[k];
        out[n].gain = g_bigram[k];   /* 合并后每出现一次省 1 字节 */
        n++;
    }
    qsort(out, n, sizeof *out, bytes_cand_cmp);
    if (maxn && n > maxn) n = maxn;
    printf("[字节] 合并候选（MDL 粗代理；阈值 merge_min_freq=%ld，只读不执行）：\n", minf);
    for (size_t i = 0; i < n; ++i) {
        printf("  %zu. 0x%02x 0x%02x 频次=%u 增益=%u\n",
               i + 1, out[i].a, out[i].b, out[i].count, out[i].gain);
    }
    if (!n) printf("  （没有达到阈值的字节对）\n");
    free(out);
    return n;
}

/* §10.3 受控合并：只落普通标记 `[合:<a><b>]` + `_t/merge.tsv` 日志；不改词形。 */
static inline int merge_apply(TokenPool *p, const char *ha, const char *hb, const char *why) {
    if (!p || !bytes_enabled()) return 0;
    char *e1 = NULL, *e2 = NULL;
    long a = strtol(ha, &e1, 16), b = strtol(hb, &e2, 16);
    if (!e1 || *e1 || !e2 || *e2 || a < 0 || a > 255 || b < 0 || b > 255) return -1;
    char nm[40];
    snprintf(nm, sizeof nm, "[合:%02x%02x]", (unsigned)a, (unsigned)b);
    char cn[40];
    snprintf(cn, sizeof cn, "[合:!%02x%02x]", (unsigned)a, (unsigned)b);
    if (pool_find(p, cn)) {
        printf("[合并] %s %s 已被撤销（有撤销标记），跳过\n", ha, hb);
        return 1;
    }
    int existed = pool_find(p, nm) != NULL;
    Token *t = pool_token_intern(p, nm);
    if (!t) return 0;
    t->birth_tick = 0; t->last_touch_tick = 0;
    if (!existed) {
        mkdir("_t", 0755);
        FILE *f = fopen("_t/merge.tsv", "ab");
        if (f) {
            fprintf(f, "%ld\t%02x%02x\t1\t%s\n", (long)time(NULL),
                    (unsigned)a, (unsigned)b, (why && *why) ? why : "-");
            fclose(f);
        }
    }
    printf("[合并] %s %s ⇒ %s（%s）\n", ha, hb, nm, existed ? "已存在，幂等" : "新落标记");
    return 1;
}

static inline int merge_undo(TokenPool *p, const char *ha, const char *hb) {
    if (!p || !bytes_enabled()) return 0;
    char *e1 = NULL, *e2 = NULL;
    long a = strtol(ha, &e1, 16), b = strtol(hb, &e2, 16);
    if (!e1 || *e1 || !e2 || *e2 || a < 0 || a > 255 || b < 0 || b > 255) return -1;
    char nm[40];
    snprintf(nm, sizeof nm, "[合:!%02x%02x]", (unsigned)a, (unsigned)b);
    Token *t = pool_token_intern(p, nm);
    if (!t) return 0;
    t->birth_tick = 0; t->last_touch_tick = 0;
    mkdir("_t", 0755);
    FILE *f = fopen("_t/merge.tsv", "ab");
    if (f) { fprintf(f, "%ld\tundo %02x%02x\t0\t-\n", (long)time(NULL),
                      (unsigned)a, (unsigned)b); fclose(f); }
    printf("[合并] 撤销 %s %s ⇒ %s\n", ha, hb, nm);
    return 1;
}

static inline void merge_batch_apply(TokenPool *p, int want) {
    if (!p) return;
    memset(g_bigram, 0, sizeof g_bigram);
    bytes_scan(p);
    long minf = aip_policy_int("merge_min_freq", 32);
    long budget = aip_policy_int("merge_batch_max", 8);
    if (budget < 0) budget = 0;
    if (want <= 0) want = (int)budget;
    if (want > budget) want = (int)budget;
    ByteCand *c = (ByteCand *)calloc(BYTES_PAIR_MAX, sizeof *c);
    if (!c) return;
    size_t n = 0;
    for (uint32_t k = 0; k < BYTES_PAIR_MAX; ++k) {
        if (!g_bigram[k] || g_bigram[k] < (uint32_t)minf) continue;
        c[n].a = (uint8_t)(k >> 8); c[n].b = (uint8_t)(k & 0xFF);
        c[n].count = g_bigram[k]; c[n].gain = g_bigram[k]; n++;
    }
    qsort(c, n, sizeof *c, bytes_cand_cmp);
    if ((size_t)want < n) n = (size_t)want;
    long gmax = aip_policy_int("merge_batch_gain_max", 0);
    uint32_t cum = 0;
    size_t take = 0;
    for (size_t i = 0; i < n; ++i) {
        if (gmax > 0 && cum + c[i].gain > (uint32_t)gmax) break;
        cum += c[i].gain; take++;
    }
    n = take;
    printf("[合并] 批量执行 %zu 条（预算 %ld 条 / 增益上限 %ld）：\n", n, budget, gmax);
    for (size_t i = 0; i < n; ++i) {
        char ha[8], hb[8];
        snprintf(ha, sizeof ha, "%02x", c[i].a);
        snprintf(hb, sizeof hb, "%02x", c[i].b);
        merge_apply(p, ha, hb, "批量计划");
    }
    free(c);
}

static inline int merge_is_canceled(TokenPool *p, uint8_t a, uint8_t b) {
    char cn[40];
    snprintf(cn, sizeof cn, "[合:!%02x%02x]", a, b);
    return p && pool_find(p, cn) != NULL;
}

static inline void merge_stats(TokenPool *p) {
    if (!p) return;
    memset(g_bigram, 0, sizeof g_bigram);
    bytes_scan(p);
    size_t total = 0, cancel = 0, active = 0, logn = 0;
    uint32_t gain = 0;
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (!t || !t->name || strncmp(t->name, "[合:", 5) != 0) continue;
        const char *body = t->name + 5;
        if (*body == '!') { cancel++; continue; }
        total++;
        unsigned a = 0, b = 0;
        if (sscanf(body, "%2x%2x", &a, &b) != 2) continue;
        if (merge_is_canceled(p, (uint8_t)a, (uint8_t)b)) continue;
        active++;
        gain += g_bigram[(uint32_t)(a * 256 + b)];
    }
    FILE *f = fopen("_t/merge.tsv", "rb");
    if (f) { char line[256]; while (fgets(line, sizeof line, f)) logn++; fclose(f); }
    printf("[合并统计] 合并标记=%zu 撤销=%zu 生效=%zu ｜ 折叠增益≈%u 字节 ｜ 日志行=%zu\n",
           total, cancel, active, gain, logn);
    printf("           预算：条数=%ld 增益上限=%ld（policy 可调）\n",
           aip_policy_int("merge_batch_max", 8), aip_policy_int("merge_batch_gain_max", 0));
}

static inline void merge_log(void) {
    FILE *f = fopen("_t/merge.tsv", "rb");
    if (!f) { printf("[合并] 还没有日志\n"); return; }
    char line[256];
    size_t n = 0;
    printf("[合并] 日志（_t/merge.tsv）：\n");
    while (fgets(line, sizeof line, f) && n < 10) {
        printf("  %s", line);
        n++;
    }
    fclose(f);
}

static inline void merge_replay(TokenPool *p) {
    if (!p) return;
    size_t n = 0;
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (!t || !t->name || strncmp(t->name, "[合:", 5) != 0) continue;
        const char *body = t->name + 5;
        if (*body == '!') continue;
        unsigned a = 0, b = 0;
        if (sscanf(body, "%2x%2x", &a, &b) == 2 && merge_is_canceled(p, (uint8_t)a, (uint8_t)b))
            continue;
        n++;
    }
    printf("[合并] 回放：图里 %zu 条合并标记（装载/重跑幂等）\n", n);
}

/* §10.5 批量合并计划（只读）：确定性排序 + 每轮预算，不落标记/日志。 */
static inline void merge_batch(TokenPool *p, int want) {
    if (!p) return;
    memset(g_bigram, 0, sizeof g_bigram);
    bytes_scan(p);
    long minf = aip_policy_int("merge_min_freq", 32);
    long budget = aip_policy_int("merge_batch_max", 8);
    if (budget < 0) budget = 0;
    if (want <= 0) want = (int)budget;
    if (want > budget) {
        printf("[合并] 批量计划：请求 %d 超过预算 merge_batch_max=%ld ⇒ 截到 %ld\n",
               want, budget, budget);
        want = (int)budget;
    }
    ByteCand *c = (ByteCand *)calloc(BYTES_PAIR_MAX, sizeof *c);
    if (!c) return;
    size_t n = 0;
    for (uint32_t k = 0; k < BYTES_PAIR_MAX; ++k) {
        if (!g_bigram[k] || g_bigram[k] < (uint32_t)minf) continue;
        c[n].a = (uint8_t)(k >> 8); c[n].b = (uint8_t)(k & 0xFF);
        c[n].count = g_bigram[k]; c[n].gain = g_bigram[k]; n++;
    }
    qsort(c, n, sizeof *c, bytes_cand_cmp);
    if ((size_t)want < n) n = (size_t)want;
    long gmax = aip_policy_int("merge_batch_gain_max", 0);
    uint32_t cum = 0;
    size_t take = 0;
    for (size_t i = 0; i < n; ++i) {
        if (gmax > 0 && cum + c[i].gain > (uint32_t)gmax) break;
        cum += c[i].gain;
        take++;
    }
    printf("[合并] 批量计划（只读，不执行；预算 %ld 条 / 增益上限 %ld，阈值 %ld）：\n",
           budget, gmax, minf);
    uint32_t run = 0;
    for (size_t i = 0; i < take; ++i) {
        run += c[i].gain;
        printf("  %zu. %02x%02x 增益=%u 累计=%u\n", i + 1, c[i].a, c[i].b, c[i].gain, run);
    }
    if (!take) printf("  （没有达到阈值的候选）\n");
    if (take < n) printf("  增益上限截断：%zu → %zu 条\n", n, take);
    printf("  计划合并 %zu 条，预计增益 %u 字节；执行留给 ::merge apply / 后续批量执行轮\n", take, cum);
    free(c);
}

static inline void merge_cmd(TokenPool *p, const char *arg) {
    if (!p) return;
    if (!bytes_enabled()) { printf("[合并] 关（AIP_NOMERGE=1）\n"); return; }
    if (!arg || !arg[0]) { printf("[合并] 用法：::merge apply <hh> <hh> [理由] | log | replay\n"); return; }
    if (!strcmp(arg, "log")) { merge_log(); return; }
    if (!strcmp(arg, "stats")) { merge_stats(p); return; }
    if (!strncmp(arg, "batch", 5) && (arg[5] == 0 || arg[5] == ' ')) {
        const char *rest = arg + 5;
        int apply = strstr(rest, "--apply") != NULL;
        int want = 0;
        if (*rest == ' ') {
            char tmp[64];
            snprintf(tmp, sizeof tmp, "%s", rest + 1);
            char *sp = strstr(tmp, "--apply");
            if (sp) *sp = 0;
            want = atoi(tmp);
        }
        if (apply) merge_batch_apply(p, want);
        else merge_batch(p, want);
        return;
    }
    if (!strncmp(arg, "undo ", 5)) {
        char ha[8] = {0}, hb[8] = {0};
        if (sscanf(arg + 5, "%7s %7s", ha, hb) != 2) {
            printf("[合并] 用法：::merge undo <hh> <hh>\n");
            return;
        }
        if (merge_undo(p, ha, hb) == 0) printf("[合并] 没撤销（消融或分配失败）\n");
        return;
    }
    if (!strcmp(arg, "replay")) { merge_replay(p); return; }
    if (strncmp(arg, "apply ", 6) == 0) {
        char ha[8] = {0}, hb[8] = {0}, why[128] = {0};
        int n = sscanf(arg + 6, "%7s %7s %127[^\n]", ha, hb, why);
        if (n < 2) { printf("[合并] 用法：::merge apply <hh> <hh> [理由]\n"); return; }
        int r = merge_apply(p, ha, hb, n >= 3 ? why : "-");
        if (r == 0) printf("[合并] 没落成（消融或分配失败）\n");
        return;
    }
    printf("[合并] 用法：::merge apply <hh> <hh> [理由] | log | replay\n");
}

static inline void bytes_cmd(TokenPool *p, const char *arg) {
    if (!p) return;
    if (!bytes_enabled()) { printf("[字节] 关（AIP_NOMERGE=1；字节图不扫描，语义不变）\n"); return; }
    memset(g_bigram, 0, sizeof g_bigram);
    bytes_scan(p);
    size_t nodes = 0, edges = 0;
    for (uint32_t k = 0; k < BYTES_PAIR_MAX; ++k) if (g_bigram[k]) { edges++; }
    uint8_t seen[256]; memset(seen, 0, sizeof seen);
    for (uint32_t k = 0; k < BYTES_PAIR_MAX; ++k) if (g_bigram[k]) {
        if (!seen[k >> 8]) { seen[k >> 8] = 1; nodes++; }
        if (!seen[k & 0xFF]) { seen[k & 0xFF] = 1; nodes++; }
    }
    if (arg && !strcmp(arg, "candidates")) { (void)bytes_candidates(12); return; }
    printf("[字节] 字节图：节点=%zu 边=%zu（相邻字节二元组；只读派生）\n", nodes, edges);
    printf("        ::bytes candidates 看 MDL 合并候选（不执行）\n");
}

#endif /* BYTES_H */
