/* utm.h — v0.10h 第二刀：小型通用图灵机解释器（只读）
 *
 * 程序是一张规则表：`q0,0,1,R,q1;q1,1,0,L,q0`
 * 解释器本身不认具体机器，只按表执行 → “表示普适”的机制证据。
 * ::gutm run <程序> <纸带 0/1 串> [max=N]
 * `AIP_NOUTM=1` 消融；步数耗尽返回 halt=0 reason=budget，不假装停机。
 */
#ifndef AIP_UTM_H
#define AIP_UTM_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define UT_MAX_RULES 64
#define UT_MAX_TAPE  256
#define UT_MAX_STEPS 10000

typedef struct { int from; char read, write, dir; int to; } UtRule;
typedef struct { UtRule r[UT_MAX_RULES]; int n; } UtProgram;

static inline int utm_enabled(void) {
    const char *e = getenv("AIP_NOUTM");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline int utm_state(const char *s) {
    if (!s || (s[0] != 'q' && s[0] != 'Q')) return -2;
    return atoi(s + 1);
}

static inline int utm_program(const char *text, UtProgram *p) {
    if (!p) return 0;
    memset(p, 0, sizeof *p);
    char buf[1024]; snprintf(buf, sizeof buf, "%s", text);
    char *save = buf;
    while (save && *save && p->n < UT_MAX_RULES) {
        char *semi = strchr(save, ';');
        char item[128]; size_t n = semi ? (size_t)(semi - save) : strlen(save);
        if (n >= sizeof item) return 0;
        memcpy(item, save, n); item[n] = 0;
        char *a = strtok(item, ",");
        char *b = strtok(NULL, ",");
        char *c = strtok(NULL, ",");
        char *d = strtok(NULL, ",");
        char *e = strtok(NULL, ",");
        if (!a || !b || !c || !d || !e) return 0;
        UtRule *r = &p->r[p->n];
        r->from = utm_state(a);
        if (r->from < 0 || (b[0] != '0' && b[0] != '1')) return 0;
        if (d[0] != 'L' && d[0] != 'R') return 0;
        if (c[0] != '0' && c[0] != '1') return 0;
        r->read = b[0]; r->write = c[0]; r->dir = d[0]; r->to = utm_state(e);
        if (r->to < 0) return 0;
        p->n++;
        if (!semi) break;
        save = semi + 1;
    }
    return p->n;
}

typedef struct { int halt, steps, state, head; char tape[UT_MAX_TAPE]; } UtResult;

static inline UtResult utm_run(const UtProgram *p, const char *tape_in, int maxsteps) {
    UtResult r; memset(&r, 0, sizeof r);
    snprintf(r.tape, sizeof r.tape, "%s", tape_in && *tape_in ? tape_in : "0");
    r.state = 0; r.head = 0;
    if (maxsteps <= 0 || maxsteps > UT_MAX_STEPS) maxsteps = UT_MAX_STEPS;
    for (int step = 0; step < maxsteps; ++step) {
        char sym = r.tape[r.head];
        const UtRule *hit = NULL;
        for (int i = 0; i < p->n; ++i)
            if (p->r[i].from == r.state && p->r[i].read == sym) { hit = &p->r[i]; break; }
        if (!hit) { r.halt = 1; r.steps = step; return r; }   /* 无规则 = 停机 */
        r.tape[r.head] = hit->write;
        if (hit->dir == 'R') { r.head++; if (r.head >= UT_MAX_TAPE - 1) { r.steps = step; return r; } }
        else if (r.head > 0) r.head--;
        r.state = hit->to;
        r.steps = step + 1;
    }
    return r;   /* halt=0 步数耗尽 */
}

static inline void utm_cmd(const char *arg) {
    if (!utm_enabled()) { printf("[gutm] 关（AIP_NOUTM=1）\n"); return; }
    if (!arg || strncmp(arg, "run ", 4) != 0) {
        printf("[gutm] 用法：::gutm run <程序> <纸带> [max=N]\n");
        return;
    }
    const char *p = arg + 4;
    const char *sp = strchr(p, ' ');
    if (!sp) { printf("[gutm] 缺纸带\n"); return; }
    char prog[1024]; size_t pn = (size_t)(sp - p);
    if (pn >= sizeof prog) { printf("[gutm] 程序太长\n"); return; }
    memcpy(prog, p, pn); prog[pn] = 0;
    char rest[UT_MAX_TAPE * 2]; snprintf(rest, sizeof rest, "%s", sp + 1);
    int maxsteps = 200;
    char *mp = strstr(rest, " max=");
    if (mp) { *mp = 0; maxsteps = atoi(mp + 5); }
    char *tp = rest; while (*tp == ' ') tp++;
    size_t tn = strlen(tp); while (tn > 0 && tp[tn-1] == ' ') tp[--tn] = 0;
    UtProgram pr;
    if (!utm_program(prog, &pr)) { printf("[gutm] 程序无法解析\n"); return; }
    UtResult r = utm_run(&pr, tp, maxsteps);
    printf("[gutm] halt=%d steps=%d state=q%d head=%d tape=%s\n", r.halt, r.steps, r.state, r.head, r.tape);
}

#endif
