/* nat.h — v0.11a：自然数的 succ/zero 编码与加减乘
 *
 * ::gnat encode 5          => succ(succ(succ(succ(succ(zero)))))
 * ::gnat decode <term>     => 5
 * ::gnat add 3 4 | mul 3 4
 * `AIP_NONAT=1` 消融。
 */
#ifndef AIP_NAT_H
#define AIP_NAT_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define NT_MAX 64
#define NT_LEN 512

static inline int nat_enabled(void) {
    const char *e = getenv("AIP_NONAT");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline void nat_str(int n, char *out, size_t cap) {
    if (n <= 0) { snprintf(out, cap, "zero"); return; }
    size_t off = (size_t)snprintf(out, cap, "succ(");
    for (int i = 1; i < n; ++i) {
        int w = snprintf(out + off, cap - off, "succ(");
        if (w <= 0) break;
        off += (size_t)w;
    }
    int w = snprintf(out + off, cap - off, "zero");
    if (w > 0) off += (size_t)w;
    for (int i = 0; i < n && off < cap - 1; ++i) out[off++] = ')';
    out[off < cap ? off : cap - 1] = 0;
}

static inline int nat_parse(const char *s, int *depth) {
    int d = 0;
    while (strncmp(s, "succ(", 5) == 0) { s += 5; d++; }
    if (strncmp(s, "zero", 4) != 0) return -1;
    s += 4;
    for (int i = 0; i < d; ++i) { if (*s != ')') return -1; s++; }
    if (*s) return -1;
    *depth = d;
    return 0;
}


typedef struct { const char *s; int ok; } NatP;
static inline void nat_ws(NatP *p) { while (*p->s == ' ' || *p->s == '\t') p->s++; }
static inline long nat_expr(NatP *p);
static inline long nat_atom(NatP *p) {
    nat_ws(p);
    if (*p->s == '(') { p->s++; long v = nat_expr(p); nat_ws(p); if (*p->s == ')') p->s++; else p->ok = 0; return v; }
    if (*p->s == '-') { p->s++; return -nat_atom(p); }
    char *end = NULL; long v = strtol(p->s, &end, 10);
    if (end == p->s) { p->ok = 0; return 0; } p->s = end; return v;
}
static inline long nat_term(NatP *p) {
    long v = nat_atom(p);
    for (;;) { nat_ws(p); if (*p->s == '*') { p->s++; v *= nat_atom(p); } else break; }
    return v;
}
static inline long nat_expr(NatP *p) {
    long v = nat_term(p);
    for (;;) { nat_ws(p); if (*p->s == '+') { p->s++; v += nat_term(p); }
               else if (*p->s == '-') { p->s++; v -= nat_term(p); } else break; }
    return v;
}

static inline void nat_cmd(const char *arg) {
    if (!nat_enabled()) { printf("[gnat] 关（AIP_NONAT=1）\n"); return; }
    if (!arg || !*arg) { printf("[gnat] 用法：encode N | decode <term> | add|mul A B | eval <expr>\n"); return; }
    if (strncmp(arg, "encode ", 7) == 0) {
        int n = atoi(arg + 7);
        if (n < 0 || n > NT_MAX) { printf("[gnat] encode=0 reason=range\n"); return; }
        char out[NT_LEN]; nat_str(n, out, sizeof out);
        printf("[gnat] encode=%d term=%s\n", n, out);
        return;
    }
    if (strncmp(arg, "decode ", 7) == 0) {
        int n = 0;
        if (nat_parse(arg + 7, &n) < 0) { printf("[gnat] decode=unknown reason=bad_term\n"); return; }
        printf("[gnat] decode=%d\n", n);
        return;
    }
    if (strncmp(arg, "eval ", 5) == 0) {
        NatP p = { arg + 5, 1 };
        long v = nat_expr(&p);
        nat_ws(&p);
        if (!p.ok || *p.s || v < 0 || v > NT_MAX) { printf("[gnat] eval=unknown reason=bad_expr_or_range\n"); return; }
        char out[NT_LEN]; nat_str((int)v, out, sizeof out);
        printf("[gnat] eval=%ld term=%s\n", v, out);
        return;
    }
    if (strncmp(arg, "add ", 4) == 0 || strncmp(arg, "mul ", 4) == 0) {
        int a = 0, b = 0;
        if (sscanf(arg + 4, "%d %d", &a, &b) != 2 || a < 0 || b < 0 || a > NT_MAX || b > NT_MAX) {
            printf("[gnat] 用法：add|mul A B（0..64）\n"); return;
        }
        long v = arg[0] == 'a' ? (long)a + b : (long)a * b;
        if (v > NT_MAX) { printf("[gnat] result=unknown reason=range\n"); return; }
        char out[NT_LEN]; nat_str((int)v, out, sizeof out);
        printf("[gnat] %s=%ld term=%s\n", arg[0] == 'a' ? "add" : "mul", v, out);
        return;
    }
    printf("[gnat] 用法：encode|decode|add|mul\n");
}

#endif
