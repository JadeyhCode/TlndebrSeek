/* search.h — v0.10a 第五刀：有界重写搜索（只读，不改旧行为）
 *
 * 输入一串**用户给的**重写规则，BFS 找从 start 到 goal 的最短路径：
 *   ::gsearch run <start> => <goal> | <lhs> => <rhs> ; <lhs2> => <rhs2> [depth=N] [budget=N]
 * 规则就是 rw.h 的线性行为；达到深度/节点预算仍无解 => found=0 reason=budget。
 * `AIP_NOSEARCH=1` 消融。
 */
#ifndef AIP_SEARCH_H
#define AIP_SEARCH_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "rw.h"
#include "compose.h"

#define GS_MAX_RULES 8
#define GS_MAX_NODES 256
#define GS_MAX_DEPTH 8
#define GS_TEXT 256

typedef struct { char lhs[GS_TEXT], rhs[GS_TEXT]; } GsRule;
typedef struct { char state[GS_TEXT]; int depth, parent; char via[GS_TEXT]; } GsNode;
typedef struct {
    int found, depth, nodes, reason_budget;
    char goal[GS_TEXT];
    char path[GS_MAX_DEPTH + 1][GS_TEXT];
} GsResult;

static inline int search_enabled(void) {
    const char *e = getenv("AIP_NOSEARCH");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline void gs_copy(char *d, size_t cap, const char *s) {
    if (!d || cap == 0) return;
    if (!s) { d[0] = 0; return; }
    size_t n = strlen(s); if (n >= cap) n = cap - 1;
    memcpy(d, s, n); d[n] = 0;
}

static inline void gs_trim(char *s) {
    if (!s) return;
    size_t n = strlen(s);
    while (n > 0 && (s[n-1] == ' ' || s[n-1] == '\t')) s[--n] = 0;
    while (*s == ' ' || *s == '\t') memmove(s, s + 1, strlen(s));
}

static inline GsResult gsearch_run(const char *start, const char *goal,
                                   GsRule *rules, int nrules, int maxdepth, int budget) {
    GsResult r; memset(&r, 0, sizeof r);
    gs_copy(r.goal, sizeof r.goal, goal);
    if (!start || !*start || !goal || !*goal || nrules <= 0) return r;
    if (maxdepth < 1) maxdepth = 1;
    if (maxdepth > GS_MAX_DEPTH) maxdepth = GS_MAX_DEPTH;
    if (budget < 1 || budget > GS_MAX_NODES) budget = GS_MAX_NODES;
    GsNode q[GS_MAX_NODES];
    int head = 0, tail = 0;
    gs_copy(q[tail].state, GS_TEXT, start);
    q[tail].depth = 0; q[tail].parent = -1; q[tail].via[0] = 0;
    tail++;
    while (head < tail) {
        GsNode cur = q[head];
        if (strcmp(cur.state, goal) == 0) {
            r.found = 1; r.depth = cur.depth; r.nodes = tail;
            int idx[GS_MAX_DEPTH + 1], n = 0, p = head;
            while (p >= 0 && n <= GS_MAX_DEPTH) { idx[n++] = p; p = q[p].parent; }
            for (int i = 0; i < n; ++i)
                gs_copy(r.path[i], GS_TEXT, q[idx[n - 1 - i]].state);
            r.depth = n - 1;
            return r;
        }
        if (cur.depth >= maxdepth) { r.reason_budget = 3; head++; continue; }
        for (int k = 0; k < nrules; ++k) {
            RwResult rr = rw_apply(rules[k].lhs, rules[k].rhs, cur.state, 1);
            if (rr.status != RW_OK) continue;
            if (strcmp(rr.out, cur.state) == 0) continue;
            int dup = 0;
            for (int j = 0; j < tail; ++j) if (strcmp(q[j].state, rr.out) == 0) { dup = 1; break; }
            if (dup) continue;
            if (tail >= budget) { r.reason_budget = 1; continue; }
            gs_copy(q[tail].state, GS_TEXT, rr.out);
            q[tail].depth = cur.depth + 1;
            q[tail].parent = head;
            snprintf(q[tail].via, GS_TEXT, "%.*s=>%.*s", 120, rules[k].lhs, 120, rules[k].rhs);
            tail++;
        }
        head++;
    }
    r.nodes = tail;
    return r;
}

static inline void search_cmd(const char *arg) {
    if (!search_enabled()) { printf("[gsearch] 关（AIP_NOSEARCH=1）\n"); return; }
    if (!arg || strncmp(arg, "run ", 4) != 0) {
        printf("[gsearch] 用法：::gsearch run <start> => <goal> | <lhs> => <rhs> ; ... [depth=N] [budget=N]\n");
        return;
    }
    char work[2048]; snprintf(work, sizeof work, "%s", arg + 4);
    char macro[GCP_NAME] = "";
    char *mp = strstr(work, " macro=");
    if (mp) {
        char *sp = mp + 7; int k = 0;
        while (sp[k] && sp[k] != ' ' && k < GCP_NAME - 1) { macro[k] = sp[k]; k++; }
        macro[k] = 0;
        memmove(mp, sp + k, strlen(sp + k) + 1);
    }
    int maxdepth = 4, budget = GS_MAX_NODES;
    char *dp = strstr(work, " depth=");
    if (dp) { *dp = 0; maxdepth = atoi(dp + 7); }
    char *bp = strstr(work, " budget=");
    if (bp) { *bp = 0; budget = atoi(bp + 8); }
    char *bar = strstr(work, " | ");
    if (!bar) { printf("[gsearch] 缺 ` | <规则...>`\n"); return; }
    *bar = 0;
    char *runs = work;
    char *rules_text = bar + 3;
    char *gsep = strstr(runs, " => ");
    if (!gsep) { printf("[gsearch] 缺 `start => goal`\n"); return; }
    *gsep = 0;
    char *start = runs, *goal = gsep + 4;
    gs_trim(start); gs_trim(goal);
    GsRule rules[GS_MAX_RULES]; int nr = 0;
    char *save = rules_text;
    while (save && *save && nr < GS_MAX_RULES) {
        char *semi = strchr(save, ';');
        char rule[512]; size_t n = semi ? (size_t)(semi - save) : strlen(save);
        if (n >= sizeof rule) n = sizeof rule - 1;
        memcpy(rule, save, n); rule[n] = 0;
        gs_trim(rule);
        char *ar = strstr(rule, " => ");
        if (ar) {
            *ar = 0;
            gs_copy(rules[nr].lhs, GS_TEXT, rule);
            gs_copy(rules[nr].rhs, GS_TEXT, ar + 4);
            gs_trim(rules[nr].lhs); gs_trim(rules[nr].rhs);
            if (*rules[nr].lhs && *rules[nr].rhs) nr++;
        }
        if (!semi) break;
        save = semi + 1;
    }
    if (nr <= 0) { printf("[gsearch] 没有可用规则\n"); return; }
    GsResult r = gsearch_run(start, goal, rules, nr, maxdepth, budget);
    if (r.found) {
        printf("[gsearch] found=1 depth=%d nodes=%d path=", r.depth, r.nodes);
        for (int i = 0; i <= r.depth; ++i) { if (i) printf(" -> "); printf("%s", r.path[i]); }
        printf("\n");
        if (macro[0] && gcp_learn_macro(macro, start, goal, r.depth))
            printf("[gsearch] blocked=%s rule=%s => %s depth=%d\n", macro, start, goal, r.depth);
    } else {
        const char *why = (r.reason_budget == 1 || r.reason_budget == 2) ? "budget" :
                          r.reason_budget == 3 ? "depth" : "no_path";
        printf("[gsearch] found=0 status=unknown reason=%s nodes=%d\n", why, r.nodes);
    }
}

#endif
