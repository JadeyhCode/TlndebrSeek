/* oldmodel.h — v0.09i 第二刀：**旧模型读分支矩阵（只读探针）**
 * `::oldmodel <path>` 只读 8 字节头（magic+version），报可读版本与失败原因；
 * 不装载模型、不改图；`AIP_NOOLDMODEL=1` 消融。
 */
#ifndef OLDMODEL_H
#define OLDMODEL_H
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
static inline int oldmodel_enabled(void){const char*o=getenv("AIP_NOOLDMODEL");return !(o&&o[0]);}
static inline void oldmodel_cmd(const char*path){
    if(!oldmodel_enabled()){printf("[旧档] 关（AIP_NOOLDMODEL=1）\n");return;}
    if(!path||!*path){printf("[旧档] 用法：::oldmodel <path>\n");return;}
    FILE*f=fopen(path,"rb");if(!f){printf("[旧档] 读不开 %s\n",path);return;}
    uint8_t b[8];size_t r=fread(b,1,8,f);fclose(f);
    if(r<8){printf("[旧档] %s 太短（%zu 字节），不是模型头\n",path,r);return;}
    uint32_t magic=(uint32_t)b[0]|((uint32_t)b[1]<<8)|((uint32_t)b[2]<<16)|((uint32_t)b[3]<<24);
    uint32_t ver=(uint32_t)b[4]|((uint32_t)b[5]<<8)|((uint32_t)b[6]<<16)|((uint32_t)b[7]<<24);
    if(magic!=0x444D4941u){printf("[旧档] %s magic 不识别（不是 AIMD）\n",path);return;}
    if(ver<1u||ver>18u){printf("[旧档] %s 版本 v%u 超出可读范围 v1..v18\n",path,ver);return;}
    printf("[旧档] %s OK magic=AIMD version=v%u（读分支保留；只探针，不装载）\n",path,ver);
}
#endif
