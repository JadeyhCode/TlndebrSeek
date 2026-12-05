/* term.h — v0.11a 第一刀：函数符号/嵌套项/合一（只读）
 *
 * 项：常量 c、变量 ?x、函数 f(t1,...,tn)（n<=4）。
 * 支持 parse/render/unify（含 occurs check），核不写领域特判。
 * `AIP_NOTERM=1` 消融。
 */
#ifndef AIP_TERM_H
#define AIP_TERM_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <ctype.h>

#define TM_MAX 256
#define TM_NAME 32
#define TM_ARGS 4

typedef enum { TM_CONST = 0, TM_VAR, TM_FUNC } TmKind;
typedef struct Tm { TmKind kind; char name[TM_NAME]; int nargs; struct Tm *arg[TM_ARGS]; } Tm;

static Tm g_tm_pool[TM_MAX];
static int g_tm_used = 0;
static Tm *g_tm_bind[64];       /* 变量名哈希太麻烦，按小表线性 */
static Tm *g_tm_bindv[64];
static int g_tm_nbind = 0;

static inline int term_enabled(void) {
    const char *e = getenv("AIP_NOTERM");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline Tm *tm_new(TmKind k, const char *name) {
    if (g_tm_used >= TM_MAX) return NULL;
    Tm *t = &g_tm_pool[g_tm_used++];
    memset(t, 0, sizeof *t);
    t->kind = k;
    snprintf(t->name, sizeof t->name, "%s", name ? name : "");
    return t;
}

typedef struct { const char *s; int ok; } TmP;

static inline void tm_ws(TmP *p) { while (*p->s == ' ' || *p->s == '\t') p->s++; }

static inline Tm *tm_term(TmP *p) {
    tm_ws(p);
    if (!*p->s) { p->ok = 0; return NULL; }
    char name[TM_NAME]; int n = 0;
    if (*p->s == '?') { name[n++] = *p->s++; }
    while (*p->s && (isalnum((unsigned char)*p->s) || *p->s == '_') && n < TM_NAME - 1)
        name[n++] = *p->s++;
    name[n] = 0;
    if (!n) { p->ok = 0; return NULL; }
    Tm *t;
    if (name[0] == '?') t = tm_new(TM_VAR, name);
    else if (*p->s == '(') {
        t = tm_new(TM_FUNC, name); p->s++;
        tm_ws(p);
        while (*p->s && *p->s != ')' && t->nargs < TM_ARGS) {
            Tm *a = tm_term(p);
            if (!a) { p->ok = 0; return NULL; }
            t->arg[t->nargs++] = a;
            tm_ws(p);
            if (*p->s == ',') { p->s++; continue; }
            break;
        }
        tm_ws(p);
        if (*p->s != ')') { p->ok = 0; return NULL; }
        p->s++;
        if (t->nargs == 0) { p->ok = 0; return NULL; }
    } else t = tm_new(TM_CONST, name);
    return t;
}

static inline Tm *tm_parse_keep(const char *s) {
    TmP p = { s, 1 };
    Tm *t = tm_term(&p);
    tm_ws(&p);
    if (!p.ok || *p.s) return NULL;
    return t;
}

static inline Tm *term_parse(const char *s) {
    g_tm_used = 0; g_tm_nbind = 0;
    TmP p = { s, 1 };
    Tm *t = tm_term(&p);
    tm_ws(&p);
    if (!p.ok || *p.s) return NULL;
    return t;
}

static inline void term_render(const Tm *t, char *out, size_t cap, int depth) {
    if (!t || !out || !cap) return;
    if (depth > 16) { snprintf(out, cap, "..."); return; }
    size_t off = 0;
    if (t->kind == TM_VAR) { snprintf(out, cap, "%s", t->name); return; }
    if (t->kind == TM_CONST) { snprintf(out, cap, "%s", t->name); return; }
    int w = snprintf(out, cap, "%s(", t->name); off = w > 0 ? (size_t)w : 0;
    for (int i = 0; i < t->nargs && off < cap; ++i) {
        if (i) { out[off++] = ','; out[off] = 0; }
        char sub[256]; term_render(t->arg[i], sub, sizeof sub, depth + 1);
        w = snprintf(out + off, cap - off, "%s", sub); if (w > 0) off += (size_t)w;
    }
    if (off < cap - 1) { out[off++] = ')'; out[off] = 0; }
}

static inline Tm **tm_lookup(const char *name, int create) {
    for (int i = 0; i < g_tm_nbind; ++i)
        if (strcmp(g_tm_bindv[i]->name, name) == 0) return &g_tm_bind[i];
    if (!create || g_tm_nbind >= 64) return NULL;
    Tm *v = tm_new(TM_VAR, name);
    if (!v) return NULL;
    g_tm_bindv[g_tm_nbind] = v; g_tm_bind[g_tm_nbind] = NULL;
    return &g_tm_bind[g_tm_nbind++];
}

static inline int tm_occurs(const Tm *v, const Tm *t) {
    if (!v || !t) return 0;
    if (t->kind == TM_VAR && strcmp(t->name, v->name) == 0) return 1;
    for (int i = 0; i < t->nargs; ++i) if (tm_occurs(v, t->arg[i])) return 1;
    return 0;
}

static inline int tm_unify(Tm *a, Tm *b) {
    if (!a || !b) return 0;
    if (a->kind == TM_VAR) {
        Tm **slot = tm_lookup(a->name, 1);
        if (!slot) return 0;
        if (*slot) return tm_unify(*slot, b);
        if (tm_occurs(a, b)) return 0;
        *slot = b; return 1;
    }
    if (b->kind == TM_VAR) return tm_unify(b, a);
    if (a->kind != b->kind || strcmp(a->name, b->name) != 0 || a->nargs != b->nargs) return 0;
    for (int i = 0; i < a->nargs; ++i) if (!tm_unify(a->arg[i], b->arg[i])) return 0;
    return 1;
}


static inline void tm_inst(const Tm *t, char *out, size_t cap, int depth) {
    if (!t || !out || !cap) return;
    if (depth > 16) { snprintf(out, cap, "..."); return; }
    if (t->kind == TM_VAR) {
        Tm **b = tm_lookup(t->name, 0);
        if (b && *b) { tm_inst(*b, out, cap, depth + 1); return; }
        snprintf(out, cap, "%s", t->name); return;
    }
    if (t->kind == TM_CONST) { snprintf(out, cap, "%s", t->name); return; }
    size_t off = 0;
    int w = snprintf(out, cap, "%s(", t->name); off = w > 0 ? (size_t)w : 0;
    for (int i = 0; i < t->nargs && off < cap; ++i) {
        if (i && off < cap - 1) out[off++] = ',';
        char sub[256]; tm_inst(t->arg[i], sub, sizeof sub, depth + 1);
        if (off < cap) { w = snprintf(out + off, cap - off, "%s", sub); if (w > 0) off += (size_t)w; }
    }
    if (off < cap - 1) { out[off++] = ')'; out[off] = 0; }
}

/* 用一条规则重写：state = lhs σ，输出 rhs σ；失败返回 0。 */
static inline int tm_apply(const char *state, const char *lhs, const char *rhs, char *out, size_t cap) {
    if (!state || !lhs || !rhs || !out || !cap) return 0;
    g_tm_used = 0; g_tm_nbind = 0;
    Tm *ts = tm_parse_keep(state);
    Tm *tl = tm_parse_keep(lhs);
    Tm *tr = tm_parse_keep(rhs);
    if (!ts || !tl || !tr) return 0;
    if (!tm_unify(ts, tl)) return 0;
    tm_inst(tr, out, cap, 0);
    return 1;
}

static inline void term_cmd(const char *arg) {
    if (!term_enabled()) { printf("[gterm] 关（AIP_NOTERM=1）\n"); return; }
    if (!arg || !*arg) { printf("[gterm] 用法：parse <term> | unify <a> = <b>\n"); return; }
    if (strncmp(arg, "parse ", 6) == 0) {
        Tm *t = term_parse(arg + 6);
        if (!t) { printf("[gterm] parse=0\n"); return; }
        char out[512]; term_render(t, out, sizeof out, 0);
        printf("[gterm] parse=1 term=%s nodes=%d\n", out, g_tm_used);
        return;
    }
    if (strncmp(arg, "apply ", 6) == 0) {
        char buf[512]; snprintf(buf, sizeof buf, "%s", arg + 6);
        char *bar = strchr(buf, '|');
        if (!bar) { printf("[gterm] 用法：apply <state> | <lhs> => <rhs>\n"); return; }
        *bar = 0;
        char *ar = strstr(bar + 1, "=>");
        if (!ar) { printf("[gterm] 缺 =>\n"); return; }
        *ar = 0;
        char out[256];
        int ok = tm_apply(buf, bar + 1, ar + 2, out, sizeof out);
        printf("[gterm] apply=%d out=%s\n", ok, ok ? out : "-");
        return;
    }
    if (strncmp(arg, "unify ", 6) == 0) {
        const char *eq = strchr(arg + 6, '=');
        if (!eq) { printf("[gterm] 缺 =\n"); return; }
        char a[256], b[256];
        size_t n = (size_t)(eq - (arg + 6));
        if (n >= sizeof a) n = sizeof a - 1;
        memcpy(a, arg + 6, n); a[n] = 0;
        snprintf(b, sizeof b, "%s", eq + 1);
        g_tm_used = 0; g_tm_nbind = 0;
        Tm *ta = tm_parse_keep(a);
        Tm *tb = tm_parse_keep(b);
        if (!ta || !tb) { printf("[gterm] unify=unknown reason=parse\n"); return; }
        int ok = tm_unify(ta, tb);
        printf("[gterm] unify=%d bindings=%d\n", ok, g_tm_nbind);
        for (int i = 0; i < g_tm_nbind; ++i) if (g_tm_bind[i]) {
            char out[256]; term_render(g_tm_bind[i], out, sizeof out, 0);
            printf("[gterm] %s -> %s\n", g_tm_bindv[i]->name, out);
        }
        return;
    }
    printf("[gterm] 未知子命令\n");
}

#endif
