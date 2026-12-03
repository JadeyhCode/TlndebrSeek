/* blindcalib.h — v0.09i 第六刀：**盲测校准入口（只读）**
 * `::blindcalib [dir]` 统计目录内 `*_blind.py` 数量与名字，供 i 阶段校准；
 * 不执行盲测、不改文件；`AIP_NOBLINDCALIB=1` 消融。
 */
#ifndef BLINDCALIB_H
#define BLINDCALIB_H
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <dirent.h>
static inline int blindcalib_enabled(void){const char*o=getenv("AIP_NOBLINDCALIB");return !(o&&o[0]);}
static inline void blindcalib_cmd(const char*dir){
    if(!blindcalib_enabled()){printf("[盲测] 关（AIP_NOBLINDCALIB=1）\n");return;}
    if(!dir||!*dir)dir="tools";
    DIR*d=opendir(dir);if(!d){printf("[盲测] 目录打不开 %s\n",dir);return;}
    size_t n=0;struct dirent*de;printf("[盲测] %s：",dir);
    while((de=readdir(d))){size_t l=strlen(de->d_name);if(l<9||strcmp(de->d_name+l-9,"_blind.py"))continue;printf("%s%s",n?" ":"",de->d_name);n++;}
    closedir(d);printf("（共 %zu 个盲测脚本；只读清单，不执行）\n",n);
}
#endif
