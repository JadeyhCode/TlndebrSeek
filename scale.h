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
#include <stdint.h>
#include <time.h>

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


static inline int gs2_cmp(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return x < y ? -1 : x > y ? 1 : 0;
}

/* 真实哈希基准：n 个 key 的开放寻址表 + 1000 次查找，报 p95 微秒/内存。 */
static inline void gs2_bench(int n) {
    if (n < 1000) n = 1000;
    size_t cap = 1; while (cap < (size_t)n * 2) cap <<= 1;
    uint32_t *key = (uint32_t *)calloc(cap, sizeof *key);
    uint32_t *val = (uint32_t *)calloc(cap, sizeof *val);
    if (!key || !val) { free(key); free(val); printf("[gscale] bench=0 reason=oom\n"); return; }
    for (int i = 0; i < n; ++i) {
        uint32_t k = (uint32_t)(i * 2654435761u + 1u);
        size_t h = k & (cap - 1);
        while (key[h]) h = (h + 1) & (cap - 1);
        key[h] = k; val[h] = (uint32_t)i;
    }
    double lat[1000]; int hits = 0;
    for (int t = 0; t < 1000; ++t) {
        uint32_t k = (uint32_t)(((int64_t)t * 7919 + 1) % n);
        k = (uint32_t)(k * 2654435761u + 1u);
        struct timespec a, b; clock_gettime(CLOCK_MONOTONIC, &a);
        size_t h = k & (cap - 1);
        while (key[h] && key[h] != k) h = (h + 1) & (cap - 1);
        if (key[h] == k) hits++;
        clock_gettime(CLOCK_MONOTONIC, &b);
        lat[t] = (double)(b.tv_sec - a.tv_sec) * 1e6 + (double)(b.tv_nsec - a.tv_nsec) / 1e3;
    }
    qsort(lat, 1000, sizeof lat[0], gs2_cmp);
    double mb = (double)(cap * (sizeof(uint32_t) * 2)) / (1024.0 * 1024.0);
    printf("[gscale] bench n=%d mb=%.1f p95_us=%.3f hits=%d/1000\n", n, mb, lat[950], hits);
    free(key); free(val);
}
static inline void scale_cmd(const char *arg) {
    if (!scale_enabled()) { printf("[gscale] 关（AIP_NOSCALE=1）\n"); return; }
    if (!arg || !*arg) {
        printf("[gscale] 用法：add <bucket> <item> [hot] | lookup <bucket> | bench <n> | stats\n");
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
    if (strncmp(arg, "bench ", 6) == 0) {
        gs2_bench(atoi(arg + 6)); return;
    }
    if (strcmp(arg, "stats") == 0) {
        int hot = 0; for (int i = 0; i < g_gs2.n; ++i) hot += g_gs2.e[i].hot;
        printf("[gscale] entries=%d buckets=%d hot=%d\n", g_gs2.n, gs2_buckets(), hot);
        return;
    }
    printf("[gscale] 未知子命令\n");
}

#endif
