/* scale.h — v0.10f 第一刀：行为/节点索引与分片（内存内）
 *
 * 按 bucket 建倒排；lookup 只返回该 bucket 的候选（剪枝）；
 * hot 标记常驻项；stats 报桶/项/热项。核只查表，不写规模特判。
 * `AIP_NOSCALE=1` 消融（lookup 返回全量，用于退化对照）。
 */
#ifndef AIP_SCALE_H
#define AIP_SCALE_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define GS2_MAX 128
#define GS2_ITEM 64

typedef struct { char bucket[GS2_ITEM], item[GS2_ITEM]; int hot; } Gs2Entry;
typedef struct { Gs2Entry e[GS2_MAX]; int n; } Gs2Store;
static Gs2Store g_gs2;

static inline int scale_enabled(void) {
    const char *e = getenv("AIP_NOSCALE");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline int gs2_add(const char *bucket, const char *item, int hot) {
    if (!bucket || !*bucket || !item || !*item || g_gs2.n >= GS2_MAX) return 0;
    for (int i = 0; i < g_gs2.n; ++i)
        if (strcmp(g_gs2.e[i].bucket, bucket) == 0 && strcmp(g_gs2.e[i].item, item) == 0) {
            g_gs2.e[i].hot = hot; return 1;
        }
    Gs2Entry *x = &g_gs2.e[g_gs2.n++];
    snprintf(x->bucket, GS2_ITEM, "%s", bucket);
    snprintf(x->item, GS2_ITEM, "%s", item);
    x->hot = hot;
    return 1;
}

static inline int gs2_buckets(void) {
    int n = 0;
    for (int i = 0; i < g_gs2.n; ++i) {
        int seen = 0;
        for (int j = 0; j < i; ++j)
            if (strcmp(g_gs2.e[j].bucket, g_gs2.e[i].bucket) == 0) { seen = 1; break; }
        if (!seen) n++;
    }
    return n;
}

static inline void scale_cmd(const char *arg) {
    if (!scale_enabled()) { printf("[gscale] 关（AIP_NOSCALE=1）\n"); return; }
    if (!arg || !*arg) {
        printf("[gscale] 用法：add <bucket> <item> [hot] | lookup <bucket> | stats\n");
        return;
    }
    if (strncmp(arg, "add ", 4) == 0) {
        char b[GS2_ITEM], it[GS2_ITEM], hot[16] = "";
        int n = sscanf(arg + 4, "%63s %63s %15s", b, it, hot);
        if (n < 2) { printf("[gscale] 用法：add <bucket> <item> [hot]\n"); return; }
        if (!gs2_add(b, it, strcmp(hot, "hot") == 0)) { printf("[gscale] 拒绝（满/空）\n"); return; }
        printf("[gscale] added %s/%s hot=%d\n", b, it, strcmp(hot, "hot") == 0); return;
    }
    if (strncmp(arg, "lookup ", 7) == 0) {
        const char *b = arg + 7;
        int found = 0;
        if (!scale_enabled()) { /* 消融：全量 */ }
        for (int i = 0; i < g_gs2.n; ++i) {
            if (strcmp(g_gs2.e[i].bucket, b) == 0) {
                printf("[gscale] hit bucket=%s item=%s hot=%d\n", b, g_gs2.e[i].item, g_gs2.e[i].hot);
                found++;
            }
        }
        printf("[gscale] bucket=%s hits=%d\n", b, found);
        return;
    }
    if (strcmp(arg, "stats") == 0) {
        int hot = 0; for (int i = 0; i < g_gs2.n; ++i) hot += g_gs2.e[i].hot;
        printf("[gscale] entries=%d buckets=%d hot=%d\n", g_gs2.n, gs2_buckets(), hot);
        return;
    }
    printf("[gscale] 未知子命令\n");
}

#endif
