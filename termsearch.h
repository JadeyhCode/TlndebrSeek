/* termsearch.h — v0.11a：函数项重写搜索（合一 + 有界 BFS）
 *
 * 规则 lhs=>rhs（可含 ?变量），状态是 term；每步用 tm_apply 合一后重写。
 * `::gtsearch run <start> => <goal> | <lhs> => <rhs> ; ... [depth=N] [budget=N]`
 * `AIP_NOTSEARCH=1` 消融；超预算返回 found=0 reason=depth/budget，不伪造。
 */
#ifndef AIP_TERMSEARCH_H
#define AIP_TERMSEARCH_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define TS_MAX 64
#define TS_STATES 256
#define TS_TEXT 96

typedef struct { char lhs[TS_TEXT], rhs[TS_TEXT]; } TsRule;
typedef struct {
    int found, depth, nodes;
    char reason[24];
    char path[16][TS_TEXT];
} TsResult;

static inline int tsearch_enabled(void) {
    const char *e = getenv("AIP_NOTSEARCH");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline TsResult ts_run(const char *start, const char *goal,
                              const TsRule *rules, int nr, int maxdepth, int budget) {
    TsResult r; memset(&r, 0, sizeof r);
    char states[TS_STATES][TS_TEXT];
    int parent[TS_STATES], depth[TS_STATES];
    int head = 0, tail = 0;
    snprintf(states[tail], TS_TEXT, "%s", start);
    parent[tail] = -1; depth[tail] = 0; tail++;
    if (strcmp(start, goal) == 0) { r.found = 1; r.depth = 0; r.nodes = 1; snprintf(r.path[0], TS_TEXT, "%s", start); return r; }
    while (head < tail && r.nodes < budget) {
        int cur = head++;
        if (depth[cur] >= maxdepth) continue;
        for (int i = 0; i < nr; ++i) {
            char next[TS_TEXT];
            if (!tm_apply(states[cur], rules[i].lhs, rules[i].rhs, next, sizeof next)) continue;
            int seen = 0;
            for (int j = 0; j < tail; ++j) if (strcmp(states[j], next) == 0) { seen = 1; break; }
            if (seen) continue;
            if (tail >= TS_STATES) break;
            snprintf(states[tail], TS_TEXT, "%s", next);
            parent[tail] = cur; depth[tail] = depth[cur] + 1; tail++; r.nodes++;
            if (strcmp(next, goal) == 0) {
                r.found = 1; r.depth = depth[tail-1];
                int idx[16], n = 0, p = tail - 1;
                while (p >= 0 && n < 16) { idx[n++] = p; p = parent[p]; }
                for (int k = 0; k < n && k < r.depth + 1; ++k)
                    snprintf(r.path[k], TS_TEXT, "%s", states[idx[n-1-k]]);
                return r;
            }
        }
    }
    r.found = 0; r.nodes = tail;
    snprintf(r.reason, sizeof r.reason, "%s", r.nodes >= budget ? "budget" : "depth");
    return r;
}

static inline void tsearch_cmd(const char *arg) {
    if (!tsearch_enabled()) { printf("[gtsearch] 关（AIP_NOTSEARCH=1）\n"); return; }
    int prove = 0;
    if (arg && strncmp(arg, "run ", 4) == 0) prove = 0;
    else if (arg && strncmp(arg, "prove ", 6) == 0) prove = 1;
    else {
        printf("[gtsearch] 用法：run|prove <start> => <goal> | <lhs> => <rhs> ; ... [depth=N] [budget=N]\n"); return;
    }
    char buf[2048]; snprintf(buf, sizeof buf, "%s", arg + (prove ? 6 : 4));
    char *bar = strchr(buf, '|'); if (!bar) { printf("[gtsearch] 缺 |\n"); return; }
    *bar = 0;
    char *goalp = strstr(buf, "=>"); if (!goalp) { printf("[gtsearch] 缺 start=>goal\n"); return; }
    *goalp = 0;
    char start[TS_TEXT], goal[TS_TEXT];
    snprintf(start, sizeof start, "%.95s", buf);
    snprintf(goal, sizeof goal, "%.95s", goalp + 2);
    { char *q = start; while (*q == ' ') q++; memmove(start, q, strlen(q) + 1);
      size_t z = strlen(start); while (z && start[z-1] == ' ') start[--z] = 0;
      q = goal; while (*q == ' ') q++; memmove(goal, q, strlen(q) + 1);
      z = strlen(goal); while (z && goal[z-1] == ' ') goal[--z] = 0; }
    TsRule rules[32]; int nr = 0;
    char *s = bar + 1;
    int maxdepth = 4, budget = 64;
    char *dp = strstr(s, " depth="); if (dp) { maxdepth = atoi(dp + 7); *dp = 0; }
    char *bp = strstr(s, " budget="); if (bp) { budget = atoi(bp + 8); *bp = 0; }
    while (s && *s && nr < 32) {
        char *semi = strchr(s, ';'); char item[256];
        size_t n = semi ? (size_t)(semi - s) : strlen(s);
        if (n >= sizeof item) break;
        memcpy(item, s, n); item[n] = 0;
        char *ar = strstr(item, "=>");
        if (!ar) break;
        *ar = 0;
        snprintf(rules[nr].lhs, TS_TEXT, "%.95s", item);
        snprintf(rules[nr].rhs, TS_TEXT, "%.95s", ar + 2);
        { char *q = rules[nr].lhs; while (*q == ' ') q++; memmove(rules[nr].lhs, q, strlen(q) + 1);
          size_t z = strlen(rules[nr].lhs); while (z && rules[nr].lhs[z-1] == ' ') rules[nr].lhs[--z] = 0;
          q = rules[nr].rhs; while (*q == ' ') q++; memmove(rules[nr].rhs, q, strlen(q) + 1);
          z = strlen(rules[nr].rhs); while (z && rules[nr].rhs[z-1] == ' ') rules[nr].rhs[--z] = 0; }
        nr++;
        if (!semi) break;
        s = semi + 1;
    }
    if (!nr) { printf("[gtsearch] 没有规则\n"); return; }
    TsResult r = ts_run(start, goal, rules, nr, maxdepth, budget);
    if (r.found) {
        printf("[gtsearch] found=1 depth=%d nodes=%d path=", r.depth, r.nodes);
        for (int i = 0; i <= r.depth && i < 16; ++i) { if (i) printf(" -> "); printf("%s", r.path[i]); }
        printf("\n");
        if (prove) {
            GProof p; memset(&p, 0, sizeof p);
            snprintf(p.goal, sizeof p.goal, "%s => %s", start, goal);
            for (int i = 0; i < r.depth; ++i) {
                char step[PROOF_TEXT_MAX];
                snprintf(step, sizeof step, "%s -> %s", r.path[i], r.path[i+1]);
                proof_add_step(&p, step);
            }
            p.status = GPROOF_PROVED;
            printf("[gtproof] status=proved steps=%d hash=%016llx\n", p.nsteps,
                   (unsigned long long)proof_hash(&p));
        }
    } else {
        printf("[gtsearch] found=0 reason=%s nodes=%d\n", r.reason, r.nodes);
        if (prove) printf("[gtproof] status=unknown reason=%s\n", r.reason);
    }
}

#endif
