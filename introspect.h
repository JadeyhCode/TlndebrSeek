/* introspect.h — v0.11pre：自省轨迹（想过/做过/说了）
 *
 * 记录目标、思考、行动、答复；查询只报告记录过的内容，没记录返回 unknown。
 * 只在主循环记录，不挂 agent_step（避免并发写全局）。
 */
#ifndef AIP_INTROSPECT_H
#define AIP_INTROSPECT_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define IN_MAX 64
#define IN_GOAL 128
#define IN_TEXT 256
#define IN_SRC 32

enum { IN_THOUGHT = 0, IN_ACTION, IN_SAY };

typedef struct {
    int kind;
    char goal[IN_GOAL];
    char text[IN_TEXT];
    char source[IN_SRC];
    unsigned tick;
} IntroEvent;

static IntroEvent g_in[IN_MAX];
static int g_in_n = 0;
static unsigned g_in_tick = 0;

static inline int introspect_enabled(void) {
    const char *e = getenv("AIP_NOINTRO");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline void introspect_record(int kind, const char *goal, const char *text, const char *source) {
    if (!introspect_enabled()) return;
    if (g_in_n >= IN_MAX) {
        memmove(&g_in[0], &g_in[1], sizeof(g_in[0]) * (IN_MAX - 1));
        g_in_n = IN_MAX - 1;
    }
    IntroEvent *e = &g_in[g_in_n++];
    e->kind = kind;
    snprintf(e->goal, sizeof e->goal, "%s", goal ? goal : "");
    snprintf(e->text, sizeof e->text, "%s", text ? text : "");
    snprintf(e->source, sizeof e->source, "%s", source ? source : "");
    e->tick = ++g_in_tick;
}

static inline const char *introspect_kind(int k) {
    return k == IN_THOUGHT ? "thought" : k == IN_ACTION ? "action" : "say";
}

static inline const IntroEvent *introspect_last(int kind) {
    for (int i = g_in_n - 1; i >= 0; --i) if (g_in[i].kind == kind) return &g_in[i];
    return NULL;
}

static inline void introspect_cmd(const char *arg) {
    if (!introspect_enabled()) { printf("[introspect] 关（AIP_NOINTRO=1）\n"); return; }
    if (!arg || !*arg || strcmp(arg, "mind") == 0) {
        const IntroEvent *g = introspect_last(IN_THOUGHT);
        const IntroEvent *s = introspect_last(IN_SAY);
        if (!g && !s) { printf("[mind] unknown(未记录)\n"); return; }
        printf("[mind] goal=%s\n", g ? g->goal : "unknown(未记录)");
        printf("[mind] last_say=%s source=%s\n", s ? s->text : "unknown(未记录)", s ? s->source : "-");
        return;
    }
    if (strcmp(arg, "did") == 0) {
        const IntroEvent *a = introspect_last(IN_ACTION);
        const IntroEvent *s = introspect_last(IN_SAY);
        if (!a && !s) { printf("[did] unknown(未记录)\n"); return; }
        if (a) printf("[did] action=%s goal=%s\n", a->text, a->goal);
        if (s) printf("[did] said=%s source=%s\n", s->text, s->source);
        return;
    }
    if (strcmp(arg, "trace") == 0) {
        if (!g_in_n) { printf("[trace] unknown(未记录)\n"); return; }
        for (int i = 0; i < g_in_n; ++i)
            printf("[trace] %u %s goal=%s text=%s source=%s\n", g_in[i].tick,
                   introspect_kind(g_in[i].kind), g_in[i].goal, g_in[i].text, g_in[i].source);
        printf("[trace] n=%d\n", g_in_n);
        return;
    }
    if (strcmp(arg, "reset") == 0) { g_in_n = 0; g_in_tick = 0; printf("[introspect] reset\n"); return; }
    if (strncmp(arg, "note ", 5) == 0) {
        introspect_record(IN_THOUGHT, arg + 5, "note", "user");
        printf("[introspect] noted=%s\n", arg + 5);
        return;
    }
    printf("[introspect] 用法：mind|did|trace|reset|note <文本>\n");
}

#endif
