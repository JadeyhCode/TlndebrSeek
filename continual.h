/* continual.h — v0.10d 第一刀：带版本/来源/回滚的持续学习事实（内存内）
 *
 * 不覆盖旧值：revise 追加新版本并把旧版本标 inactive；rollback 撤回最近版本、恢复上一版。
 * 盲测：学新事实不破坏旧推理、可回滚、来源可追。
 * `AIP_NOCONT=1` 消融。
 */
#ifndef AIP_CONTINUAL_H
#define AIP_CONTINUAL_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdint.h>

#define CT_MAX_FACTS 32
#define CT_MAX_VERS  8
#define CT_NAME 64

typedef struct {
    char val[CT_NAME];
    char source[CT_NAME];
    uint64_t tick;
    int active;
} CtVersion;

typedef struct {
    char s[CT_NAME], r[CT_NAME];
    int nvers;
    CtVersion v[CT_MAX_VERS];
} CtFact;

typedef struct {
    CtFact facts[CT_MAX_FACTS];
    int nfacts;
    uint64_t tick;
    int calib_n;
    double calib_err;
} CtStore;

static CtStore g_ct;

static inline int cont_enabled(void) {
    const char *e = getenv("AIP_NOCONT");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline CtFact *ct_fact(const char *s, const char *r) {
    for (int i = 0; i < g_ct.nfacts; ++i)
        if (strcmp(g_ct.facts[i].s, s) == 0 && strcmp(g_ct.facts[i].r, r) == 0)
            return &g_ct.facts[i];
    return NULL;
}

static inline CtFact *ct_fact_new(const char *s, const char *r) {
    CtFact *f = ct_fact(s, r);
    if (f || g_ct.nfacts >= CT_MAX_FACTS) return f;
    f = &g_ct.facts[g_ct.nfacts++];
    memset(f, 0, sizeof *f);
    snprintf(f->s, CT_NAME, "%s", s);
    snprintf(f->r, CT_NAME, "%s", r);
    return f;
}

static inline int ct_revise(const char *s, const char *r, const char *val, const char *source) {
    if (!s || !r || !val || !*val || !source) return 0;
    CtFact *f = ct_fact_new(s, r);
    if (!f || f->nvers >= CT_MAX_VERS) return 0;
    for (int i = 0; i < f->nvers; ++i) f->v[i].active = 0;   /* 不覆盖旧值，但只让最新版生效 */
    f->v[f->nvers].tick = ++g_ct.tick;
    snprintf(f->v[f->nvers].val, CT_NAME, "%s", val);
    snprintf(f->v[f->nvers].source, CT_NAME, "%s", source);
    f->v[f->nvers].active = 1;
    f->nvers++;
    return 1;
}

static inline int ct_rollback(const char *s, const char *r) {
    CtFact *f = ct_fact(s, r);
    if (!f || f->nvers <= 0) return 0;
    f->v[f->nvers - 1].active = 0;
    f->nvers--;
    if (f->nvers > 0) f->v[f->nvers - 1].active = 1;
    return 1;
}

static inline const CtVersion *ct_current(const char *s, const char *r) {
    CtFact *f = ct_fact(s, r);
    if (!f) return NULL;
    for (int i = f->nvers - 1; i >= 0; --i) if (f->v[i].active) return &f->v[i];
    return NULL;
}

static inline void ct_cmd(const char *arg) {
    if (!cont_enabled()) { printf("[gcont] 关（AIP_NOCONT=1）\n"); return; }
    if (!arg || !*arg) {
        printf("[gcont] 用法：add <s> <r> <val> [source=..] | query <s> <r> | history <s> <r> | rollback <s> <r> | stats\n");
        return;
    }
    if (strncmp(arg, "add ", 4) == 0) {
        char s[CT_NAME], r[CT_NAME], val[CT_NAME], src[CT_NAME] = "user";
        int n = sscanf(arg + 4, "%63s %63s %63s %63s", s, r, val, src);
        if (n < 3) { printf("[gcont] 用法：add <s> <r> <val> [source]\n"); return; }
        if (strncmp(src, "source=", 7) == 0) memmove(src, src + 7, strlen(src + 7) + 1);
        if (!ct_revise(s, r, val, src)) { printf("[gcont] 拒绝（满/空）\n"); return; }
        const CtVersion *v = ct_current(s, r);
        printf("[gcont] added %s %s=%s v=%d source=%s\n", s, r, v->val,
               ct_fact(s, r)->nvers, v->source);
        return;
    }
    if (strncmp(arg, "query ", 6) == 0) {
        char s[CT_NAME], r[CT_NAME];
        if (sscanf(arg + 6, "%63s %63s", s, r) != 2) { printf("[gcont] 用法：query <s> <r>\n"); return; }
        const CtVersion *v = ct_current(s, r);
        if (!v) { printf("[gcont] query=none\n"); return; }
        printf("[gcont] query=%s v=%d source=%s tick=%llu\n", v->val,
               ct_fact(s, r)->nvers, v->source, (unsigned long long)v->tick);
        return;
    }
    if (strncmp(arg, "history ", 8) == 0) {
        char s[CT_NAME], r[CT_NAME];
        if (sscanf(arg + 8, "%63s %63s", s, r) != 2) { printf("[gcont] 用法：history <s> <r>\n"); return; }
        CtFact *f = ct_fact(s, r);
        if (!f) { printf("[gcont] history=0\n"); return; }
        for (int i = 0; i < f->nvers; ++i)
            printf("[gcont] v%d %s=%s source=%s active=%d\n", i + 1, r, f->v[i].val,
                   f->v[i].source, f->v[i].active);
        printf("[gcont] history=%d\n", f->nvers);
        return;
    }
    if (strncmp(arg, "rollback ", 9) == 0) {
        char s[CT_NAME], r[CT_NAME];
        if (sscanf(arg + 9, "%63s %63s", s, r) != 2) { printf("[gcont] 用法：rollback <s> <r>\n"); return; }
        if (!ct_rollback(s, r)) { printf("[gcont] rollback=0\n"); return; }
        const CtVersion *v = ct_current(s, r);
        printf("[gcont] rollback=1 current=%s v=%d\n", v ? v->val : "(none)",
               ct_fact(s, r)->nvers);
        return;
    }
    if (strncmp(arg, "calib ", 6) == 0) {
        int conf = 0, correct = 0;
        if (sscanf(arg + 6, "%d %d", &conf, &correct) != 2 || conf < 0 || conf > 100 || (correct != 0 && correct != 1)) {
            printf("[gcont] 用法：calib <0-100> <0|1>\n"); return;
        }
        double e = (conf / 100.0) - (double)correct;
        if (e < 0) e = -e;
        g_ct.calib_n++; g_ct.calib_err += e;
        printf("[gcont] calib n=%d ece=%.4f\n", g_ct.calib_n, g_ct.calib_err / g_ct.calib_n);
        return;
    }
    if (strcmp(arg, "metrics") == 0) {
        printf("[gcont] facts=%d calib_n=%d ece=%.4f\n", g_ct.nfacts, g_ct.calib_n,
               g_ct.calib_n ? g_ct.calib_err / g_ct.calib_n : 0.0);
        return;
    }
    if (strcmp(arg, "stats") == 0) {
        printf("[gcont] facts=%d tick=%llu\n", g_ct.nfacts, (unsigned long long)g_ct.tick);
        return;
    }
    printf("[gcont] 未知子命令\n");
}

#endif
