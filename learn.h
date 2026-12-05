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

static inline void learn_cmd(const char *arg) {
    if (!learn_enabled()) { printf("[glearn] 关（AIP_NOLEARN=1）\n"); return; }
    if (!arg || strncmp(arg, "induce ", 7) != 0) {
        printf("[glearn] 用法：induce <谓词> | + f1,f2 ; - f1\n"); return;
    }
    char buf[1024]; snprintf(buf, sizeof buf, "%s", arg + 7);
    char *bar = strchr(buf, '|'); if (!bar) { printf("[glearn] 缺 |\n"); return; }
    *bar = 0;
    char pred[IL_LEN]; snprintf(pred, sizeof pred, "%.23s", buf); il_trim(pred);
    IlData d; memset(&d, 0, sizeof d);
    char *s = bar + 1;
    while (s && *s) {
        char *semi = strchr(s, ';'); char item[256];
        size_t n = semi ? (size_t)(semi - s) : strlen(s);
        if (n >= sizeof item) break;
        memcpy(item, s, n); item[n] = 0; il_trim(item);
        if (item[0] == '+' || item[0] == '-') {
            int sign = item[0] == '+';
            IlEx e;
            if (il_ex(item + 1, &e, &d)) {
                if (sign && d.np < IL_MAX_EX) d.pos[d.np++] = e;
                if (!sign && d.nn < IL_MAX_EX) d.neg[d.nn++] = e;
            }
        }
        if (!semi) break;
        s = semi + 1;
    }
    if (!d.np) { printf("[glearn] 没有正例\n"); return; }
    /* 先试单 literal */
    for (int i = 0; i < d.nf; ++i)
        for (int sign = 1; sign >= -1; sign -= 2)
            if (il_consistent(&d, d.feat[i], sign)) {
                printf("[glearn] status=induced pred=%s rule=%s(x) :- %s%s(x)\n",
                       pred, pred, sign < 0 ? "not " : "", d.feat[i]);
                printf("[glearn] pos=%d neg=%d literals=1\n", d.np, d.nn);
                return;
            }
    /* 两个 literal 的合取 */
    for (int i = 0; i < d.nf; ++i)
        for (int si = 1; si >= -1; si -= 2)
            for (int j = 0; j < d.nf; ++j) {
                if (j == i) continue;
                for (int sj = 1; sj >= -1; sj -= 2) {
                    int ok = 1;
                    for (int p = 0; p < d.np && ok; ++p)
                        if (!il_covers(&d.pos[p], d.feat[i], si) || !il_covers(&d.pos[p], d.feat[j], sj)) ok = 0;
                    for (int q = 0; q < d.nn && ok; ++q)
                        if (il_covers(&d.neg[q], d.feat[i], si) && il_covers(&d.neg[q], d.feat[j], sj)) ok = 0;
                    if (ok) {
                        printf("[glearn] status=induced pred=%s rule=%s(x) :- %s%s(x), %s%s(x)\n",
                               pred, pred, si < 0 ? "not " : "", d.feat[i], sj < 0 ? "not " : "", d.feat[j]);
                        printf("[glearn] pos=%d neg=%d literals=2\n", d.np, d.nn);
                        return;
                    }
                }
            }
    printf("[glearn] status=unknown reason=no_consistent_hypothesis pos=%d neg=%d\n", d.np, d.nn);
}

#endif
