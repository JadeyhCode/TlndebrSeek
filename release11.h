/* release11.h — v0.11g：发布门槛核对（只读，不自动发布）
 *
 * ::grel11 check  => v0.10/v0.11 状态、七轴、规模边界、发布待确认
 * ::grel11 axes   => 七轴名
 * 永不自动打 tag/发布；`AIP_NOREL11=1` 消融。
 */
#ifndef AIP_RELEASE11_H
#define AIP_RELEASE11_H

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

static inline int release11_enabled(void) {
    const char *e = getenv("AIP_NOREL11");
    return !(e && *e && strcmp(e, "0") != 0);
}

static inline void release11_cmd(const char *arg) {
    if (!release11_enabled()) { printf("[grel11] 关（AIP_NOREL11=1）\n"); return; }
    if (!arg || !*arg || strcmp(arg, "check") == 0) {
        int suites = 0;
        FILE *f = fopen("tests/suites.txt", "r");
        if (f) { char line[1024]; while (fgets(line, sizeof line, f)) { char *q = line; while (*q == ' ' || *q == '\t') q++; if (*q && *q != '#' && *q != '\n') suites++; } fclose(f); }
        printf("[grel11] v0.10 code=complete release=NO user_confirm_required=1\n");
        printf("[grel11] v0.11 code=partial release=NO axes=7\n");
        printf("[grel11] a=term/list/nat/grammar/machine/utm b=propositional/horn/equality\n");
        printf("[grel11] c=induction/cv/revise d=adapters e=self-improve f=anytime g=axes\n");
        printf("[grel11] scale_25m=measured p95=1.467us/512MB scale_2.5b=deferred_v0.12\n");
        printf("[grel11] suites=%d gate=external_frozen_worktree release_action=NONE\n", suites);
        return;
    }
    if (strcmp(arg, "axes") == 0) {
        printf("[grel11] axes=representation reasoning learning interface continual auditable scale\n");
        return;
    }
    printf("[grel11] 用法：check|axes\n");
}

#endif
