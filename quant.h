/* quant.h — v0.09g 第一刀：**量词辖域只读表示**
 *
 * 首版只给量词一个普通落点：
 *   `[量:每|所有|有些]` 普通标记，`[域:<名词>]` 普通边表示辖域；
 *   `::quant set <量词> <名词>` 显式登记；stats/<量词> 查看。
 * 不做量词推理/消解/生成；`AIP_NOQUANT=1` 消融；不改语义路径。
 */
#ifndef QUANT_H
#define QUANT_H

#include "token.h"

static inline int quant_enabled(void) {
    const char *off = getenv("AIP_NOQUANT");
    return !(off && off[0]);
}

static inline int quant_valid(const char *q) {
    return q && (!strcmp(q, "每") || !strcmp(q, "所有") || !strcmp(q, "有些"));
}

static inline void quant_set(TokenPool *p, const char *q, const char *domain) {
    if (!p || !quant_enabled() || !quant_valid(q) || !domain || !*domain) return;
    char qm[64], dm[96];
    snprintf(qm, sizeof qm, "[量:%.40s]", q);
    snprintf(dm, sizeof dm, "[域:%.60s]", domain);
    Token *qn = pool_token_intern(p, qm);
    Token *dn = pool_token_intern(p, dm);
    if (!qn || !dn) return;
    qn->birth_tick = 0; qn->last_touch_tick = 0; qn->next_seq = 0;
    dn->birth_tick = 0; dn->last_touch_tick = 0;
    int dup = 0;
    for (size_t i = 0; i < qn->count; ++i) if (token_assocs_ro(qn)[i].main == dn) dup = 1;
    if (!dup && token_add_assoc_ex(qn, dn, NULL) == 0) {
        AssocEntry *e = &token_assocs(qn)[qn->count - 1];
        e->role = ASSOC_ROLE_NONE; e->hits = 1;
        e->birth_tick = 0; e->last_touch_tick = 0; e->n_tset = 0;
    }
    printf("[量词] %s 的辖域 += %s（普通标记/边，不参与推理）\n", q, domain);
}

static inline void quant_cmd(TokenPool *p, const char *arg) {
    if (!p) return;
    if (!quant_enabled()) { printf("[量词] 关（AIP_NOQUANT=1）\n"); return; }
    if (!arg || !arg[0] || !strcmp(arg, "stats")) {
        size_t qn = 0, edges = 0;
        for (size_t i = 0; i < p->count; ++i) {
            Token *t = p->tokens[i];
            if (!t || !t->name || strncmp(t->name, "[量:", 5) != 0) continue;
            qn++;
            for (size_t j = 0; j < t->count; ++j) {
                const AssocEntry *e = &token_assocs_ro(t)[j];
                if (e->main && e->main->name && strncmp(e->main->name, "[域:", 5) == 0) edges++;
            }
        }
        printf("[量词] 量词标记=%zu 辖域边=%zu（只读表示，不推理）\n", qn, edges);
        return;
    }
    if (strncmp(arg, "set ", 4) == 0) {
        char q[32] = {0}, d[96] = {0};
        if (sscanf(arg + 4, "%31s %95s", q, d) != 2 || !quant_valid(q)) {
            printf("[量词] 用法：::quant set <每|所有|有些> <名词>\n");
            return;
        }
        quant_set(p, q, d);
        return;
    }
    char qm[64];
    snprintf(qm, sizeof qm, "[量:%.40s]", arg);
    Token *qn = pool_find(p, qm);
    if (!qn) { printf("[量词] 没有「%s」\n", arg); return; }
    printf("[量词] %s 的辖域：", arg);
    int any = 0;
    for (size_t i = 0; i < qn->count; ++i) {
        const AssocEntry *e = &token_assocs_ro(qn)[i];
        if (!e->main || !e->main->name || strncmp(e->main->name, "[域:", 5) != 0) continue;
        const char *b = e->main->name + 5;
        size_t bl = strlen(b);
        if (bl && b[bl - 1] == ']') bl--;
        printf("%s%.*s", any ? " " : "", (int)bl, b);
        any = 1;
    }
    if (!any) printf("-");
    printf("\n");
}

#endif /* QUANT_H */
