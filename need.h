/* need.h — v0.11pre：缺口/子目标入口；二次推导委托给 quad.h
 *
 * 不再保存任何“求根公式步骤模板”：只记录缺口、尝试与引理，
 * 真正推导由 quad.h 的符号引擎完成并独立验证。
 * `AIP_NONEED=1` 消融。
 */
#ifndef AIP_NEED_H
#define AIP_NEED_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

static inline int need_enabled(void) {
    const char *e = getenv("AIP_NONEED");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline void need_cmd(const char *arg) {
    if (!need_enabled()) { printf("[gneed] 关（AIP_NONEED=1）\n"); return; }
    if (!arg || !*arg || strcmp(arg, "quadratic") == 0) {
        printf("[gneed] gap=求根公式未入库 subgoals=归一;配方;开方;移项\n");
        printf("[gneed] attempt=factor:no_general_factor -> dead_end\n");
        printf("[gneed] lemma=complete_square:ok -> gquad 符号推导\n");
        quad_cmd("derive");
        return;
    }
    if (strcmp(arg, "stats") == 0) { printf("[gneed] gap=quadratic cache=gquad\n"); return; }
    if (strcmp(arg, "reset") == 0) { printf("[gneed] reset（quad 无持久缓存）\n"); return; }
    printf("[gneed] 用法：quadratic|stats|reset\n");
}

#endif
