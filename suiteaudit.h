/* suiteaudit.h — v0.09i 第五刀：**套件清单审计（只读）**
 * `::suiteaudit [path]` 统计 tests/suites.txt 的套件总数、Python/Shell 分布，
 * 供 i 阶段“词面断言 → 结构等价”迁移盘点；不执行套件、不改文件。
 */
#ifndef SUITEAUDIT_H
#define SUITEAUDIT_H
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
static inline int suiteaudit_enabled(void){const char*o=getenv("AIP_NOSUITEAUDIT");return !(o&&o[0]);}
static inline void suiteaudit_cmd(const char*path){
    if(!suiteaudit_enabled()){printf("[套件] 关（AIP_NOSUITEAUDIT=1）\n");return;}
    if(!path||!*path)path="tests/suites.txt";
    FILE*f=fopen(path,"rb");if(!f){printf("[套件] 读不开 %s\n",path);return;}
    char line[512];size_t total=0,py=0,sh=0,comments=0,blank=0;
    while(fgets(line,sizeof line,f)){
        char*p=line;while(*p==' '||*p=='\t')p++;
        size_t l=strlen(p);while(l&&(p[l-1]=='\n'||p[l-1]=='\r'||p[l-1]==' '))p[--l]=0;
        if(!*p){blank++;continue;}if(*p=='#'){comments++;continue;}total++;
        char*bar=strchr(p,'|');if(!bar){continue;}char*cmd=bar+1;while(*cmd==' ')cmd++;
        if(!strncmp(cmd,"python3 ",8))py++;else if(!strncmp(cmd,"sh ",3))sh++;
    }
    fclose(f);
    printf("[套件] %s：套件=%zu Python=%zu Shell=%zu 注释=%zu 空行=%zu（只读清单，不执行）\n",
           path,total,py,sh,comments,blank);
}
#endif
