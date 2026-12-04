/* compose.h — v0.10b 第一刀：行为组合/宏/选择压力/元控制（内存内，只读图）
 *
 * 行为间边：composes / enables / inverts / generalizes / conflicts / co-occurs
 * 宏：一次成功序列折叠成宏；score = compress_gain + uses - counterexamples
 * 反例：使宏失效并回滚（从可用集合移除）
 * impasse：记成可复用缺口
 *
 * `AIP_NOCOMPOSE=1` 消融。
 */
#ifndef AIP_COMPOSE_H
#define AIP_COMPOSE_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define GCP_MAX 32
#define GCP_NAME 64
#define GCP_STEPS 8

typedef enum {
    GCP_COMPOSES = 0, GCP_ENABLES, GCP_INVERTS,
    GCP_GENERALIZES, GCP_CONFLICTS, GCP_COOCCURS
} GcpEdge;

static const char *gcp_edge_name(GcpEdge e) {
    switch (e) {
    case GCP_COMPOSES: return "composes";
    case GCP_ENABLES: return "enables";
    case GCP_INVERTS: return "inverts";
    case GCP_GENERALIZES: return "generalizes";
    case GCP_CONFLICTS: return "conflicts";
    case GCP_COOCCURS: return "co-occurs";
    default: return "?";
    }
}

typedef struct {
    char src[GCP_NAME], dst[GCP_NAME];
    GcpEdge edge;
} GcpLink;

typedef struct {
    char name[GCP_NAME];
    int  nsteps;
    char steps[GCP_STEPS][GCP_NAME];
    char lhs[GCP_NAME], rhs[GCP_NAME];   /* 块化后的可执行规则 */
    int  compress_gain, uses, counterexamples;
    int  alive;
} GcpMacro;

typedef struct {
    GcpLink links[GCP_MAX]; int nlinks;
    GcpMacro macros[GCP_MAX]; int nmacros;
    char gaps[GCP_MAX][GCP_NAME]; int ngaps;
} GcpStore;

static GcpStore g_gcp;

static inline int compose_enabled(void) {
    const char *e = getenv("AIP_NOCOMPOSE");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline int gcp_edge_from(const char *s) {
    for (int e = 0; e <= (int)GCP_COOCCURS; ++e)
        if (strcmp(s, gcp_edge_name((GcpEdge)e)) == 0) return e;
    return -1;
}

static inline GcpMacro *gcp_macro(const char *name) {
    for (int i = 0; i < g_gcp.nmacros; ++i)
        if (strcmp(g_gcp.macros[i].name, name) == 0) return &g_gcp.macros[i];
    return NULL;
}

static inline int gcp_add_link(const char *src, const char *edge, const char *dst) {
    int e = gcp_edge_from(edge);
    if (!src || !*src || !dst || !*dst || e < 0 || g_gcp.nlinks >= GCP_MAX) return 0;
    GcpLink *l = &g_gcp.links[g_gcp.nlinks++];
    snprintf(l->src, GCP_NAME, "%s", src);
    snprintf(l->dst, GCP_NAME, "%s", dst);
    l->edge = (GcpEdge)e;
    return 1;
}

static inline int gcp_add_macro(const char *name, const char *steps, int gain) {
    if (!name || !*name || !steps || g_gcp.nmacros >= GCP_MAX) return 0;
    GcpMacro *m = gcp_macro(name);
    if (!m) { m = &g_gcp.macros[g_gcp.nmacros++]; memset(m, 0, sizeof *m); }
    snprintf(m->name, GCP_NAME, "%s", name);
    m->nsteps = 0; m->alive = 1; m->compress_gain = gain;
    const char *s = steps;
    while (*s && m->nsteps < GCP_STEPS) {
        while (*s == ' ' || *s == ';') s++;
        if (!*s) break;
        const char *e = strchr(s, ';'); size_t n = e ? (size_t)(e - s) : strlen(s);
        while (n > 0 && s[n-1] == ' ') n--;
        if (n) { snprintf(m->steps[m->nsteps], GCP_NAME, "%.*s", (int)n, s); m->nsteps++; }
        s = e ? e + 1 : s + strlen(s);
    }
    return m->nsteps > 0;
}

/* 把一次成功路径块化成可执行宏：lhs => rhs，gain=原搜索深度。 */
static inline int gcp_learn_macro(const char *name, const char *lhs, const char *rhs, int gain) {
    GcpMacro *m = gcp_macro(name);
    if (!m) {
        if (g_gcp.nmacros >= GCP_MAX) return 0;
        m = &g_gcp.macros[g_gcp.nmacros++];
        memset(m, 0, sizeof *m);
    }
    snprintf(m->name, GCP_NAME, "%s", name);
    snprintf(m->lhs, GCP_NAME, "%s", lhs);
    snprintf(m->rhs, GCP_NAME, "%s", rhs);
    m->nsteps = 2;
    snprintf(m->steps[0], GCP_NAME, "%s", lhs);
    snprintf(m->steps[1], GCP_NAME, "%s", rhs);
    m->compress_gain = gain;
    m->uses = 0; m->counterexamples = 0; m->alive = 1;
    return 1;
}

static inline int gcp_score(const GcpMacro *m) {
    return m ? m->compress_gain + m->uses - m->counterexamples : 0;
}

static inline void gcp_cmd(const char *arg) {
    if (!compose_enabled()) { printf("[gcompose] 关（AIP_NOCOMPOSE=1）\n"); return; }
    if (!arg || !*arg) {
        printf("[gcompose] 用法：add <src> <edge> <dst> | list | macro <name> = <步;步> [gain=N] | use <name> | counter <name> | score <name> | impasse <原因> | gaps\n");
        return;
    }
    if (strncmp(arg, "add ", 4) == 0) {
        char a[GCP_NAME], b[GCP_NAME], c[GCP_NAME];
        if (sscanf(arg + 4, "%63s %63s %63s", a, b, c) != 3) { printf("[gcompose] 用法：add <src> <edge> <dst>\n"); return; }
        if (!gcp_add_link(a, b, c)) { printf("[gcompose] 拒绝：未知 edge 或已满\n"); return; }
        printf("[gcompose] added %s -[%s]-> %s\n", a, b, c); return;
    }
    if (strcmp(arg, "list") == 0) {
        for (int i = 0; i < g_gcp.nlinks; ++i)
            printf("[gcompose] %s -[%s]-> %s\n", g_gcp.links[i].src,
                   gcp_edge_name(g_gcp.links[i].edge), g_gcp.links[i].dst);
        printf("[gcompose] links=%d macros=%d gaps=%d\n", g_gcp.nlinks, g_gcp.nmacros, g_gcp.ngaps);
        return;
    }
    if (strncmp(arg, "macro ", 6) == 0) {
        const char *p = arg + 6; const char *eq = strchr(p, '=');
        if (!eq) { printf("[gcompose] 缺 `= <步;步>`\n"); return; }
        char name[GCP_NAME]; size_t n = (size_t)(eq - p);
        while (n > 0 && p[n-1] == ' ') n--;
        if (n >= GCP_NAME) n = GCP_NAME - 1;
        memcpy(name, p, n); name[n] = 0;
        int gain = 2;
        const char *gp = strstr(eq + 1, " gain=");
        char steps[512]; size_t sn = strlen(eq + 1);
        if (gp) { sn = (size_t)(gp - (eq + 1)); gain = atoi(gp + 6); }
        if (sn >= sizeof steps) sn = sizeof steps - 1;
        memcpy(steps, eq + 1, sn); steps[sn] = 0;
        if (!gcp_add_macro(name, steps, gain)) { printf("[gcompose] 宏为空\n"); return; }
        GcpMacro *m = gcp_macro(name);
        printf("[gcompose] macro=%s steps=%d score=%d\n", m->name, m->nsteps, gcp_score(m));
        return;
    }
    if (strncmp(arg, "use ", 4) == 0) {
        GcpMacro *m = gcp_macro(arg + 4);
        if (!m || !m->alive) { printf("[gcompose] 没有可用宏\n"); return; }
        m->uses++; printf("[gcompose] %s uses=%d score=%d\n", m->name, m->uses, gcp_score(m)); return;
    }
    if (strncmp(arg, "counter ", 8) == 0) {
        GcpMacro *m = gcp_macro(arg + 8);
        if (!m) { printf("[gcompose] 没有这个宏\n"); return; }
        m->counterexamples++; m->alive = 0;
        printf("[gcompose] %s counterexamples=%d alive=0（回滚）\n", m->name, m->counterexamples); return;
    }
    if (strncmp(arg, "learn ", 6) == 0) {
        char name[GCP_NAME], lhs[GCP_NAME], rhs[GCP_NAME], tail[GCP_NAME] = "";
        char left[256], right[256];
        const char *p = arg + 6; const char *ar = strstr(p, "=>");
        if (!ar) { printf("[gcompose] 缺 `=>`\n"); return; }
        size_t ln = (size_t)(ar - p); if (ln >= sizeof left) ln = sizeof left - 1;
        memcpy(left, p, ln); left[ln] = 0;
        snprintf(right, sizeof right, "%s", ar + 2);
        if (sscanf(left, "%63s %63s", name, lhs) != 2) { printf("[gcompose] 用法：learn <name> <start> => <goal> [gain=N]\n"); return; }
        int got = sscanf(right, "%63s %63s", rhs, tail);
        if (got < 1) { printf("[gcompose] 缺 goal\n"); return; }
        int gain = 1;
        if (got >= 2 && strncmp(tail, "gain=", 5) == 0) gain = atoi(tail + 5);
        if (!gcp_learn_macro(name, lhs, rhs, gain)) { printf("[gcompose] 拒绝\n"); return; }
        printf("[gcompose] learned=%s rule=%s => %s gain=%d\n", name, lhs, rhs, gain);
        return;
    }
    if (strncmp(arg, "score ", 6) == 0) {
        GcpMacro *m = gcp_macro(arg + 6);
        if (!m) { printf("[gcompose] 没有这个宏\n"); return; }
        printf("[gcompose] %s score=%d gain=%d uses=%d counter=%d alive=%d rule=%s => %s\n",
               m->name, gcp_score(m), m->compress_gain, m->uses, m->counterexamples, m->alive, m->lhs, m->rhs); return;
    }
    if (strncmp(arg, "impasse ", 8) == 0) {
        if (g_gcp.ngaps >= GCP_MAX) { printf("[gcompose] gaps 已满\n"); return; }
        snprintf(g_gcp.gaps[g_gcp.ngaps++], GCP_NAME, "%s", arg + 8);
        printf("[gcompose] gap recorded=%s gaps=%d\n", arg + 8, g_gcp.ngaps); return;
    }
    if (strcmp(arg, "gaps") == 0) {
        for (int i = 0; i < g_gcp.ngaps; ++i) printf("[gcompose] gap %d: %s\n", i + 1, g_gcp.gaps[i]);
        printf("[gcompose] gaps=%d\n", g_gcp.ngaps); return;
    }
    printf("[gcompose] 未知子命令\n");
}

#endif
