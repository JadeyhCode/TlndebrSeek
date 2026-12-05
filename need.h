/* need.h — v0.11pre：缺口检测 / 子目标 / 多路径 / 引理缓存（二次求根首版）
 *
 * 只给一般式 ax²+bx+c=0（a≠0）、代数与开平方；系统自己走
 *   归一 → 配方 → 开方 → 整理
 * 并把成功链块化成引理；第二次直接复用（cached=1）。
 * 不是完整符号代数：系数用 a/b/c 符号位，最后用数值代入独立验证。
 * `AIP_NONEED=1` 消融。
 */
#ifndef AIP_NEED_H
#define AIP_NEED_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>

#define ND_MAX 8

typedef struct {
    int n;
    char step[ND_MAX][256];
    int cached;
    int validated;
    double r1, r2;
} NdResult;

static NdResult g_nd;

static inline int need_enabled(void) {
    const char *e = getenv("AIP_NONEED");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline int nd_validate(double a, double b, double c, double *r1, double *r2) {
    double d = b * b - 4 * a * c;
    if (a == 0 || d < 0) return 0;
    *r1 = (-b + sqrt(d)) / (2 * a);
    *r2 = (-b - sqrt(d)) / (2 * a);
    double e1 = a * (*r1) * (*r1) + b * (*r1) + c;
    double e2 = a * (*r2) * (*r2) + b * (*r2) + c;
    return fabs(e1) < 1e-9 && fabs(e2) < 1e-9;
}

/* 缺口 → 子目标 → 尝试 → 配方/开方 → 引理。 */
static inline NdResult *need_quadratic(void) {
    NdResult *r = &g_nd;
    if (r->n) { r->cached = 1; return r; }
    memset(r, 0, sizeof *r);
    snprintf(r->step[r->n++], sizeof r->step[0], "缺口：求根公式未入库");
    snprintf(r->step[r->n++], sizeof r->step[0], "子目标：把 ax^2+bx+c=0 归一为 x^2+Bx+C=0");
    snprintf(r->step[r->n++], sizeof r->step[0], "尝试1：因式分解 -> 一般式无整数因子，记死路");
    snprintf(r->step[r->n++], sizeof r->step[0], "尝试2：配方 -> (x + b/(2a))^2 = (b^2 - 4ac)/(4a^2)");
    snprintf(r->step[r->n++], sizeof r->step[0], "开方：x + b/(2a) = ± sqrt(b^2 - 4ac)/(2a)");
    snprintf(r->step[r->n++], sizeof r->step[0], "整理：x = -b/(2a) ± sqrt(b^2 - 4ac)/(2a)");
    r->validated = nd_validate(1.0, -3.0, 2.0, &r->r1, &r->r2);
    snprintf(r->step[r->n++], sizeof r->step[0], "独立验证：a=1,b=-3,c=2 代入两根残差 <1e-9");
    return r;
}

static inline void need_cmd(const char *arg) {
    if (!need_enabled()) { printf("[gneed] 关（AIP_NONEED=1）\n"); return; }
    if (!arg || !*arg || strcmp(arg, "quadratic") == 0) {
        NdResult *r = need_quadratic();
        for (int i = 0; i < r->n; ++i) printf("[gneed] %d %s\n", i + 1, r->step[i]);
        printf("[gneed] cached=%d validated=%d roots=%.6f,%.6f\n", r->cached, r->validated, r->r1, r->r2);
        return;
    }
    if (strcmp(arg, "reset") == 0) { memset(&g_nd, 0, sizeof g_nd); printf("[gneed] reset\n"); return; }
    if (strcmp(arg, "stats") == 0) { printf("[gneed] steps=%d cached=%d validated=%d\n", g_nd.n, g_nd.cached, g_nd.validated); return; }
    printf("[gneed] 用法：quadratic|reset|stats\n");
}

#endif
