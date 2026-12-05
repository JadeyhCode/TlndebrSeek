/* fol.h — v0.11b 第一刀：命题子句归结（一阶变量留后）
 *
 * 语法：::gfol prove <goal> | <clause> ; <clause> ...
 *   clause 例：P v ~Q；goal 例：Q
 * 引擎把 ~goal 加进子句集，做二元归结；空子句 => proved，否则 unknown(原因)。
 * 不伪造证明；步骤记录 resolvent。`AIP_NOFOL=1` 消融。
 */
#ifndef AIP_FOL_H
#define AIP_FOL_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define FOL_MAXC 128
#define FOL_MAXL 8
#define FOL_LEN 48
#define FOL_STEPS 32

typedef struct { int n; char lit[FOL_MAXL][FOL_LEN]; } FolClause;
typedef struct {
    int status;          /* 1 proved, 0 unknown */
    int nclauses, steps;
    char reason[32];
    char step[FOL_STEPS][160];
} FolResult;

static inline int fol_enabled(void) {
    const char *e = getenv("AIP_NOFOL");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline void fol_trim(char *s) {
    char *p = s; while (*p == ' ' || *p == '\t') p++;
    memmove(s, p, strlen(p) + 1);
    size_t n = strlen(s); while (n && (s[n-1] == ' ' || s[n-1] == '\t')) s[--n] = 0;
}

static inline int fol_addlit(FolClause *c, const char *lit) {
    if (!c || !lit || !*lit || c->n >= FOL_MAXL) return 0;
    char b[FOL_LEN]; snprintf(b, sizeof b, "%s", lit); fol_trim(b);
    if (!b[0]) return 0;
    for (int i = 0; i < c->n; ++i) if (strcmp(c->lit[i], b) == 0) return 1;
    if (!strcmp(b, "~") || !strcmp(b, "v")) return 0;
    snprintf(c->lit[c->n++], FOL_LEN, "%s", b);
    return 1;
}

static inline int fol_parse_clause(const char *s, FolClause *c) {
    memset(c, 0, sizeof *c);
    char buf[512]; snprintf(buf, sizeof buf, "%s", s);
    char *save = buf;
    while (save && *save && c->n < FOL_MAXL) {
        char *v = strchr(save, 'v');   /* 小写 v 作为析取 */
        char item[FOL_LEN]; size_t n = v ? (size_t)(v - save) : strlen(save);
        if (n >= sizeof item) return 0;
        memcpy(item, save, n); item[n] = 0; fol_trim(item);
        if (item[0] && !fol_addlit(c, item)) return 0;
        if (!v) break;
        save = v + 1;
    }
    return c->n > 0;
}

static inline int fol_is_complement(const char *a, const char *b) {
    if (a[0] == '~' && b[0] != '~') return strcmp(a + 1, b) == 0;
    if (b[0] == '~' && a[0] != '~') return strcmp(b + 1, a) == 0;
    return 0;
}

static inline int fol_same(const FolClause *a, const FolClause *b) {
    if (a->n != b->n) return 0;
    for (int i = 0; i < a->n; ++i) {
        int hit = 0;
        for (int j = 0; j < b->n; ++j) if (strcmp(a->lit[i], b->lit[j]) == 0) { hit = 1; break; }
        if (!hit) return 0;
    }
    return 1;
}

static inline int fol_has(const FolClause *c, const char *lit) {
    for (int i = 0; i < c->n; ++i) if (strcmp(c->lit[i], lit) == 0) return 1;
    return 0;
}

static inline int fol_resolve(const FolClause *a, int ai, const FolClause *b, int bi, FolClause *out) {
    memset(out, 0, sizeof *out);
    for (int i = 0; i < a->n; ++i) if (i != ai) fol_addlit(out, a->lit[i]);
    for (int j = 0; j < b->n; ++j) if (j != bi) {
        if (fol_has(out, b->lit[j])) continue;
        /* 消去互补/重复后再加；含互补则重言式，丢弃 */
        const char *x = b->lit[j];
        char comp[FOL_LEN];
        if (x[0] == '~') snprintf(comp, sizeof comp, "%s", x + 1);
        else snprintf(comp, sizeof comp, "~%s", x);
        if (fol_has(out, comp)) return 0;   /* tautology */
        if (!fol_addlit(out, x)) return 0;
    }
    return 1;
}

static inline void fol_cmd(const char *arg) {
    if (!fol_enabled()) { printf("[gfol] 关（AIP_NOFOL=1）\n"); return; }
    if (!arg || strncmp(arg, "prove ", 6) != 0) {
        printf("[gfol] 用法：prove <goal> | <clause> ; <clause> ...\n"); return;
    }
    char buf[1024]; snprintf(buf, sizeof buf, "%s", arg + 6);
    char *bar = strchr(buf, '|');
    if (!bar) { printf("[gfol] 缺 |\n"); return; }
    *bar = 0;
    char goal[FOL_LEN]; snprintf(goal, sizeof goal, "%.47s", buf); fol_trim(goal);
    if (!goal[0]) { printf("[gfol] goal 为空\n"); return; }
    FolClause clauses[FOL_MAXC]; int nc = 0;
    char *s = bar + 1;
    while (s && *s && nc < FOL_MAXC) {
        char *semi = strchr(s, ';'); char item[512];
        size_t n = semi ? (size_t)(semi - s) : strlen(s);
        if (n >= sizeof item) break;
        memcpy(item, s, n); item[n] = 0; fol_trim(item);
        if (item[0]) {
            FolClause c;
            if (fol_parse_clause(item, &c)) clauses[nc++] = c;
        }
        if (!semi) break;
        s = semi + 1;
    }
    if (!nc) { printf("[gfol] 没有前提子句\n"); return; }
    /* 加 ~goal */
    FolClause neg; memset(&neg, 0, sizeof neg);
    char ng[FOL_LEN]; snprintf(ng, sizeof ng, "~%s", goal);
    if (!fol_addlit(&neg, ng)) { printf("[gfol] goal 无法取反\n"); return; }
    clauses[nc++] = neg;
    FolResult r; memset(&r, 0, sizeof r);
    r.nclauses = nc;
    int head = 0;
    for (int i = 0; i < nc; ++i) if (clauses[i].n == 0) { r.status = 1; break; }
    while (!r.status && head < nc && nc < FOL_MAXC && r.steps < FOL_STEPS) {
        FolClause a = clauses[head++];
        for (int j = 0; j < nc && !r.status; ++j) {
            FolClause b = clauses[j];
            for (int ai = 0; ai < a.n && !r.status; ++ai)
                for (int bi = 0; bi < b.n; ++bi) {
                    if (!fol_is_complement(a.lit[ai], b.lit[bi])) continue;
                    FolClause res;
                    if (!fol_resolve(&a, ai, &b, bi, &res)) continue;
                    int seen = 0;
                    for (int k = 0; k < nc; ++k) if (fol_same(&clauses[k], &res)) { seen = 1; break; }
                    if (seen) continue;
                    if (res.n == 0) {
                        r.status = 1;
                        snprintf(r.step[r.steps++], sizeof r.step[0], "空子句：resolvent(%d,%d)", head-1, j);
                        break;
                    }
                    if (nc < FOL_MAXC) {
                        clauses[nc] = res;
                        snprintf(r.step[r.steps++], sizeof r.step[0], "C%d + C%d -> C%d", head-1, j, nc);
                        nc++; r.nclauses = nc;
                    }
                    break;
                }
        }
    }
    if (!r.status) snprintf(r.reason, sizeof r.reason, "%s", r.steps >= FOL_STEPS ? "budget" : "no_contradiction");
    printf("[gfol] status=%s clauses=%d steps=%d%s%s\n", r.status ? "proved" : "unknown",
           r.nclauses, r.steps, r.status ? "" : " reason=", r.status ? "" : r.reason);
    for (int i = 0; i < r.steps; ++i) printf("[gfol] step %d: %s\n", i + 1, r.step[i]);
}

#endif
