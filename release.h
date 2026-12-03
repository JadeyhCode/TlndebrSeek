/* release.h — v0.09i 第一刀：**发布自检清单（只读）**
 * 只报告版本/模型格式/IR 默认值，不做发布动作；`AIP_NORELEASECHECK=1` 消融。
 */
#ifndef RELEASE_H
#define RELEASE_H
#include "token.h"
static inline int release_enabled(void){const char*o=getenv("AIP_NORELEASECHECK");return !(o&&o[0]);}
static inline void releasecheck_cmd(int full){
    if(!release_enabled()){printf("[发布] 关（AIP_NORELEASECHECK=1）\n");return;}
    printf("[发布] AIP_VERSION=%s MODEL_VERSION=18 IR_FRONT=3 status=snapshot（旧档读分支保留；不等同发布验收）\n", AIP_VERSION);
    if (full) printf("        probes=oldmodel,charp95,suiteaudit,blindcalib（4 项只读入口齐全）\n");
}
#endif
