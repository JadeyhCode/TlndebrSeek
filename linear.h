/* linear.h — v0.09g 第五刀：**线性化顺序只读表示**
 *
 * `[线性:<关系>:<hex>]` 普通标记存“项的顺序”（`|` 分隔，hex 编码）。
 * `::linear set <关系> <项...>`、`show <关系>`、`stats`。
 * 只表示顺序，不接生成管线；`AIP_NOLINEAR=1` 消融；后写覆盖先写。
 */
#ifndef LINEAR_H
#define LINEAR_H

#include "token.h"

static inline int linear_enabled(void) {
    const char *off = getenv("AIP_NOLINEAR");
    return !(off && off[0]);
}

static inline void linear_hex(const char *s, char *out, size_t cap) {
    static const char *H = "0123456789abcdef";
    size_t o = 0;
    for (const unsigned char *q = (const unsigned char *)s; *q && o + 2 < cap; ++q) {
        out[o++] = H[*q >> 4]; out[o++] = H[*q & 15];
    }
    out[o] = 0;
}

static inline void linear_unhex(const char *hx, char *out, size_t cap) {
    size_t o = 0;
    while (hx && hx[0] && hx[1] && o + 1 < cap) {
        int hi = (hx[0] >= '0' && hx[0] <= '9') ? hx[0] - '0'
               : (hx[0] >= 'a' && hx[0] <= 'f') ? hx[0] - 'a' + 10 : -1;
        int lo = (hx[1] >= '0' && hx[1] <= '9') ? hx[1] - '0'
               : (hx[1] >= 'a' && hx[1] <= 'f') ? hx[1] - 'a' + 10 : -1;
        if (hi < 0 || lo < 0) break;
        out[o++] = (char)((hi << 4) | lo); hx += 2;
    }
    out[o] = 0;
}

static inline const char *linear_get(TokenPool *p, const char *rel) {
    static char buf[512];
    buf[0] = 0;
    if (!p || !rel) return buf;
    char pre[128];
    snprintf(pre, sizeof pre, "[线性:%.60s:", rel);
    size_t best = 0;
    for (size_t i = 0; i < p->count; ++i) {
        Token *t = p->tokens[i];
        if (!t || !t->name || strncmp(t->name, pre, strlen(pre)) != 0) continue;
        const char *hx = t->name + strlen(pre);
        size_t hl = strlen(hx);
        if (hl && hx[hl - 1] == ']') hl--;
        char tmp[512];
        snprintf(tmp, sizeof tmp, "%.*s", (int)hl, hx);
        linear_unhex(tmp, buf, sizeof buf);
        best = i + 1;
    }
    (void)best;
    return buf;
}

static inline void linear_set(TokenPool *p, const char *rel, char items[][64], int n) {
    if (!p || !linear_enabled() || !rel || !*rel || n <= 0) return;
    char joined[512]; size_t o = 0;
    for (int i = 0; i < n; ++i) {
        const char *s = items[i];
        if (i && o + 1 < sizeof joined) joined[o++] = '|';
        size_t sl = strlen(s);
        if (o + sl >= sizeof joined) sl = sizeof joined - o - 1;
        memcpy(joined + o, s, sl); o += sl;
    }
    joined[o] = 0;
    char hx[1100], nm[1200];
    linear_hex(joined, hx, sizeof hx);
    snprintf(nm, sizeof nm, "[线性:%.60s:%s]", rel, hx);
    Token *t = pool_token_intern(p, nm);
    if (!t) return;
    t->birth_tick = 0; t->last_touch_tick = 0; t->next_seq = 0;
    printf("[线性] %s 的顺序 = %s（普通标记，不接生成）\n", rel, joined);
}

static inline void linear_cmd(TokenPool *p, const char *arg) {
    if (!p) return;
    if (!linear_enabled()) { printf("[线性] 关（AIP_NOLINEAR=1）\n"); return; }
    if (!arg || !arg[0] || !strcmp(arg, "stats")) {
        size_t n = 0;
        for (size_t i = 0; i < p->count; ++i) {
            Token *t = p->tokens[i];
            if (t && t->name && strncmp(t->name, "[线性:", 8) == 0) n++;
        }
        printf("[线性] 顺序标记=%zu（只读表示，不接生成）\n", n);
        return;
    }
    if (strncmp(arg, "set ", 4) == 0) {
        char buf[512];
        snprintf(buf, sizeof buf, "%s", arg + 4);
        char *saveptr = NULL;
        char *rel = strtok_r(buf, " ", &saveptr);
        if (!rel) { printf("[线性] 用法：::linear set <关系> <项...>\n"); return; }
        char items[32][64]; int n = 0;
        char *w = NULL;
        while ((w = strtok_r(NULL, " ", &saveptr)) != NULL && n < 32)
            snprintf(items[n++], sizeof items[n], "%s", w);
        linear_set(p, rel, items, n);
        return;
    }
    if (strncmp(arg, "show ", 5) == 0) {
        const char *s = linear_get(p, arg + 5);
        if (!s[0]) printf("[线性] 没有 %s 的顺序\n", arg + 5);
        else printf("[线性] %s 的顺序：%s\n", arg + 5, s);
        return;
    }
    printf("[线性] 用法：::linear set/show/stats\n");
}

#endif /* LINEAR_H */
