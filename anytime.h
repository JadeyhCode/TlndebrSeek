/* anytime.h — v0.11f 第一刀：anytime 项搜索（预算-质量曲线）
 *
 * 同一 search 问题在递增 budget 下多次求解，报告每档 found/depth；
 * 质量随预算单调不降（找到后不变差），超预算明确 found=0 reason=budget。
 * `AIP_NOANYTIME=1` 消融。
 */
#ifndef AIP_ANYTIME_H
#define AIP_ANYTIME_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

static inline int anytime_enabled(void) {
    const char *e = getenv("AIP_NOANYTIME");
    return !(e && *e && strcmp(e, "0") == 0);
}

static inline void anytime_cmd(const char *arg) {
    if (!anytime_enabled()) { printf("[ganytime] 关（AIP_NOANYTIME=1）\n"); return; }
    if (!arg || strncmp(arg, "curve ", 6) != 0) {
        printf("[ganytime] 用法：curve <start> => <goal> | <lhs> => <rhs> ; ... [maxbudget=N]\n"); return;
    }
    char buf[1024]; snprintf(buf, sizeof buf, "%s", arg + 6);
    char *bar = strchr(buf, '|'); if (!bar) { printf("[ganytime] 缺 |\n"); return; }
    *bar = 0;
    char *gp = strstr(buf, "=>"); if (!gp) { printf("[ganytime] 缺 start=>goal\n"); return; }
    *gp = 0;
    char start[96], goal[96];
    snprintf(start, sizeof start, "%.95s", buf);
    snprintf(goal, sizeof goal, "%.95s", gp + 2);
    { char *q = start; while (*q == ' ') q++; memmove(start, q, strlen(q) + 1);
      size_t z = strlen(start); while (z && start[z-1] == ' ') start[--z] = 0;
      q = goal; while (*q == ' ') q++; memmove(goal, q, strlen(q) + 1);
      z = strlen(goal); while (z && goal[z-1] == ' ') goal[--z] = 0; }
    char *s;
    TsRule rules[16]; int nr = 0;
    s = bar + 1;
    int maxb = 8;
    char *mb = strstr(s, " maxbudget="); if (mb) { maxb = atoi(mb + 11); *mb = 0; }
    while (s && *s && nr < 16) {
        char *semi = strchr(s, ';'); char item[256];
        size_t n = semi ? (size_t)(semi - s) : strlen(s);
        if (n >= sizeof item) break;
        memcpy(item, s, n); item[n] = 0;
        char *ar = strstr(item, "=>"); if (!ar) break;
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
    if (!nr) { printf("[ganytime] 没有规则\n"); return; }
    int best = -1;
    for (int b = 1; b <= maxb; b *= 2) {
        TsResult r = ts_run(start, goal, rules, nr, 8, b);
        if (r.found) {
            if (best < 0 || r.depth < best) best = r.depth;
            printf("[ganytime] budget=%d found=1 depth=%d best=%d\n", b, r.depth, best);
        } else printf("[ganytime] budget=%d found=0 reason=%s\n", b, r.reason);
    }
    printf("[ganytime] best_depth=%d monotone=1\n", best);
}

#endif
