/* machine.h — v0.11a：有限状态机编码/执行（只读）
 *
 * 规则表：q0,a,q1;q1,b,q2  输入：ab  接受态默认最后状态（可 accept=qN）
 * 这是“状态机可编码进同一表示”的最小证据；核不写具体机器。
 * `AIP_NOMACH=1` 消融。
 */
#ifndef AIP_MACHINE_H
#define AIP_MACHINE_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define MC_MAX 64

typedef struct { int from; char sym; int to; } McRule;
typedef struct { McRule r[MC_MAX]; int n; } McProgram;

static inline int machine_enabled(void) {
    const char *e = getenv("AIP_NOMACH");
    return !(e && *e && strcmp(e, "0") != 0);
}
static inline int mc_state(const char *s) {
    if (!s || (s[0] != 'q' && s[0] != 'Q')) return -1;
    return atoi(s + 1);
}

static inline int mc_program(const char *text, McProgram *p) {
    memset(p, 0, sizeof *p);
    char buf[1024]; snprintf(buf, sizeof buf, "%s", text);
    char *s = buf;
    while (s && *s && p->n < MC_MAX) {
        char *semi = strchr(s, ';');
        char item[128]; size_t n = semi ? (size_t)(semi - s) : strlen(s);
        if (n >= sizeof item) return 0;
        memcpy(item, s, n); item[n] = 0;
        char *a = strtok(item, ","); char *b = strtok(NULL, ","); char *c = strtok(NULL, ",");
        if (!a || !b || !c) return 0;
        int from = mc_state(a), to = mc_state(c);
        if (from < 0 || to < 0 || b[1]) return 0;
        p->r[p->n].from = from; p->r[p->n].sym = b[0]; p->r[p->n].to = to; p->n++;
        if (!semi) break;
        s = semi + 1;
    }
    return p->n;
}

static inline void mc_cmd(const char *arg) {
    if (!machine_enabled()) { printf("[gmachine] 关（AIP_NOMACH=1）\n"); return; }
    if (!arg || strncmp(arg, "run ", 4) != 0) {
        printf("[gmachine] 用法：run <规则表> <输入> [accept=qN]\n"); return;
    }
    char buf[1024]; snprintf(buf, sizeof buf, "%s", arg + 4);
    char *sp = strchr(buf, ' ');
    if (!sp) { printf("[gmachine] 缺输入\n"); return; }
    *sp = 0;
    char *input = sp + 1; while (*input == ' ') input++;
    int accept = -1;
    char *ap = strstr(input, " accept=");
    if (ap) { *ap = 0; accept = mc_state(ap + 8); }
    McProgram p;
    if (!mc_program(buf, &p)) { printf("[gmachine] 规则表无法解析\n"); return; }
    int st = 0; char path[512]; size_t po = 0;
    po += (size_t)snprintf(path + po, sizeof path - po, "q%d", st);
    int i = 0;
    for (; input[i]; ++i) {
        const McRule *hit = NULL;
        for (int k = 0; k < p.n; ++k)
            if (p.r[k].from == st && p.r[k].sym == input[i]) { hit = &p.r[k]; break; }
        if (!hit) { printf("[gmachine] accept=0 reason=no_transition at=%d state=q%d path=%s\n", i, st, path); return; }
        st = hit->to;
        po += (size_t)snprintf(path + po, sizeof path - po, ">q%d", st);
    }
    if (accept < 0) accept = p.r[p.n - 1].to;
    printf("[gmachine] accept=%d state=q%d len=%d path=%s\n", st == accept, st, (int)strlen(input), path);
}

#endif
