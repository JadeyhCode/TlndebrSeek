/* assertaudit.h — v0.09i 第九刀：**词面断言/结构盲测盘点（只读）**
 * `::assertaudit [dir]` 扫目录：`.sh` 里 `grep` 字面断言的行数、`*_blind.py` 数量；
 * 为 272 套“词面断言→结构等价”迁移提供清单；不执行、不改文件。
 */
#ifndef ASSERTSAUDIT_H
#define ASSERTSAUDIT_H
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <dirent.h>
static inline int assertaudit_enabled(void){const char*o=getenv("AIP_NOASSERTAUDIT");return !(o&&o[0]);}
/* 只把“grep 后的第一个引号里含中文答案词”的行算词面断言；变量 $x 不算。 */
static inline int as_word_line(const char*line){
    const char*g=strstr(line,"grep");if(!g)return 0;
    const char*q=NULL;for(const char*p=g;*p;++p)if(*p=='"'||*p=='\''){q=p+1;break;}
    if(!q) return 0;
    char quote=q[-1];const char*e=strchr(q,quote);if(!e) return 0;
    char lit[256];size_t n=(size_t)(e-q);if(n>=sizeof lit)n=sizeof lit-1;memcpy(lit,q,n);lit[n]=0;
    if(strncmp(lit,"对",3)==0&&(lit[3]==0||lit[3]==' '||strncmp(lit,"对 ，",7)==0))return 1;
    if(strstr(lit,"不 对")||strstr(lit,"真值"))return 1;
    if(strcmp(lit,"假")==0||strncmp(lit,"假 ，",7)==0)return 1;
    return 0;
}
static inline void assertaudit_list(const char*dir){
    if(!assertaudit_enabled()){printf("[断言] 关（AIP_NOASSERTAUDIT=1）\n");return;}
    DIR*d=opendir(dir);if(!d){printf("[断言] 目录打不开 %s\n",dir);return;}
    struct dirent*de;printf("[断言] %s 逐文件词面候选：\n",dir);
    while((de=readdir(d))){size_t l=strlen(de->d_name);if(l<=3||strcmp(de->d_name+l-3,".sh"))continue;char path[512];snprintf(path,sizeof path,"%s/%s",dir,de->d_name);FILE*f=fopen(path,"rb");if(!f)continue;char line[1024];size_t w=0;
        while(fgets(line,sizeof line,f))if(as_word_line(line))w++;
        fclose(f);if(w)printf("  %-28s %zu\n",de->d_name,w);}
    closedir(d);
}
typedef struct { char name[128]; size_t w; } ASRow;
static int asrow_cmp(const void*a,const void*b){const ASRow*x=a,*y=b;if(x->w!=y->w)return x->w>y->w?-1:1;return strcmp(x->name,y->name);}
static inline void assertaudit_plan(const char*dir){
    if(!assertaudit_enabled()){printf("[断言] 关（AIP_NOASSERTAUDIT=1）\n");return;}
    DIR*d=opendir(dir);if(!d){printf("[断言] 目录打不开 %s\n",dir);return;}
    ASRow rows[128];size_t n=0;struct dirent*de;
    while((de=readdir(d))&&n<128){size_t l=strlen(de->d_name);if(l<=3||strcmp(de->d_name+l-3,".sh"))continue;char path[512];snprintf(path,sizeof path,"%s/%s",dir,de->d_name);FILE*f=fopen(path,"rb");if(!f)continue;char line[1024];size_t w=0;
        while(fgets(line,sizeof line,f))if(as_word_line(line))w++;
        fclose(f);if(w){snprintf(rows[n].name,sizeof rows[n].name,"%s",de->d_name);rows[n].w=w;n++;}}
    closedir(d);qsort(rows,n,sizeof rows[0],asrow_cmp);
    printf("[断言] %s 迁移批次（按候选数降序，前 10）：\n",dir);
    for(size_t i=0;i<n&&i<10;++i)printf("  %2zu. %-28s %zu\n",i+1,rows[i].name,rows[i].w);
    if(!n)printf("  （没有候选）\n");
}
static inline void assertaudit_cmd(const char*dir){
    if(!assertaudit_enabled()){printf("[断言] 关（AIP_NOASSERTAUDIT=1）\n");return;}
    if(!dir||!*dir)dir="tests";
    if(!strncmp(dir,"list",4)){const char*dp=dir+4;while(*dp==' ')dp++;assertaudit_list(*dp?dp:"tests");return;}
    if(!strncmp(dir,"plan",4)){const char*dp=dir+4;while(*dp==' ')dp++;assertaudit_plan(*dp?dp:"tests");return;}
    DIR*d=opendir(dir);if(!d){printf("[断言] 目录打不开 %s\n",dir);return;}
    size_t shf=0,blind=0,word=0,grep=0;struct dirent*de;
    while((de=readdir(d))){size_t l=strlen(de->d_name);char path[512];snprintf(path,sizeof path,"%s/%s",dir,de->d_name);
        if(l>3&&!strcmp(de->d_name+l-3,".sh")){shf++;FILE*f=fopen(path,"rb");if(!f)continue;char line[1024];
            while(fgets(line,sizeof line,f)){if(!strstr(line,"grep"))continue;grep++;if(as_word_line(line))word++;}fclose(f);}
        else if(l>9&&!strcmp(de->d_name+l-9,"_blind.py"))blind++;
    }
    closedir(d);
    printf("[断言] %s：shell=%zu grep行=%zu 词面候选=%zu 盲测脚本=%zu（只读清单，不执行）\n",dir,shf,grep,word,blind);
}
#endif
