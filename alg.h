/* alg.h — v0.10c 第一刀：代数表达式求值/等式抽样/二次求根（只读）
 *
 * 支持：数字、x、+ - * / ^、括号；等式用多点抽样判等（样本判定，不是完备证明）。
 * 求根：ax²+bx+c=0；a=0 或判别式<0 => unknown(原因)，不硬套公式。
 * `AIP_NOALG=1` 消融。
 */
#ifndef AIP_ALG_H
#define AIP_ALG_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
#include <ctype.h>

typedef struct { const char *s; int ok; } AlgP;

static inline void alg_ws(AlgP *p) { while (*p->s == ' ' || *p->s == '\t') p->s++; }

static inline double alg_expr(AlgP *p);

static inline double alg_atom(AlgP *p) {
    alg_ws(p);
    if (*p->s == '(') { p->s++; double v = alg_expr(p); alg_ws(p); if (*p->s == ')') p->s++; else p->ok = 0; return v; }
    if (*p->s == '-') { p->s++; return -alg_atom(p); }
    if (*p->s == '+') { p->s++; return alg_atom(p); }
    if (*p->s == 'x' || *p->s == 'X') { p->s++; return 0.0; } /* 变量单独出现：由 eval 处理 */
    char *end = NULL;
    double v = strtod(p->s, &end);
    if (end == p->s) { p->ok = 0; return 0; }
    p->s = end;
    return v;
}

static inline double alg_pow(AlgP *p) {
    double base = alg_atom(p);
    alg_ws(p);
    if (*p->s == '^') {
        p->s++;
        double ex = alg_pow(p);
        return pow(base, ex);
    }
    return base;
}

static inline double alg_term(AlgP *p) {
    double v = alg_pow(p);
    for (;;) {
        alg_ws(p);
        if (*p->s == '*') { p->s++; v *= alg_pow(p); }
        else if (*p->s == '/') { p->s++; double d = alg_pow(p); if (d == 0) { p->ok = 0; return 0; } v /= d; }
        else break;
    }
    return v;
}

static inline double alg_expr(AlgP *p) {
    double v = alg_term(p);
    for (;;) {
        alg_ws(p);
        if (*p->s == '+') { p->s++; v += alg_term(p); }
        else if (*p->s == '-') { p->s++; v -= alg_term(p); }
        else break;
    }
    return v;
}

/* 把 x 替换成数值：简单文本替换（x 作为独立字符；本刀只支持小表达式）。 */
static inline int alg_eval(const char *expr, double x, double *out) {
    char buf[512]; size_t j = 0;
    for (size_t i = 0; expr && expr[i] && j + 32 < sizeof buf; ++i) {
        if (expr[i] == 'x' || expr[i] == 'X') {
            int n = snprintf(buf + j, sizeof buf - j, "(%.17g)", x);
            if (n < 0) return 0;
            j += (size_t)n;
        } else buf[j++] = expr[i];
    }
    buf[j] = 0;
    AlgP p = { buf, 1 };
    double v = alg_expr(&p);
    alg_ws(&p);
    if (!p.ok || *p.s) return 0;
    if (out) *out = v;
    return 1;
}

static inline int alg_eq_samples(const char *lhs, const char *rhs, int *nsame) {
    int same = 0;
    double xs[7] = { -2, -1, 0, 1, 2, 0.5, -0.5 };
    for (int i = 0; i < 7; ++i) {
        double a, b;
        if (!alg_eval(lhs, xs[i], &a) || !alg_eval(rhs, xs[i], &b)) return -1;
        if (fabs(a - b) < 1e-9) same++;
    }
    if (nsame) *nsame = same;
    return same == 7;
}

static inline void alg_cmd(const char *arg) {
    const char *e = getenv("AIP_NOALG");
    if (e && *e && strcmp(e, "0") != 0) { printf("[galg] 关（AIP_NOALG=1）\n"); return; }
    if (!arg || !*arg) { printf("[galg] 用法：eval <expr> x=N | eq <lhs> = <rhs> | roots a b c\n"); return; }
    if (strncmp(arg, "eval ", 5) == 0) {
        const char *xp = strstr(arg + 5, " x=");
        if (!xp) { printf("[galg] 缺 `x=N`\n"); return; }
        char expr[256]; size_t n = (size_t)(xp - (arg + 5));
        if (n >= sizeof expr) n = sizeof expr - 1;
        memcpy(expr, arg + 5, n); expr[n] = 0;
        double x = atof(xp + 3), v;
        if (!alg_eval(expr, x, &v)) { printf("[galg] eval=0 reason=parse\n"); return; }
        printf("[galg] eval=1 value=%.12g\n", v); return;
    }
    if (strncmp(arg, "eq ", 3) == 0) {
        const char *eq = strchr(arg + 3, '=');
        if (!eq) { printf("[galg] 缺 `=`\n"); return; }
        char lhs[256], rhs[256];
        size_t n = (size_t)(eq - (arg + 3));
        if (n >= sizeof lhs) n = sizeof lhs - 1;
        memcpy(lhs, arg + 3, n); lhs[n] = 0;
        snprintf(rhs, sizeof rhs, "%s", eq + 1);
        int nsame = 0, ok = alg_eq_samples(lhs, rhs, &nsame);
        if (ok < 0) printf("[galg] eq=0 reason=parse\n");
        else printf("[galg] eq=%d samples=%d/7\n", ok, nsame);
        return;
    }
    if (strncmp(arg, "roots ", 6) == 0) {
        double a, b, c;
        if (sscanf(arg + 6, "%lf %lf %lf", &a, &b, &c) != 3) { printf("[galg] 用法：roots a b c\n"); return; }
        if (a == 0) { printf("[galg] roots=unknown reason=a_zero\n"); return; }
        double d = b * b - 4 * a * c;
        if (d < 0) { printf("[galg] roots=unknown reason=discriminant_negative d=%.12g\n", d); return; }
        double r = sqrt(d);
        printf("[galg] roots=2 x1=%.12g x2=%.12g d=%.12g\n", (-b + r) / (2 * a), (-b - r) / (2 * a), d);
        return;
    }
    printf("[galg] 未知子命令\n");
}

#endif
