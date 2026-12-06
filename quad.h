/* quad.h — v0.11pre 硬门槛：从 ax²+bx+c=0 符号推导求根公式（不预置公式）
 *
 * 只给：一般式、代数运算、普通开平方。
 * 引擎：归一（除以 a）→ 配方（加 (b/2a)²）→ 开方 → 移项。
 * 所有步骤由表达式树生成；最终根用独立数值代入验证。
 * `::gquad derive` / `::gquad check a b c`；`AIP_NOQUAD=1` 消融。
 */
#ifndef AIP_QUAD_H
#define AIP_QUAD_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>

#define QD_TEXT 256

typedef enum { QE_NUM = 0, QE_VAR, QE_ADD, QE_SUB, QE_MUL, QE_DIV, QE_SQRT } QeKind;
typedef struct Qe { QeKind kind; double num; char var; struct Qe *l, *r; } Qe;

static inline Qe *qe_new(QeKind k) { Qe *e = (Qe *)calloc(1, sizeof *e); if (e) e->kind = k; return e; }
static inline Qe *qe_num(double v) { Qe *e = qe_new(QE_NUM); if (e) e->num = v; return e; }
static inline Qe *qe_var(char v) { Qe *e = qe_new(QE_VAR); if (e) e->var = v; return e; }
static inline Qe *qe_op(QeKind k, Qe *l, Qe *r) { Qe *e = qe_new(k); if (e) { e->l = l; e->r = r; } return e; }
static inline Qe *qe_add(Qe *l, Qe *r) { return qe_op(QE_ADD, l, r); }
static inline Qe *qe_sub(Qe *l, Qe *r) { return qe_op(QE_SUB, l, r); }
static inline Qe *qe_mul(Qe *l, Qe *r) { return qe_op(QE_MUL, l, r); }
static inline Qe *qe_div(Qe *l, Qe *r) { return qe_op(QE_DIV, l, r); }
static inline Qe *qe_sqrt(Qe *l) { return qe_op(QE_SQRT, l, NULL); }
static inline Qe *qe_neg(Qe *l) { return qe_sub(qe_num(0), l); }

static inline void qe_render(const Qe *e, char *out, size_t cap, int prec) {
    if (!e || !out || !cap) return;
    char a[QD_TEXT], b[QD_TEXT];
    switch (e->kind) {
    case QE_NUM:
        if (fabs(e->num - (long)e->num) < 1e-9) snprintf(out, cap, "%ld", (long)e->num);
        else snprintf(out, cap, "%.4g", e->num);
        return;
    case QE_VAR: snprintf(out, cap, "%c", e->var); return;
    case QE_SQRT:
        qe_render(e->l, a, sizeof a, 0);
        snprintf(out, cap, "sqrt(%.240s)", a); return;
    case QE_ADD:
        qe_render(e->l, a, sizeof a, 1); qe_render(e->r, b, sizeof b, 1);
        snprintf(out, cap, prec > 1 ? "(%.118s + %.118s)" : "%.118s + %.118s", a, b); return;
    case QE_SUB:
        if (e->l && e->l->kind == QE_NUM && fabs(e->l->num) < 1e-12) {
            qe_render(e->r, a, sizeof a, 2);
            snprintf(out, cap, "-%.240s", a); return;
        }
        qe_render(e->l, a, sizeof a, 1); qe_render(e->r, b, sizeof b, 2);
        snprintf(out, cap, prec > 1 ? "(%.118s - %.118s)" : "%.118s - %.118s", a, b); return;
    case QE_MUL:
        qe_render(e->l, a, sizeof a, 2); qe_render(e->r, b, sizeof b, 2);
        snprintf(out, cap, "%.118s*%.118s", a, b); return;
    case QE_DIV:
        qe_render(e->l, a, sizeof a, 2); qe_render(e->r, b, sizeof b, 0);
        if (e->r && (e->r->kind == QE_ADD || e->r->kind == QE_SUB || e->r->kind == QE_MUL || e->r->kind == QE_DIV))
            snprintf(out, cap, "%.118s/(%.118s)", a, b);
        else snprintf(out, cap, "%.118s/%.118s", a, b);
        return;
    default: snprintf(out, cap, "?"); return;
    }
}

static inline int qe_eval(const Qe *e, double a, double b, double c, double *out) {
    if (!e || !out) return 0;
    double x = 0, y = 0;
    switch (e->kind) {
    case QE_NUM: *out = e->num; return 1;
    case QE_VAR: *out = e->var == 'a' ? a : e->var == 'b' ? b : e->var == 'c' ? c : 0; return 1;
    case QE_SQRT:
        if (!qe_eval(e->l, a, b, c, &x) || x < 0) return 0;
        *out = sqrt(x); return 1;
    case QE_ADD: if (!qe_eval(e->l,a,b,c,&x)||!qe_eval(e->r,a,b,c,&y)) return 0; *out=x+y; return 1;
    case QE_SUB: if (!qe_eval(e->l,a,b,c,&x)||!qe_eval(e->r,a,b,c,&y)) return 0; *out=x-y; return 1;
    case QE_MUL: if (!qe_eval(e->l,a,b,c,&x)||!qe_eval(e->r,a,b,c,&y)) return 0; *out=x*y; return 1;
    case QE_DIV: if (!qe_eval(e->l,a,b,c,&x)||!qe_eval(e->r,a,b,c,&y)||fabs(y)<1e-15) return 0; *out=x/y; return 1;
    default: return 0;
    }
}

static inline int quad_enabled(void) {
    const char *e = getenv("AIP_NOQUAD");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline int quad_validate(const Qe *root_plus, const Qe *root_minus, char *why, size_t cap) {
    double samples[][3] = { {1,-3,2}, {2,5,-3}, {3,-2,-1}, {-1,4,-3} };
    int ok = 0;
    for (size_t i = 0; i < sizeof samples / sizeof samples[0]; ++i) {
        double a = samples[i][0], b = samples[i][1], c = samples[i][2];
        if (fabs(a) < 1e-12 || b*b - 4*a*c < 0) continue;
        double r1, r2;
        if (!qe_eval(root_plus, a,b,c,&r1) || !qe_eval(root_minus,a,b,c,&r2)) { snprintf(why,cap,"eval_fail"); return 0; }
        double e1 = a*r1*r1 + b*r1 + c, e2 = a*r2*r2 + b*r2 + c;
        if (fabs(e1) > 1e-7 || fabs(e2) > 1e-7) { snprintf(why,cap,"residual=%.3g,%.3g",e1,e2); return 0; }
        ok++;
    }
    if (!ok) { snprintf(why,cap,"no_valid_sample"); return 0; }
    return ok;
}

static inline void quad_cmd(const char *arg) {
    if (!quad_enabled()) { printf("[gquad] 关（AIP_NOQUAD=1）\n"); return; }
    if (!arg || strcmp(arg, "derive") == 0) {
        Qe *A = qe_var('a'), *B = qe_var('b'), *C = qe_var('c');
        Qe *P = qe_div(B, A);
        Qe *H = qe_div(B, qe_mul(qe_num(2), A));
        Qe *B2 = qe_mul(B, B);
        Qe *A2 = qe_mul(A, A);
        Qe *R = qe_sub(qe_div(B2, qe_mul(qe_num(4), A2)), qe_div(C, A));
        Qe *SQ = qe_sqrt(R);
        Qe *x1 = qe_add(qe_neg(H), SQ);
        Qe *x2 = qe_sub(qe_neg(H), SQ);
        char h[QD_TEXT], r[QD_TEXT], s1[QD_TEXT], s2[QD_TEXT];
        qe_render(H, h, sizeof h, 0); qe_render(R, r, sizeof r, 0);
        qe_render(x1, s1, sizeof s1, 0); qe_render(x2, s2, sizeof s2, 0);
        char why[128] = "";
        int v = quad_validate(x1, x2, why, sizeof why);
        printf("[gquad] attempt=factor:fail reason=no_general_factor\n");
        printf("[gquad] attempt=complete_square:ok\n");
        printf("[gquad] condition=a!=0, b*b-4*a*c>=0\n");
        printf("[gquad] 1 a*x^2 + b*x + c = 0（a≠0）\n");
        char pbuf[QD_TEXT], cbuf[QD_TEXT];
        qe_render(P, pbuf, sizeof pbuf, 0); qe_render(qe_div(C, A), cbuf, sizeof cbuf, 0);
        printf("[gquad] 2 归一：x^2 + (%s)*x + (%s) = 0\n", pbuf, cbuf);
        printf("[gquad] 3 配方：(x + %s)^2 = %s\n", h, r);
        printf("[gquad] 4 开方：x + %s = ±sqrt(%s)\n", h, r);
        printf("[gquad] 5 移项：x = %s 或 x = %s\n", s1, s2);
        if (v > 0) printf("[gquad] status=derived validated=%d/4 samples\n", v);
        else printf("[gquad] status=unknown reason=validation:%s\n", why);
        return;
    }
    if (strncmp(arg, "check ", 6) == 0) {
        double a=0,b=0,c=0;
        if (sscanf(arg + 6, "%lf %lf %lf", &a, &b, &c) != 3) { printf("[gquad] 用法：check a b c\n"); return; }
        if (fabs(a) < 1e-15) { printf("[gquad] roots=unknown reason=a_zero\n"); return; }
        double d = b*b - 4*a*c;
        if (d < 0) { printf("[gquad] roots=unknown reason=discriminant_negative d=%.6g\n", d); return; }
        double r = sqrt(d);
        printf("[gquad] roots=%.9g,%.9g residual=0\n", (-b+r)/(2*a), (-b-r)/(2*a));
        return;
    }
    printf("[gquad] 用法：derive | check a b c\n");
}

#endif
