/* rw.h — v0.10a 第三刀：通用行为重写（线性、只读，不改旧行为）
 *
 * Behavior = lhs → rhs + cost：
 *   lhs 可含 `?x` 变量与 `_` 通配；
 *   rhs 只允许字面词与 lhs 已绑定的 `?x`（未绑定/通配 => 失败）。
 * 例：`?x 喜欢 ?y => ?y 被 ?x 喜欢`
 *     `猫 喜欢 鱼 => 鱼 被 猫 喜欢`
 *
 * 只做单句重写；可逆/条件/代价预算留给 proof/search 刀。
 * `AIP_NORW=1` 消融。
 */
#ifndef AIP_RW_H
#define AIP_RW_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "pat.h"

#define RW_OUT_MAX 512

typedef enum { RW_OK = 0, RW_NO_MATCH, RW_UNBOUND, RW_BAD_PAT } RwStatus;

typedef struct {
    RwStatus status;
    int      cost;
    char     out[RW_OUT_MAX];
} RwResult;

static inline int rw_enabled(void) {
    const char *e = getenv("AIP_NORW");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline int rw_has_wild(const Pat *p) {
    for (int i = 0; i < p->n; ++i) if (p->items[i].kind == PAT_WILD) return 1;
    return 0;
}

/* 用 lhs 的绑定展开 rhs。 */
static inline int rw_expand(const Pat *rhs, const PatBind *b, char *out, size_t cap) {
    if (!rhs || rhs->n <= 0 || !out || cap == 0) return 0;
    out[0] = 0;
    size_t used = 0;
    for (int i = 0; i < rhs->n; ++i) {
        const PatItem *it = &rhs->items[i];
        const char *w = NULL;
        if (it->kind == PAT_LIT) w = it->text;
        else if (it->kind == PAT_VAR) w = pat_bind_get(b, it->text);
        else return 0;                     /* rhs 不允许通配 */
        if (!w) return 0;                  /* 未绑定变量 */
        size_t n = strlen(w);
        if (used + (i ? 1 : 0) + n + 1 > cap) return 0;
        if (i) out[used++] = ' ';
        memcpy(out + used, w, n); used += n;
    }
    out[used] = 0;
    return 1;
}

static inline RwResult rw_apply(const char *lhs_text, const char *rhs_text,
                                const char *sentence, int cost) {
    RwResult r; memset(&r, 0, sizeof r);
    r.status = RW_NO_MATCH;
    r.cost = cost < 0 ? 0 : cost;
    Pat lhs, rhs;
    if (pat_parse(lhs_text, &lhs) <= 0 || pat_parse(rhs_text, &rhs) <= 0) {
        r.status = RW_BAD_PAT; return r;
    }
    if (rw_has_wild(&rhs)) { r.status = RW_BAD_PAT; return r; }
    PatBind b; memset(&b, 0, sizeof b);
    if (!pat_match(&lhs, sentence, &b)) return r;
    if (!rw_expand(&rhs, &b, r.out, sizeof r.out)) { r.status = RW_UNBOUND; return r; }
    r.status = RW_OK;
    return r;
}

static const char *rw_status_name(RwStatus s) {
    switch (s) {
    case RW_OK: return "ok";
    case RW_NO_MATCH: return "no_match";
    case RW_UNBOUND: return "unbound";
    case RW_BAD_PAT: return "bad_pat";
    default: return "?";
    }
}

static inline void rw_cmd(const char *arg) {
    if (!rw_enabled()) { printf("[grw] 关（AIP_NORW=1）\n"); return; }
    if (!arg || strncmp(arg, "apply ", 6) != 0) {
        printf("[grw] 用法：::grw apply <lhs> => <rhs> = <句子> [cost]\n");
        return;
    }
    const char *p = arg + 6;
    char work[512]; snprintf(work, sizeof work, "%s", p);
    int cost = 1;
    char *costp = strstr(work, " cost=");
    if (costp) { *costp = 0; cost = atoi(costp + 6); }
    char *eq = strstr(work, " = ");
    if (!eq) { printf("[grw] 缺 `= <句子>`\n"); return; }
    *eq = 0;
    char *arrow = strstr(work, "=>");
    if (!arrow) { printf("[grw] 缺 `=> <rhs>`\n"); return; }
    *arrow = 0;
    char *lhs = work;
    char *rhs = arrow + 2;
    char *sentence = eq + 3;
    while (*lhs == ' ') lhs++;
    while (*rhs == ' ') rhs++;
    while (*sentence == ' ') sentence++;
    size_t ln = strlen(lhs); while (ln > 0 && (lhs[ln-1] == ' ' || lhs[ln-1] == '\t')) lhs[--ln] = 0;
    size_t rn = strlen(rhs); while (rn > 0 && (rhs[rn-1] == ' ' || rhs[rn-1] == '\t')) rhs[--rn] = 0;
    size_t sn = strlen(sentence); while (sn > 0 && (sentence[sn-1] == ' ' || sentence[sn-1] == '\t')) sentence[--sn] = 0;
    RwResult r = rw_apply(lhs, rhs, sentence, cost);
    if (r.status == RW_OK) printf("[grw] match=1 out=%s cost=%d\n", r.out, r.cost);
    else printf("[grw] match=0 reason=%s\n", rw_status_name(r.status));
}

#endif
