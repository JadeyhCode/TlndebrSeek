/* realize.h — v0.09g 第四刀：**realization 模板只读渲染**
 *
 * `[模板:<关系>]` 普通标记 + `[文:<hex>]` 普通边存模板文本；
 * `{主语}` / `{宾语}` / `{关系}` 是占位符。`::realize set/show/apply/stats`。
 * 只做模板渲染，不接回复管线；`AIP_NOREALIZE=1` 消融。
 */
#ifndef REALIZE_H
#define REALIZE_H

#include "token.h"

static inline int realize_enabled(void) {
    const char *off = getenv("AIP_NOREALIZE");
    return !(off && off[0]);
}

static inline void realize_hex_enc(const char *s, char *out, size_t cap) {
    static const char *H = "0123456789abcdef";
    size_t o = 0;
    for (const unsigned char *q = (const unsigned char *)s; *q && o + 2 < cap; ++q) {
        out[o++] = H[*q >> 4]; out[o++] = H[*q & 15];
    }
    out[o] = 0;
}

static inline void realize_hex_dec(const char *hx, char *out, size_t cap) {
    size_t o = 0;
    while (hx && hx[0] && hx[1] && o + 1 < cap) {
        int hi = (hx[0] >= '0' && hx[0] <= '9') ? hx[0] - '0'
               : (hx[0] >= 'a' && hx[0] <= 'f') ? hx[0] - 'a' + 10 : -1;
        int lo = (hx[1] >= '0' && hx[1] <= '9') ? hx[1] - '0'
               : (hx[1] >= 'a' && hx[1] <= 'f') ? hx[1] - 'a' + 10 : -1;
        if (hi < 0 || lo < 0) break;
        out[o++] = (char)((hi << 4) | lo);
        hx += 2;
    }
    out[o] = 0;
}

static inline const char *realize_text(TokenPool *p, const char *rel) {
    static char buf[512];
    buf[0] = 0;
    if (!p || !rel) return buf;
    char nm[128];
    snprintf(nm, sizeof nm, "[模板:%.80s]", rel);
    Token *tn = pool_find(p, nm);
    if (!tn) return buf;
    for (size_t i = 0; i < tn->count; ++i) {
        const AssocEntry *e = &token_assocs_ro(tn)[i];
        if (!e->main || !e->main->name || strncmp(e->main->name, "[文:", 5) != 0) continue;
        realize_hex_dec(e->main->name + 5, buf, sizeof buf);
    }
    return buf;
}

static inline void realize_set(TokenPool *p, const char *rel, const char *text) {
    if (!p || !realize_enabled() || !rel || !*rel || !text || !*text) return;
    char nm[128], hx[400], tm[420];
    snprintf(nm, sizeof nm, "[模板:%.80s]", rel);
    realize_hex_enc(text, hx, sizeof hx);
    snprintf(tm, sizeof tm, "[文:%s]", hx);
    Token *tn = pool_token_intern(p, nm);
    Token *tx = pool_token_intern(p, tm);
    if (!tn || !tx) return;
    tn->birth_tick = 0; tn->last_touch_tick = 0; tn->next_seq = 0;
    tx->birth_tick = 0; tx->last_touch_tick = 0;
    if (token_add_assoc_ex(tn, tx, NULL) == 0) {
        AssocEntry *e = &token_assocs(tn)[tn->count - 1];
        e->role = ASSOC_ROLE_NONE; e->hits = 1;
        e->birth_tick = 0; e->last_touch_tick = 0; e->n_tset = 0;
    }
    printf("[实现] 模板 %s = %s（普通标记，不接回复）\n", rel, text);
}

static inline void realize_render(TokenPool *p, const char *rel, const char *s, const char *o) {
    if (!p || !realize_enabled() || !rel) return;
    const char *tpl = realize_text(p, rel);
    if (!tpl[0]) { printf("[实现] 没有 %s 的模板\n", rel); return; }
    char out[600]; size_t oi = 0;
    for (size_t i = 0; tpl[i] && oi + 1 < sizeof out; ) {
        if (!strncmp(tpl + i, "{主语}", 8)) {
            const char *v = (s && *s) ? s : "{主语}";
            size_t n = strlen(v); if (oi + n >= sizeof out) break;
            memcpy(out + oi, v, n); oi += n; i += 8;
        } else if (!strncmp(tpl + i, "{宾语}", 8)) {
            const char *v = (o && *o) ? o : "{宾语}";
            size_t n = strlen(v); if (oi + n >= sizeof out) break;
            memcpy(out + oi, v, n); oi += n; i += 8;
        } else if (!strncmp(tpl + i, "{关系}", 8)) {
            size_t n = strlen(rel); if (oi + n >= sizeof out) break;
            memcpy(out + oi, rel, n); oi += n; i += 8;
        } else out[oi++] = tpl[i++];
    }
    out[oi] = 0;
    printf("[实现] %s\n", out);
}

static inline void realize_cmd(TokenPool *p, const char *arg) {
    if (!p) return;
    if (!realize_enabled()) { printf("[实现] 关（AIP_NOREALIZE=1）\n"); return; }
    if (!arg || !arg[0] || !strcmp(arg, "stats")) {
        size_t tn = 0, wired = 0;
        for (size_t i = 0; i < p->count; ++i) {
            Token *t = p->tokens[i];
            if (!t || !t->name || strncmp(t->name, "[模板:", 8) != 0) continue;
            tn++;
            for (size_t j = 0; j < t->count; ++j) {
                const AssocEntry *e = &token_assocs_ro(t)[j];
                if (e->main && e->main->name && strncmp(e->main->name, "[文:", 5) == 0) { wired++; break; }
            }
        }
        printf("[实现] 模板=%zu 有文本=%zu（只读渲染，不接回复）\n", tn, wired);
        return;
    }
    if (strncmp(arg, "set ", 4) == 0) {
        const char *rest = arg + 4;
        const char *sp = strchr(rest, ' ');
        if (!sp) { printf("[实现] 用法：::realize set <关系> <模板文本>\n"); return; }
        char rel[96]; size_t rl = (size_t)(sp - rest);
        if (rl >= sizeof rel) rl = sizeof rel - 1;
        memcpy(rel, rest, rl); rel[rl] = 0;
        const char *text = sp + 1;
        while (*text == ' ') text++;
        realize_set(p, rel, text);
        return;
    }
    if (strncmp(arg, "show ", 5) == 0) {
        const char *tpl = realize_text(p, arg + 5);
        if (!tpl[0]) printf("[实现] 没有 %s 的模板\n", arg + 5);
        else printf("[实现] %s 的模板：%s\n", arg + 5, tpl);
        return;
    }
    if (strncmp(arg, "apply ", 6) == 0) {
        char rel[96] = {0}, s[128] = {0}, o[128] = {0};
        int n = sscanf(arg + 6, "%95s %127s %127s", rel, s, o);
        if (n < 3) { printf("[实现] 用法：::realize apply <关系> <主语> <宾语>\n"); return; }
        realize_render(p, rel, s, o);
        return;
    }
    printf("[实现] 用法：::realize set/show/apply/stats\n");
}

#endif /* REALIZE_H */
