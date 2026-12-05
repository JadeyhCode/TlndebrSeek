/* selfdesc.h — v0.11a：行为库自描述（把宏读成 term 可查询）
 *
 * 不新增第二份行为库：直接读 compose.h 的宏表，输出
 *   behavior(name,lhs,rhs,gain,uses,alive)
 * `::gself behaviors|query <name>|stats`；`AIP_NOSELF=1` 消融。
 */
#ifndef AIP_SELFDESC_H
#define AIP_SELFDESC_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

static inline int selfdesc_enabled(void) {
    const char *e = getenv("AIP_NOSELF");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline void selfdesc_cmd(const char *arg) {
    if (!selfdesc_enabled()) { printf("[gself] 关（AIP_NOSELF=1）\n"); return; }
    if (!arg || !*arg || strcmp(arg, "stats") == 0) {
        printf("[gself] behaviors=%d links=%d gaps=%d\n", g_gcp.nmacros, g_gcp.nlinks, g_gcp.ngaps);
        return;
    }
    if (strcmp(arg, "behaviors") == 0) {
        for (int i = 0; i < g_gcp.nmacros; ++i) {
            GcpMacro *m = &g_gcp.macros[i];
            printf("[gself] behavior(%s,%s,%s,gain=%d,uses=%d,alive=%d)\n",
                   m->name, m->lhs[0] ? m->lhs : "_", m->rhs[0] ? m->rhs : "_",
                   m->compress_gain, m->uses, m->alive);
        }
        printf("[gself] behaviors=%d\n", g_gcp.nmacros);
        return;
    }
    if (strncmp(arg, "query ", 6) == 0) {
        GcpMacro *m = gcp_macro(arg + 6);
        if (!m) { printf("[gself] query=unknown(没有这条行为)\n"); return; }
        printf("[gself] query=1 behavior(%s,%s,%s,gain=%d,uses=%d,alive=%d,steps=%d)\n",
               m->name, m->lhs[0] ? m->lhs : "_", m->rhs[0] ? m->rhs : "_",
               m->compress_gain, m->uses, m->alive, m->nsteps);
        return;
    }
    printf("[gself] 用法：behaviors|query <name>|stats\n");
}

#endif
