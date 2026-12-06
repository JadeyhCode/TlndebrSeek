/* grammar.h — v0.11a：小型 CFG 编码/识别（递归图表，无 epsilon/无左递归）
 *
 * ::ggrammar parse <规则;...> | <句子>
 * 规则：S -> NP VP ; NP -> Det N ; Det -> the ; N -> cat ; VP -> V NP ; V -> sees
 * 输出 parse=1 起止跨度；失败 parse=0。`AIP_NOGRAM=1` 消融。
 */
#ifndef AIP_GRAMMAR_H
#define AIP_GRAMMAR_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <ctype.h>

#define GR_MAX 16
#define GR_TOK 8
#define GR_LEN 24

typedef struct { char lhs[GR_LEN], rhs[3][GR_LEN]; int nrhs; } GRule;
typedef struct { GRule r[GR_MAX]; int nr; char tok[GR_TOK][GR_LEN]; int nt; } GStore;
static GStore g_gr;
static signed char g_memo[GR_MAX][GR_TOK][GR_TOK + 1];

static inline int grammar_enabled(void) {
    const char *e = getenv("AIP_NOGRAM");
    return !(e && *e && strcmp(e, "0") != 0);
}
static inline void gr_trim(char *s) {
    char *p = s; while (*p == ' ' || *p == '\t') p++;
    memmove(s, p, strlen(p) + 1);
    size_t n = strlen(s); while (n && (s[n-1] == ' ' || s[n-1] == '\t')) s[--n] = 0;
}
static inline int gr_nt(const char *s) {
    for (int i = 0; i < GR_MAX; ++i) if (g_gr.r[i].lhs[0] && strcmp(g_gr.r[i].lhs, s) == 0) return i;
    return -1;
}
static inline int gr_token_index(const char *s) {
    for (int i = 0; i < g_gr.nt; ++i) if (strcmp(g_gr.tok[i], s) == 0) return i;
    return -1;
}
static inline int gr_is_term(const char *s) {
    return s[0] && islower((unsigned char)s[0]);
}

static inline int gr_parse(const char *sym, int i, int j, int depth) {
    if (depth > 16 || i >= j) return 0;
    int si = -1;
    for (int r = 0; r < g_gr.nr; ++r) if (strcmp(g_gr.r[r].lhs, sym) == 0) { si = r; break; }
    if (si < 0) return 0;
    if (g_memo[si][i][j] >= 0) return g_memo[si][i][j];
    g_memo[si][i][j] = 0;
    for (int r = 0; r < g_gr.nr; ++r) {
        GRule *u = &g_gr.r[r];
        if (strcmp(u->lhs, sym) != 0) continue;
        if (u->nrhs == 1 && j == i + 1) {
            if (strcmp(u->rhs[0], g_gr.tok[i]) == 0) { g_memo[si][i][j] = 1; return 1; }
            if (!gr_is_term(u->rhs[0]) && gr_parse(u->rhs[0], i, j, depth + 1)) { g_memo[si][i][j] = 1; return 1; }
        }
        if (u->nrhs == 2 && j > i + 1) {
            for (int k = i + 1; k < j; ++k)
                if (gr_parse(u->rhs[0], i, k, depth + 1) && gr_parse(u->rhs[1], k, j, depth + 1)) {
                    g_memo[si][i][j] = 1; return 1;
                }
        }
    }
    return 0;
}

static inline void grammar_cmd(const char *arg) {
    if (!grammar_enabled()) { printf("[ggrammar] 关（AIP_NOGRAM=1）\n"); return; }
    if (!arg || strncmp(arg, "parse ", 6) != 0) {
        printf("[ggrammar] 用法：parse <规则;...> | <句子>\n"); return;
    }
    char buf[1024]; snprintf(buf, sizeof buf, "%s", arg + 6);
    char *bar = strchr(buf, '|'); if (!bar) { printf("[ggrammar] 缺 |\n"); return; }
    *bar = 0;
    memset(&g_gr, 0, sizeof g_gr);
    char *s = buf;
    while (s && *s && g_gr.nr < GR_MAX) {
        char *semi = strchr(s, ';'); char item[256];
        size_t n = semi ? (size_t)(semi - s) : strlen(s);
        if (n >= sizeof item) break;
        memcpy(item, s, n); item[n] = 0; gr_trim(item);
        if (item[0]) {
            char *ar = strstr(item, "->");
            if (ar) {
                *ar = 0; gr_trim(item); gr_trim(ar + 2);
                GRule *r = &g_gr.r[g_gr.nr++];
                snprintf(r->lhs, GR_LEN, "%s", item);
                char *p = ar + 2;
                while (*p && r->nrhs < 3) {
                    while (*p == ' ') p++;
                    if (!*p) break;
                    int k = 0;
                    while (*p && *p != ' ' && k < GR_LEN - 1) r->rhs[r->nrhs][k++] = *p++;
                    r->rhs[r->nrhs][k] = 0; r->nrhs++;
                }
            }
        }
        if (!semi) break;
        s = semi + 1;
    }
    char sent[1024]; snprintf(sent, sizeof sent, "%s", bar + 1);
    char *p = sent;
    while (*p && g_gr.nt < GR_TOK) {
        while (*p == ' ') p++;
        if (!*p) break;
        int k = 0;
        while (*p && *p != ' ' && k < GR_LEN - 1) g_gr.tok[g_gr.nt][k++] = *p++;
        g_gr.tok[g_gr.nt][k] = 0; g_gr.nt++;
    }
    memset(g_memo, -1, sizeof g_memo);
    int ok = gr_parse("S", 0, g_gr.nt, 0);
    printf("[ggrammar] parse=%d tokens=%d rules=%d\n", ok, g_gr.nt, g_gr.nr);
}

#endif
