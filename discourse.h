/* discourse.h — v0.09g 第六刀：**话语关系只读表示**
 *
 * `[话系:<关系>:<n>]` 普通标记，按左/右顺序连两个 `[话:...]` 话语节点。
 * `::discourse set <因果|转折|并列|递进> <句id> <句id>`、show、stats。
 * 只读表示，不接生成；`AIP_NODISCOURSE=1` 消融。
 */
#ifndef DISCOURSE_H
#define DISCOURSE_H

#include "token.h"

static inline int discourse_enabled(void) {
    const char *off = getenv("AIP_NODISCOURSE");
    return !(off && off[0]);
}

static inline int discourse_valid(const char *r) {
    return r && (!strcmp(r, "因果") || !strcmp(r, "转折") || !strcmp(r, "并列") || !strcmp(r, "递进"));
}

static inline Token *discourse_find_utt(TokenPool *p, const char *arg) {
    if (!p || !arg) return NULL;
    char pre[32];
    snprintf(pre, sizeof pre, "[话:U%s:", arg);
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (t && t->name && strncmp(t->name, pre, strlen(pre)) == 0) return t;
    }
    snprintf(pre, sizeof pre, "[话:A%s:", arg);
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (t && t->name && strncmp(t->name, pre, strlen(pre)) == 0) return t;
    }
    return NULL;
}

static inline void discourse_set(TokenPool *p, const char *rel, const char *a, const char *b) {
    if (!p || !discourse_enabled() || !discourse_valid(rel)) return;
    Token *ta = discourse_find_utt(p, a), *tb = discourse_find_utt(p, b);
    if (!ta || !tb) { printf("[话语] 失败：句 %s 或 %s 不存在，不写图\n", a, b); return; }
    size_t n = 0;
    char pre[64];
    snprintf(pre, sizeof pre, "[话系:%.40s:", rel);
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (t && t->name && strncmp(t->name, pre, strlen(pre)) == 0) n++;
    }
    char nm[128];
    snprintf(nm, sizeof nm, "[话系:%.40s:%zu]", rel, n + 1);
    Token *dn = pool_token_intern(p, nm);
    if (!dn) return;
    dn->birth_tick = 0; dn->last_touch_tick = 0; dn->next_seq = 0;
    Token *pair[2] = { ta, tb };
    for (int k = 0; k < 2; ++k) {
        if (token_add_assoc_ex(dn, pair[k], NULL) == 0) {
            AssocEntry *e = &token_assocs(dn)[dn->count - 1];
            e->role = ASSOC_ROLE_NONE; e->hits = 1;
            e->birth_tick = 0; e->last_touch_tick = 0; e->n_tset = 0;
        }
    }
    printf("[话语] %s: %s → %s ⇒ %s（普通标记，不接生成）\n", rel, a, b, nm);
}

static inline void discourse_cmd(TokenPool *p, const char *arg) {
    if (!p) return;
    if (!discourse_enabled()) { printf("[话语] 关（AIP_NODISCOURSE=1）\n"); return; }
    if (!arg || !arg[0] || !strcmp(arg, "stats")) {
        size_t n = 0;
        for (size_t i = 0; i < p->count; ++i) {
            Token *t = p->tokens[i];
            if (t && t->name && strncmp(t->name, "[话系:", 8) == 0) n++;
        }
        printf("[话语] 关系标记=%zu（只读表示，不接生成）\n", n);
        return;
    }
    if (strncmp(arg, "set ", 4) == 0) {
        char rel[32] = {0}, a[32] = {0}, b[32] = {0};
        if (sscanf(arg + 4, "%31s %31s %31s", rel, a, b) != 3 || !discourse_valid(rel)) {
            printf("[话语] 用法：::discourse set <因果|转折|并列|递进> <句id> <句id>\n");
            return;
        }
        discourse_set(p, rel, a, b);
        return;
    }
    if (strncmp(arg, "show ", 5) == 0) {
        char pre[64];
        snprintf(pre, sizeof pre, "[话系:%.40s:", arg + 5);
        int any = 0;
        printf("[话语] %s：", arg + 5);
        for (size_t i = 0; i < p->count; ++i) {
            Token *t = p->tokens[i];
            if (!t || !t->name || strncmp(t->name, pre, strlen(pre)) != 0) continue;
            printf("%s%s", any ? " " : "", t->name);
            any = 1;
        }
        if (!any) printf("-");
        printf("\n");
        return;
    }
    printf("[话语] 用法：::discourse set/show/stats\n");
}

#endif /* DISCOURSE_H */
