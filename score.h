/* score.h — v0.09g 第七刀：**评分只读表示**
 *
 * `[分:<对象>:<0-100>]` 普通标记；同一对象后写覆盖先写。
 * `::score set <对象> <分>`、get、stats；只读表示，不接生成；`AIP_NOSCORE=1` 消融。
 */
#ifndef SCORE_H
#define SCORE_H

#include "token.h"

static inline int score_enabled(void) {
    const char *off = getenv("AIP_NOSCORE");
    return !(off && off[0]);
}

static inline void score_set(TokenPool *p, const char *obj, int val) {
    if (!p || !score_enabled() || !obj || !*obj || val < 0 || val > 100) return;
    char nm[128];
    snprintf(nm, sizeof nm, "[分:%.80s:%d]", obj, val);
    Token *t = pool_token_intern(p, nm);
    if (!t) return;
    t->birth_tick = 0; t->last_touch_tick = 0; t->next_seq = 0;
    printf("[评分] %s = %d（普通标记，不接生成）\n", obj, val);
}

static inline int score_get(TokenPool *p, const char *obj) {
    if (!p || !obj) return -1;
    char pre[96];
    snprintf(pre, sizeof pre, "[分:%.80s:", obj);
    int best = -1; size_t bestid = 0;
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (!t || !t->name || strncmp(t->name, pre, strlen(pre)) != 0) continue;
        const char *hx = t->name + strlen(pre);
        int v = atoi(hx);
        if (v >= 0 && v <= 100 && i + 1 >= bestid) { best = v; bestid = i + 1; }
    }
    return best;
}

static inline void score_cmd(TokenPool *p, const char *arg) {
    if (!p) return;
    if (!score_enabled()) { printf("[评分] 关（AIP_NOSCORE=1）\n"); return; }
    if (!arg || !arg[0] || !strcmp(arg, "stats")) {
        size_t n = 0;
        for (size_t i = 0; i < p->count; ++i) {
            Token *t = p->tokens[i];
            if (t && t->name && strncmp(t->name, "[分:", 5) == 0) n++;
        }
        printf("[评分] 评分标记=%zu（只读表示，不接生成）\n", n);
        return;
    }
    if (strncmp(arg, "set ", 4) == 0) {
        char obj[96] = {0}; int val = -1;
        if (sscanf(arg + 4, "%95s %d", obj, &val) != 2 || val < 0 || val > 100) {
            printf("[评分] 用法：::score set <对象> <0-100>\n");
            return;
        }
        score_set(p, obj, val);
        return;
    }
    if (strncmp(arg, "get ", 4) == 0) {
        int v = score_get(p, arg + 4);
        if (v < 0) printf("[评分] 没有 %s 的评分\n", arg + 4);
        else printf("[评分] %s = %d\n", arg + 4, v);
        return;
    }
    printf("[评分] 用法：::score set/get/stats\n");
}

#endif /* SCORE_H */
