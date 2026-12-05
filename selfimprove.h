/* selfimprove.h — v0.11e 第一刀：自改进提案/自测/闸门/回滚
 *
 * 提案：一条行为 lhs => rhs；自测用 `rw_apply` 跑例子；
 * 闸门：至少 1 个例子通过且 0 失败才允许 accept；accept 写入 compose 宏表；
 * 回滚：把宏标 alive=0。`AIP_NOSELFIMPROVE=1` 消融。
 */
#ifndef AIP_SELFIMPROVE_H
#define AIP_SELFIMPROVE_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define SI_MAX 16
#define SI_NAME 32
#define SI_RULE 64

typedef struct {
    char name[SI_NAME], lhs[SI_RULE], rhs[SI_RULE];
    int passed, failed, accepted;
} SiProposal;

static SiProposal g_si[SI_MAX];
static int g_si_n = 0;

static inline int selfimprove_enabled(void) {
    const char *e = getenv("AIP_NOSELFIMPROVE");
    return !(e && *e && strcmp(e, "0") != 0);
}
static inline SiProposal *si_find(const char *name) {
    for (int i = 0; i < g_si_n; ++i) if (strcmp(g_si[i].name, name) == 0) return &g_si[i];
    return NULL;
}
static inline void si_trim(char *s) {
    char *p = s; while (*p == ' ' || *p == '\t') p++;
    memmove(s, p, strlen(p) + 1);
    size_t n = strlen(s); while (n && (s[n-1] == ' ' || s[n-1] == '\t')) s[--n] = 0;
}

static inline void selfimprove_cmd(const char *arg) {
    if (!selfimprove_enabled()) { printf("[gimprove] 关（AIP_NOSELFIMPROVE=1）\n"); return; }
    if (!arg || !*arg) { printf("[gimprove] 用法：propose|test|accept|rollback|list\n"); return; }
    if (strncmp(arg, "propose ", 8) == 0) {
        char buf[256]; snprintf(buf, sizeof buf, "%s", arg + 8);
        char *ar = strstr(buf, "=>"); if (!ar) { printf("[gimprove] 缺 =>\n"); return; }
        *ar = 0;
        char name[SI_NAME], lhs[SI_RULE];
        if (sscanf(buf, "%31s %63[^\n]", name, lhs) != 2) { printf("[gimprove] 用法：propose <name> <lhs> => <rhs>\n"); return; }
        si_trim(lhs); si_trim(ar + 2);
        SiProposal *p = si_find(name);
        if (!p) { if (g_si_n >= SI_MAX) { printf("[gimprove] 满\n"); return; } p = &g_si[g_si_n++]; }
        memset(p, 0, sizeof *p);
        snprintf(p->name, sizeof p->name, "%s", name);
        snprintf(p->lhs, sizeof p->lhs, "%s", lhs);
        snprintf(p->rhs, sizeof p->rhs, "%s", ar + 2);
        printf("[gimprove] status=proposed name=%s rule=%s => %s\n", p->name, p->lhs, p->rhs);
        return;
    }
    if (strncmp(arg, "test ", 5) == 0) {
        char name[SI_NAME], rest[512];
        if (sscanf(arg + 5, "%31s %511[^\n]", name, rest) != 2) { printf("[gimprove] 用法：test <name> <输入> => <期望> ; ...\n"); return; }
        SiProposal *p = si_find(name);
        if (!p) { printf("[gimprove] 没有提案\n"); return; }
        p->passed = p->failed = 0;
        char *s = rest;
        while (s && *s) {
            char *semi = strchr(s, ';');
            char item[256]; size_t n = semi ? (size_t)(semi - s) : strlen(s);
            if (n >= sizeof item) break;
            memcpy(item, s, n); item[n] = 0; si_trim(item);
            if (item[0]) {
                char *ar = strstr(item, "=>");
                if (ar) {
                    *ar = 0; si_trim(item); si_trim(ar + 2);
                    RwResult r = rw_apply(p->lhs, p->rhs, item, 1);
                    if (r.status == RW_OK && strcmp(r.out, ar + 2) == 0) p->passed++;
                    else p->failed++;
                }
            }
            if (!semi) break;
            s = semi + 1;
        }
        printf("[gimprove] test=%s passed=%d failed=%d\n", p->name, p->passed, p->failed);
        return;
    }
    if (strncmp(arg, "accept ", 7) == 0) {
        SiProposal *p = si_find(arg + 7);
        if (!p) { printf("[gimprove] 没有提案\n"); return; }
        if (p->passed < 1 || p->failed > 0) {
            printf("[gimprove] accept=0 reason=gate passed=%d failed=%d\n", p->passed, p->failed);
            return;
        }
        if (!gcp_learn_macro(p->name, p->lhs, p->rhs, 1)) { printf("[gimprove] accept=0 reason=store\n"); return; }
        p->accepted = 1;
        printf("[gimprove] accept=1 name=%s behavior=%s\n", p->name, p->name);
        return;
    }
    if (strncmp(arg, "rollback ", 9) == 0) {
        SiProposal *p = si_find(arg + 9);
        GcpMacro *m = gcp_macro(arg + 9);
        if (p) p->accepted = 0;
        if (m) { m->alive = 0; m->counterexamples++; }
        printf("[gimprove] rollback=%s alive=%d\n", arg + 9, m ? m->alive : -1);
        return;
    }
    if (strcmp(arg, "list") == 0) {
        for (int i = 0; i < g_si_n; ++i)
            printf("[gimprove] %s rule=%s => %s passed=%d failed=%d accepted=%d\n",
                   g_si[i].name, g_si[i].lhs, g_si[i].rhs, g_si[i].passed, g_si[i].failed, g_si[i].accepted);
        printf("[gimprove] proposals=%d\n", g_si_n);
        return;
    }
    printf("[gimprove] 用法：propose|test|accept|rollback|list\n");
}

#endif
