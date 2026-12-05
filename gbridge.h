/* gbridge.h — v0.10 迁移第一刀：生产问答的并行“统一图”路径
 *
 * 只接管**直接关系边**的 S R O 问句：
 *   语言层只做一次 rel_parse（边界），随后查 A→B 的普通边；
 *   证明步写进 GProof；命中则返回结构化答复，未命中返回 NULL 交回旧推理。
 * `AIP_GBRIDGE=1` 开启；默认关，保证旧行为逐字不变。
 *
 * 这不是“核内无语言”的终点：rel_parse 仍是语言入口；下一步再把解析移进适配器。
 */
#ifndef AIP_GBRIDGE_H
#define AIP_GBRIDGE_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "rel.h"
#include "proof.h"

static int g_gb_checked = 0;
static int g_gb_mismatch = 0;
static char g_gb_last[512] = "";

/* 0=关（默认），1=接管直接边，2=只对拍不接管。默认关：默认切换需全量 IR 对拍。 */
static inline int gbridge_mode(void) {
    const char *e = getenv("AIP_GBRIDGE");
    if (!e || !*e || strcmp(e, "0") == 0) return 0;
    if (strcmp(e, "verify") == 0) return 2;
    return 1;
}
static inline int gbridge_enabled(void) { return gbridge_mode() == 1; }

static inline void gbridge_record(const char *bridge, const char *legacy) {
    g_gb_checked++;
    if (!bridge || !legacy || strcmp(bridge, legacy) != 0) {
        g_gb_mismatch++;
        snprintf(g_gb_last, sizeof g_gb_last, "bridge=%s | legacy=%s",
                 bridge ? bridge : "(null)", legacy ? legacy : "(null)");
    }
}

/* 直接边：A --[rid]--> B；返回 1 命中，*neg 为边极性。 */
static inline int gbridge_direct(AI *ai, Token *A, RelId rid, Token *B, int *neg) {
    if (!ai || !A || !B || !rid) return 0;
    for (size_t i = 0; i < A->count; ++i) {
        const AssocEntry *e = &token_assocs_ro(A)[i];
        if (!e->main || e->main != B) continue;
        int n = 0;
        if (rel_edge_is(e, rid, &n)) { if (neg) *neg = n; return 1; }
    }
    return 0;
}

/* 只处理 S R O 问句；命中直接边才返回，否则 NULL（旧路径继续）。 */
static inline char *gbridge_probe(AI *ai, char *const *words, size_t n, float *out_conf) {
    if (!ai || !words || n < 4 || n > 7) return NULL;
    const char *aw = NULL, *bw = NULL, *rw = NULL;
    RelId rid = 0; int is_q = 0, is_neg = 0; char jbuf[64];
    int okp = rel_parse(ai, words, n, jbuf, sizeof jbuf, &aw, &rid, &is_neg, &bw, &is_q, &rw, 0);
    if (getenv("GBDEBUG")) fprintf(stderr, "[gbdbg] parse=%d is_q=%d aw=%s bw=%s rid=%u n=%zu\n", okp, is_q, aw?aw:"-", bw?bw:"-", (unsigned)rid, n);
    if (!okp) return NULL;
    if (!is_q || !aw || !bw || !rid) return NULL;
    Token *A = pool_find(ai->pool, aw);
    Token *B = pool_find(ai->pool, bw);
    if (getenv("GBDEBUG")) fprintf(stderr, "[gbdbg] A=%p B=%p\n", (void*)A, (void*)B);
    if (!A || !B) return NULL;
    int eneg = 0;
    int hit = gbridge_direct(ai, A, rid, B, &eneg);
    if (getenv("GBDEBUG")) fprintf(stderr, "[gbdbg] hit=%d eneg=%d\n", hit, eneg);
    if (!hit) return NULL;

    GProof p; memset(&p, 0, sizeof p);
    snprintf(p.goal, sizeof p.goal, "%s %s %s", aw, rel_name_of(ai, rid), bw);
    char step[PROOF_TEXT_MAX];
    snprintf(step, sizeof step, "%s --[%s%s]--> %s", aw,
             eneg ? "不 " : "", rel_name_of(ai, rid), bw);
    proof_add_step(&p, step);
    p.status = GPROOF_PROVED;

    int agree = (eneg == (is_neg ? 1 : 0));
    const char *ans = agree ? "对" : "不 对";
    size_t cap = strlen(ans) + 128;
    char *out = (char *)malloc(cap);
    if (!out) return NULL;
    snprintf(out, cap, "%s ， %s", ans, step);
    if (out_conf) *out_conf = 0.90f;
    return out;
}

/* IR 原子版：语言解析已在 ir 边界完成；这里只做图查边 + 证明步。 */
static inline char *gbridge_ir_at(struct AI *ai, const char *a, unsigned rid_u, int neg, const char *b) {
    RelId rid = (RelId)rid_u;
    if (!ai || !a || !b || !rid) return NULL;
    Token *A = pool_find(ai->pool, a);
    Token *B = pool_find(ai->pool, b);
    if (!A || !B) return NULL;
    int dpos = 0, dneg = 0;
    int pos = rel_direct_as(A, rid, B, &dpos);
    int negedge = rel_direct_neg_as(A, rid, B, &dneg);
    /* 与 IR 旧直答同一门：只有**观测/学习到的直接边**才直答；
     * 派生缓存/猜测交回 rel_solve，避免把传递链压成单跳。 */
    if (pos && dpos != 0) return NULL;
    if (negedge && dneg != 0) return NULL;
    if (pos && negedge) return NULL;   /* 正反都在：交回旧推理报矛盾 */
    if (!pos && !negedge) return NULL;
    int fact_neg = 0, derived = 0;
    if (neg) {
        if (negedge) { fact_neg = 1; derived = dneg; }
        else { fact_neg = 0; derived = dpos; }   /* 问否定、但肯定边在 => 不对 */
    } else {
        if (pos) { fact_neg = 0; derived = dpos; }
        else { fact_neg = 1; derived = dneg; }   /* 问肯定、但否定边在 => 不对 */
    }
    const char *mark = derived == 1 ? "·记" : derived == 2 ? "·猜" : "";
    /* 与旧直答对齐：问肯定、只有否定边时，独占关系补 `·独占`。 */
    const char *excl = "";
    if (!neg && fact_neg && rel_is_excl(ai, rid)) {
        uint16_t bit = (uint16_t)(1u << (rid - 1));
        int other = 0;
        for (size_t ei = 0; ei < A->count; ++ei) {
            const AssocEntry *e = &token_assocs_ro(A)[ei];
            if (e->main && e->main != B && !e->nrel && (e->rel & bit)) { other = 1; break; }
        }
        if (other) excl = "·独占";
    }
    const char *rel = rel_name_of(ai, rid);
    if (!rel) rel = "?";
    char label[96];
    snprintf(label, sizeof label, "%s%s%s%s", fact_neg ? "不 " : "", rel, mark, excl);
    char step[PROOF_TEXT_MAX];
    snprintf(step, sizeof step, "%s -[%s]-> %s", a, label, b);
    GProof p; memset(&p, 0, sizeof p);
    snprintf(p.goal, sizeof p.goal, "%s %s %s", a, rel, b);
    proof_add_step(&p, step);
    p.status = GPROOF_PROVED;
    int agree = (fact_neg == (neg ? 1 : 0));
    const char *ans = agree ? "对" : "不 对";
    size_t cap = strlen(ans) + strlen(step) + 8;
    char *out = (char *)malloc(cap);
    if (!out) return NULL;
    snprintf(out, cap, "%s ， %s", ans, step);
    return out;
}

static inline char *gbridge_ir_answer(struct AI *ai, const char *a, unsigned rid, int neg, const char *b) {
    if (gbridge_mode() != 1) return NULL;
    return gbridge_ir_at(ai, a, rid, neg, b);
}

static inline char *gbridge_answer(AI *ai, char *const *words, size_t n, float *out_conf) {
    if (gbridge_mode() != 1) return NULL;
    return gbridge_probe(ai, words, n, out_conf);
}

static inline void gbridge_cmd(const char *arg) {
    if (!arg || strcmp(arg, "stats") == 0) {
        printf("[gbridge] mode=%d checked=%d mismatch=%d\n", gbridge_mode(), g_gb_checked, g_gb_mismatch);
        if (g_gb_last[0]) printf("[gbridge] last=%s\n", g_gb_last);
        return;
    }
    if (strcmp(arg, "reset") == 0) {
        g_gb_checked = g_gb_mismatch = 0; g_gb_last[0] = 0;
        printf("[gbridge] reset\n"); return;
    }
    printf("[gbridge] 用法：stats|reset（AIP_GBRIDGE=1 接管 / verify 只对拍）\n");
}

#endif
