/* general.h — v0.10h 第一刀：通用性分轴报告（不合并总分，不自动发布）
 *
 * 七轴：representation / completeness / learning / transfer / continual / auditable / scale。
 * `::ggeneral axes|report|mark|release`；默认全部 partial，报告不带 total 分。
 * v0.10 对外发布必须用户确认：release 只打印 `release=NO user_confirm_required=1`。
 * `AIP_NOGENERAL=1` 消融。
 */
#ifndef AIP_GENERAL_H
#define AIP_GENERAL_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define GG_AXES 7
#define GG_NAME 64

typedef struct { const char *name; char status[16]; char evidence[128]; } GgAxis;

static GgAxis g_gg[GG_AXES] = {
    { "representation", "partial", "text/chars、term 合一、状态机、UTM；列表/语法未做" },
    { "completeness",   "partial", "命题归结/Horn；一阶函数项/等词未完成" },
    { "learning",       "partial", "规则归纳/留出修正/曲线；极限收敛未证" },
    { "transfer",       "partial", "text/chars/vision Form；真实模态未接" },
    { "continual",      "partial", "回滚/来源已有；迁移/遗忘率未量" },
    { "auditable",      "partial", "证明哈希/自省/回滚已有；端到端来源图未接" },
    { "scale",          "partial", "25M 哈希 p95=1.47us/512MB；2.5B 推到 v0.12" },
};

static inline int general_enabled(void) {
    const char *e = getenv("AIP_NOGENERAL");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline int gg_find(const char *name) {
    for (int i = 0; i < GG_AXES; ++i) if (strcmp(g_gg[i].name, name) == 0) return i;
    return -1;
}

static inline void general_cmd(const char *arg) {
    if (!general_enabled()) { printf("[ggeneral] 关（AIP_NOGENERAL=1）\n"); return; }
    if (!arg || !*arg || strcmp(arg, "axes") == 0) {
        printf("[ggeneral] axes=%d", GG_AXES);
        for (int i = 0; i < GG_AXES; ++i) printf(" %s", g_gg[i].name);
        printf("\n");
        return;
    }
    if (strcmp(arg, "report") == 0) {
        for (int i = 0; i < GG_AXES; ++i)
            printf("[ggeneral] axis=%s status=%s evidence=%s\n", g_gg[i].name, g_gg[i].status, g_gg[i].evidence);
        printf("[ggeneral] axes=%d total_score=forbidden\n", GG_AXES);
        return;
    }
    if (strncmp(arg, "mark ", 5) == 0) {
        char name[GG_NAME], st[16], ev[128] = "";
        int n = sscanf(arg + 5, "%63s %15s %127[^\n]", name, st, ev);
        if (n < 2) { printf("[ggeneral] 用法：mark <axis> <status> [证据]\n"); return; }
        int i = gg_find(name);
        if (i < 0) { printf("[ggeneral] 未知 axis：%s\n", name); return; }
        if (strcmp(st, "done") && strcmp(st, "partial") && strcmp(st, "unknown")) {
            printf("[ggeneral] status 只能是 done/partial/unknown\n"); return;
        }
        snprintf(g_gg[i].status, sizeof g_gg[i].status, "%s", st);
        if (ev[0]) snprintf(g_gg[i].evidence, sizeof g_gg[i].evidence, "%s", ev);
        printf("[ggeneral] marked axis=%s status=%s\n", g_gg[i].name, g_gg[i].status);
        return;
    }
    if (strcmp(arg, "release") == 0) {
        printf("[ggeneral] v0.10 release=NO user_confirm_required=1 axes=%d\n", GG_AXES);
        return;
    }
    printf("[ggeneral] 未知子命令\n");
}

#endif
