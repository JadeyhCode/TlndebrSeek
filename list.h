/* list.h — v0.11a：列表编码/解码/长度（cons/nil 的字符串表示）
 *
 * ::glist encode a b c  => cons(a,cons(b,cons(c,nil)))
 * ::glist decode <term> => a b c
 * ::glist len <term>    => 3
 * `AIP_NOLIST=1` 消融。
 */
#ifndef AIP_LIST_H
#define AIP_LIST_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define LS_MAX 16
#define LS_LEN 32
#define LS_OUT 512

static inline int list_enabled(void) {
    const char *e = getenv("AIP_NOLIST");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline int list_encode(char toks[][LS_LEN], int n, char *out, size_t cap) {
    snprintf(out, cap, "nil");
    for (int i = n - 1; i >= 0; --i) {
        char next[LS_OUT];
        snprintf(next, sizeof next, "%s", out);
        snprintf(out, cap, "cons(%.31s,%.400s)", toks[i], next);
    }
    return n;
}

/* 从 term 头部取一个顶层参数，返回剩余串；失败返回 0。 */
static inline int list_head(const char *term, char *head, size_t hcap, const char **rest) {
    if (strncmp(term, "cons(", 5) != 0) return 0;
    const char *p = term + 5;
    int dep = 0; const char *comma = NULL;
    for (const char *q = p; *q; ++q) {
        if (*q == '(') dep++;
        else if (*q == ')') { if (dep == 0) break; dep--; }
        else if (*q == ',' && dep == 0) { comma = q; break; }
    }
    if (!comma) return 0;
    size_t n = (size_t)(comma - p);
    if (n >= hcap) return 0;
    memcpy(head, p, n); head[n] = 0;
    *rest = comma + 1;
    return 1;
}

static inline int list_rec(const char **pp, char toks[][LS_LEN], int max, int *n) {
    const char *p = *pp;
    if (strncmp(p, "nil", 3) == 0) { *pp = p + 3; return 1; }
    if (strncmp(p, "cons(", 5) != 0) return 0;
    p += 5;
    int dep = 0; const char *comma = NULL;
    for (const char *q = p; *q; ++q) {
        if (*q == '(') dep++;
        else if (*q == ')') { if (dep == 0) break; dep--; }
        else if (*q == ',' && dep == 0) { comma = q; break; }
    }
    if (!comma || *n >= max) return 0;
    size_t len = (size_t)(comma - p);
    if (len >= LS_LEN) return 0;
    memcpy(toks[*n], p, len); toks[*n][len] = 0; (*n)++;
    *pp = comma + 1;
    if (!list_rec(pp, toks, max, n)) return 0;
    if (**pp != ')') return 0;
    (*pp)++;
    return 1;
}

static inline int list_decode(const char *term, char toks[][LS_LEN], int max, int *n) {
    *n = 0;
    const char *p = term;
    if (!list_rec(&p, toks, max, n)) return 0;
    return *p == 0;
}

static inline void list_cmd(const char *arg) {
    if (!list_enabled()) { printf("[glist] 关（AIP_NOLIST=1）\n"); return; }
    if (!arg || !*arg) { printf("[glist] 用法：encode <词...> | decode <term> | len <term>\n"); return; }
    if (strcmp(arg, "encode") == 0) { printf("[glist] encode=0 term=nil\n"); return; }
    if (strncmp(arg, "encode ", 7) == 0) {
        char toks[LS_MAX][LS_LEN]; int n = 0;
        const char *p = arg + 7;
        while (*p && n < LS_MAX) {
            while (*p == ' ') p++;
            if (!*p) break;
            int k = 0;
            while (*p && *p != ' ' && k < LS_LEN - 1) toks[n][k++] = *p++;
            toks[n][k] = 0; n++;
        }
        char out[LS_OUT]; list_encode(toks, n, out, sizeof out);
        printf("[glist] encode=%d term=%s\n", n, out);
        return;
    }
    if (strncmp(arg, "decode ", 7) == 0) {
        char toks[LS_MAX][LS_LEN]; int n = 0;
        if (!list_decode(arg + 7, toks, LS_MAX, &n)) { printf("[glist] decode=0 reason=bad_term\n"); return; }
        printf("[glist] decode=%d", n);
        for (int i = 0; i < n; ++i) printf(" %s", toks[i]);
        printf("\n"); return;
    }
    if (strncmp(arg, "len ", 4) == 0) {
        char toks[LS_MAX][LS_LEN]; int n = 0;
        if (!list_decode(arg + 4, toks, LS_MAX, &n)) { printf("[glist] len=unknown reason=bad_term\n"); return; }
        printf("[glist] len=%d\n", n); return;
    }
    printf("[glist] 用法：encode|decode|len\n");
}

#endif
