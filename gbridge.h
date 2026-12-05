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

static inline int gbridge_enabled(void) {
    const char *e = getenv("AIP_GBRIDGE");
    return e && *e && strcmp(e, "0") != 0;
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
static inline char *gbridge_answer(AI *ai, char *const *words, size_t n, float *out_conf) {
    if (!gbridge_enabled() || !ai || !words || n < 4 || n > 7) return NULL;
    const char *aw = NULL, *bw = NULL, *rw = NULL;
    RelId rid = 0; int is_q = 0, is_neg = 0; char jbuf[64];
    if (!rel_parse(ai, words, n, jbuf, sizeof jbuf, &aw, &rid, &is_neg, &bw, &is_q, &rw, 0))
        return NULL;
    if (!is_q || !aw || !bw || !rid) return NULL;
    Token *A = pool_find(ai->pool, aw);
    Token *B = pool_find(ai->pool, bw);
    if (!A || !B) return NULL;
    int eneg = 0;
    if (!gbridge_direct(ai, A, rid, B, &eneg)) return NULL;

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

#endif
