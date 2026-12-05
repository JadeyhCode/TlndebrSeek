/* induce.h — v0.11c 第一刀：从正/反例归纳布尔合取规则
 *
 * 输入：::glearn induce Q | + f1,f2 ; + f1,f3 ; - f1
 * 每个例子是一组特征；找最小合取（特征/负特征），覆盖全部正例且不含反例。
 * 找不到一致规则 => unknown(no_consistent_hypothesis)，不硬猜。
 * `AIP_NOLEARN=1` 消融。
 */
#ifndef AIP_INDUCE_H
#define AIP_INDUCE_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define IL_MAX_EX 32
#define IL_MAX_F 12
#define IL_LEN 24

typedef struct { int n; char f[IL_MAX_F][IL_LEN]; } IlEx;
typedef struct {
    IlEx pos[IL_MAX_EX], neg[IL_MAX_EX];
    int np, nn;
    char feat[IL_MAX_F][IL_LEN]; int nf;
} IlData;

static inline int learn_enabled(void) {
    const char *e = getenv("AIP_NOLEARN");
    return !(e && *e && strcmp(e, "0") != 0);
}
static inline void il_trim(char *s) {
    char *p = s; while (*p == ' ' || *p == '\t') p++;
    memmove(s, p, strlen(p) + 1);
    size_t n = strlen(s); while (n && (s[n-1] == ' ' || s[n-1] == '\t')) s[--n] = 0;
}
static inline int il_has(const IlEx *e, const char *f) {
    for (int i = 0; i < e->n; ++i) if (strcmp(e->f[i], f) == 0) return 1;
    return 0;
}
static inline int il_feat(IlData *d, const char *f) {
    for (int i = 0; i < d->nf; ++i) if (strcmp(d->feat[i], f) == 0) return i;
    if (d->nf >= IL_MAX_F) return -1;
    snprintf(d->feat[d->nf], IL_LEN, "%s", f);
    return d->nf++;
}
static inline int il_ex(const char *s, IlEx *e, IlData *d) {
    memset(e, 0, sizeof *e);
    char buf[256]; snprintf(buf, sizeof buf, "%s", s); il_trim(buf);
    char *p = buf;
    while (*p && e->n < IL_MAX_F) {
        char *comma = strchr(p, ','); char item[IL_LEN];
        size_t n = comma ? (size_t)(comma - p) : strlen(p);
        if (n >= sizeof item) return 0;
        memcpy(item, p, n); item[n] = 0; il_trim(item);
        if (item[0]) { il_feat(d, item); snprintf(e->f[e->n++], IL_LEN, "%s", item); }
        if (!comma) break;
        p = comma + 1;
    }
    return e->n > 0;
}
static inline int il_covers(const IlEx *e, const char *f, int sign) {
    int has = il_has(e, f);
    return sign > 0 ? has : !has;
}
static inline int il_consistent(const IlData *d, const char *f, int sign) {
    for (int i = 0; i < d->np; ++i) if (!il_covers(&d->pos[i], f, sign)) return 0;
    for (int i = 0; i < d->nn; ++i) if (il_covers(&d->neg[i], f, sign)) return 0;
    return 1;
}

static inline int il_find(const IlData *d, char *out, size_t cap,
                          int fi[2], int sg[2], int *nl) {
    if (nl) *nl = 0;
    for (int i = 0; i < d->nf; ++i)
        for (int sign = 1; sign >= -1; sign -= 2)
            if (il_consistent(d, d->feat[i], sign)) {
                snprintf(out, cap, "%s%s(x)", sign < 0 ? "not " : "", d->feat[i]);
                if (fi) fi[0] = i;
                if (sg) sg[0] = sign;
                if (nl) *nl = 1;
                return 1;
            }
    for (int i = 0; i < d->nf; ++i)
        for (int si = 1; si >= -1; si -= 2)
            for (int j = 0; j < d->nf; ++j) {
                if (j == i) continue;
                for (int sj = 1; sj >= -1; sj -= 2) {
                    int ok = 1;
                    for (int p = 0; p < d->np && ok; ++p)
                        if (!il_covers(&d->pos[p], d->feat[i], si) || !il_covers(&d->pos[p], d->feat[j], sj)) ok = 0;
                    for (int q = 0; q < d->nn && ok; ++q)
                        if (il_covers(&d->neg[q], d->feat[i], si) && il_covers(&d->neg[q], d->feat[j], sj)) ok = 0;
                    if (ok) {
                        snprintf(out, cap, "%s%s(x), %s%s(x)",
                                 si < 0 ? "not " : "", d->feat[i], sj < 0 ? "not " : "", d->feat[j]);
                        if (fi) { fi[0] = i; fi[1] = j; }
                        if (sg) { sg[0] = si; sg[1] = sj; }
                        if (nl) *nl = 2;
                        return 1;
                    }
                }
            }
    return 0;
}

static inline int il_parse(const char *text, IlData *d) {
    memset(d, 0, sizeof *d);
    const char *s = text;
    while (s && *s) {
        const char *semi = strchr(s, ';'); char item[256];
        size_t n = semi ? (size_t)(semi - s) : strlen(s);
        if (n >= sizeof item) break;
        memcpy(item, s, n); item[n] = 0; il_trim(item);
        if (item[0] == '+' || item[0] == '-') {
            int sign = item[0] == '+';
            IlEx e;
            if (il_ex(item + 1, &e, d)) {
                if (sign && d->np < IL_MAX_EX) d->pos[d->np++] = e;
                if (!sign && d->nn < IL_MAX_EX) d->neg[d->nn++] = e;
            }
        }
        if (!semi) break;
        s = semi + 1;
    }
    return d->np > 0;
}

static inline void learn_cmd(const char *arg) {
    if (!learn_enabled()) { printf("[glearn] 关（AIP_NOLEARN=1）\n"); return; }
    int curve = 0;
    if (arg && strncmp(arg, "induce ", 7) == 0) curve = 0;
    else if (arg && strncmp(arg, "curve ", 6) == 0) curve = 1;
    else { printf("[glearn] 用法：induce|curve <谓词> | + f1,f2 ; - f1\n"); return; }
    const char *q = arg + (curve ? 6 : 7);
    char buf[1024]; snprintf(buf, sizeof buf, "%s", q);
    char *bar = strchr(buf, '|'); if (!bar) { printf("[glearn] 缺 |\n"); return; }
    *bar = 0;
    char pred[IL_LEN]; snprintf(pred, sizeof pred, "%.23s", buf); il_trim(pred);
    IlData d;
    if (!il_parse(bar + 1, &d)) { printf("[glearn] 没有正例\n"); return; }

    if (!curve) {
        char rule[128];
        if (!il_find(&d, rule, sizeof rule, NULL, NULL, NULL)) {
            printf("[glearn] status=unknown reason=no_consistent_hypothesis pos=%d neg=%d\n", d.np, d.nn);
            return;
        }
        printf("[glearn] status=induced pred=%s rule=%s(x) :- %s\n", pred, pred, rule);
        printf("[glearn] pos=%d neg=%d\n", d.np, d.nn);
        return;
    }

    /* 学习曲线：只给前 k 个正例，看规则/训练准确率怎么收敛 */
    for (int k = 1; k <= d.np; ++k) {
        IlData sub = d; sub.np = k;
        char rule[128]; int fi[2] = {0,0}, si[2] = {1,1}, nl = 0;
        int have = il_find(&sub, rule, sizeof rule, fi, si, &nl);
        int correct = 0, total = d.np + d.nn;
        if (have) {
            for (int i = 0; i < d.np; ++i) {
                int ok = 1;
                for (int l = 0; l < nl; ++l) if (!il_covers(&d.pos[i], d.feat[fi[l]], si[l])) ok = 0;
                if (ok) correct++;
            }
            for (int i = 0; i < d.nn; ++i) {
                int all = 1;
                for (int l = 0; l < nl; ++l) if (!il_covers(&d.neg[i], d.feat[fi[l]], si[l])) all = 0;
                if (!all) correct++;
            }
        }
        printf("[glearn] curve k=%d rule=%s acc=%.2f\n", k, have ? rule : "none",
               total ? (double)correct / total : 0.0);
    }
}

#endif