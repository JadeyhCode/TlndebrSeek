/* dim.h — v0.09g 第三刀：**时间/比较维度只读表示**
 *
 * `[时:点|段]` + `[时值:<值>]`；`[比:大于|小于|等于]` + `[比左:<a>]`、`[比右:<b>]`。
 * 只登记维度结构，不做时间推理/比较求值/生成；`AIP_NODIM=1` 消融。
 */
#ifndef DIM_H
#define DIM_H

#include "token.h"

static inline int dim_enabled(void) {
    const char *off = getenv("AIP_NODIM");
    return !(off && off[0]);
}

static inline void dim_link(TokenPool *p, Token *from, const char *marker) {
    if (!p || !from || !marker) return;
    Token *to = pool_token_intern(p, marker);
    if (!to) return;
    to->birth_tick = 0; to->last_touch_tick = 0;
    int dup = 0;
    for (size_t i = 0; i < from->count; ++i) if (token_assocs_ro(from)[i].main == to) dup = 1;
    if (!dup && token_add_assoc_ex(from, to, NULL) == 0) {
        AssocEntry *e = &token_assocs(from)[from->count - 1];
        e->role = ASSOC_ROLE_NONE; e->hits = 1;
        e->birth_tick = 0; e->last_touch_tick = 0; e->n_tset = 0;
    }
}

static inline void dim_time_set(TokenPool *p, const char *kind, const char *val) {
    if (!p || !dim_enabled() || !kind || !val) return;
    if (strcmp(kind, "点") && strcmp(kind, "段")) return;
    char nm[64];
    snprintf(nm, sizeof nm, "[时:%.20s]", kind);
    Token *tn = pool_token_intern(p, nm);
    if (!tn) return;
    tn->birth_tick = 0; tn->last_touch_tick = 0; tn->next_seq = 0;
    char vm[128];
    snprintf(vm, sizeof vm, "[时值:%.80s]", val);
    dim_link(p, tn, vm);
    printf("[维度] 时间 %s = %s（普通标记/边，不推理）\n", kind, val);
}

static inline void dim_cmp_set(TokenPool *p, const char *op, const char *a, const char *b) {
    if (!p || !dim_enabled() || !op || !a || !b) return;
    if (strcmp(op, "大于") && strcmp(op, "小于") && strcmp(op, "等于")) return;
    char nm[64];
    snprintf(nm, sizeof nm, "[比:%.20s]", op);
    Token *cn = pool_token_intern(p, nm);
    if (!cn) return;
    cn->birth_tick = 0; cn->last_touch_tick = 0; cn->next_seq = 0;
    char lm[128], rm[128];
    snprintf(lm, sizeof lm, "[比左:%.80s]", a);
    snprintf(rm, sizeof rm, "[比右:%.80s]", b);
    dim_link(p, cn, lm);
    dim_link(p, cn, rm);
    printf("[维度] 比较 %s: %s / %s（普通标记/边，不推理）\n", op, a, b);
}

static inline void dim_show(TokenPool *p, const char *kind, const char *val) {
    char nm[64];
    snprintf(nm, sizeof nm, "[%s:%.20s]", kind, val);
    Token *t = pool_find(p, nm);
    if (!t) { printf("[维度] 没有「%s %s」\n", kind, val); return; }
    printf("[维度] %s %s：", kind, val);
    int any = 0;
    for (size_t i = 0; i < t->count; ++i) {
        const AssocEntry *e = &token_assocs_ro(t)[i];
        if (!e->main || !e->main->name) continue;
        if (strncmp(e->main->name, "[时值:", 8) && strncmp(e->main->name, "[比左:", 8) &&
            strncmp(e->main->name, "[比右:", 8)) continue;
        const char *b = strchr(e->main->name, ':');
        if (!b) continue;
        b++;
        size_t bl = strlen(b);
        if (bl && b[bl - 1] == ']') bl--;
        printf("%s%.*s", any ? " " : "", (int)bl, b);
        any = 1;
    }
    if (!any) printf("-");
    printf("\n");
}

static inline void dim_cmd(TokenPool *p, const char *arg) {
    if (!p) return;
    if (!dim_enabled()) { printf("[维度] 关（AIP_NODIM=1）\n"); return; }
    if (!arg || !arg[0] || !strcmp(arg, "stats")) {
        size_t tn = 0, cn = 0;
        for (size_t i = 0; i < p->count; ++i) {
            Token *t = p->tokens[i];
            if (!t || !t->name) continue;
            if (!strncmp(t->name, "[时:", 5)) tn++;
            else if (!strncmp(t->name, "[比:", 5)) cn++;
        }
        printf("[维度] 时间标记=%zu 比较标记=%zu（只读表示，不推理/不生成）\n", tn, cn);
        return;
    }
    if (strncmp(arg, "time ", 5) == 0) {
        char k[16] = {0}, v[96] = {0};
        if (sscanf(arg + 5, "%15s %95s", k, v) != 2 || (strcmp(k, "点") && strcmp(k, "段"))) {
            printf("[维度] 用法：::dim time <点|段> <值>\n");
            return;
        }
        dim_time_set(p, k, v);
        return;
    }
    if (strncmp(arg, "cmp ", 4) == 0) {
        char op[16] = {0}, a[96] = {0}, b[96] = {0};
        if (sscanf(arg + 4, "%15s %95s %95s", op, a, b) != 3 ||
            (strcmp(op, "大于") && strcmp(op, "小于") && strcmp(op, "等于"))) {
            printf("[维度] 用法：::dim cmp <大于|小于|等于> <左> <右>\n");
            return;
        }
        dim_cmp_set(p, op, a, b);
        return;
    }
    if (!strncmp(arg, "时 ", 3) || !strncmp(arg, "比 ", 3)) {
        char k[8] = {0}, v[32] = {0};
        if (sscanf(arg, "%7s %31s", k, v) == 2) dim_show(p, k, v);
        return;
    }
    printf("[维度] 用法：::dim time/cmp/时/比/stats\n");
}

#endif /* DIM_H */
