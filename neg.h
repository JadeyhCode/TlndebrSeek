/* neg.h — v0.09g 第二刀：**分层否定只读表示**
 *
 * 首版分开登记不同否定词（不/没/未）及其辖域：
 *   `[否:<词>]` 普通标记，`[否域:<命题>]` 普通边；
 *   `::neg set <词> <命题>` 登记；stats/<词> 查看。
 * 不做否定消解/嵌套推理；`AIP_NONEG=1` 消融；不改语义路径。
 */
#ifndef NEG_H
#define NEG_H

#include "token.h"

static inline int neg_enabled(void) {
    const char *off = getenv("AIP_NONEG");
    return !(off && off[0]);
}

static inline int neg_valid(const char *q) {
    return q && (!strcmp(q, "不") || !strcmp(q, "没") || !strcmp(q, "未"));
}

static inline void neg_set(TokenPool *p, const char *q, const char *prop) {
    if (!p || !neg_enabled() || !neg_valid(q) || !prop || !*prop) return;
    char nm[64], dm[128];
    snprintf(nm, sizeof nm, "[否:%.40s]", q);
    snprintf(dm, sizeof dm, "[否域:%.80s]", prop);
    Token *nn = pool_token_intern(p, nm);
    Token *dn = pool_token_intern(p, dm);
    if (!nn || !dn) return;
    nn->birth_tick = 0; nn->last_touch_tick = 0; nn->next_seq = 0;
    dn->birth_tick = 0; dn->last_touch_tick = 0;
    int dup = 0;
    for (size_t i = 0; i < nn->count; ++i) if (token_assocs_ro(nn)[i].main == dn) dup = 1;
    if (!dup && token_add_assoc_ex(nn, dn, NULL) == 0) {
        AssocEntry *e = &token_assocs(nn)[nn->count - 1];
        e->role = ASSOC_ROLE_NONE; e->hits = 1;
        e->birth_tick = 0; e->last_touch_tick = 0; e->n_tset = 0;
    }
    printf("[否定] %s 的辖域 += %s（普通标记/边，不参与推理）\n", q, prop);
}

static inline void neg_cmd(TokenPool *p, const char *arg) {
    if (!p) return;
    if (!neg_enabled()) { printf("[否定] 关（AIP_NONEG=1）\n"); return; }
    if (!arg || !arg[0] || !strcmp(arg, "stats")) {
        size_t nn = 0, edges = 0;
        for (size_t i = 0; i < p->count; ++i) {
            Token *t = p->tokens[i];
            if (!t || !t->name || strncmp(t->name, "[否:", 5) != 0) continue;
            nn++;
            for (size_t j = 0; j < t->count; ++j) {
                const AssocEntry *e = &token_assocs_ro(t)[j];
                if (e->main && e->main->name && strncmp(e->main->name, "[否域:", 8) == 0) edges++;
            }
        }
        printf("[否定] 否定标记=%zu 辖域边=%zu（分层只读表示，不推理）\n", nn, edges);
        return;
    }
    if (strncmp(arg, "set ", 4) == 0) {
        char q[32] = {0}, d[128] = {0};
        if (sscanf(arg + 4, "%31s %127s", q, d) != 2 || !neg_valid(q)) {
            printf("[否定] 用法：::neg set <不|没|未> <命题>\n");
            return;
        }
        neg_set(p, q, d);
        return;
    }
    char nm[64];
    snprintf(nm, sizeof nm, "[否:%.40s]", arg);
    Token *nn = pool_find(p, nm);
    if (!nn) { printf("[否定] 没有「%s」\n", arg); return; }
    printf("[否定] %s 的辖域：", arg);
    int any = 0;
    for (size_t i = 0; i < nn->count; ++i) {
        const AssocEntry *e = &token_assocs_ro(nn)[i];
        if (!e->main || !e->main->name || strncmp(e->main->name, "[否域:", 8) != 0) continue;
        const char *b = e->main->name + 8;
        size_t bl = strlen(b);
        if (bl && b[bl - 1] == ']') bl--;
        printf("%s%.*s", any ? " " : "", (int)bl, b);
        any = 1;
    }
    if (!any) printf("-");
    printf("\n");
}

#endif /* NEG_H */
