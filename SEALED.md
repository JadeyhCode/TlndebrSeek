# 封存说明（v0.10 / v0.11）

状态：**已封存，不计划开源发布。**

- 代码基线：`988cba6`（v0.11pre 项枚举合成硬门槛）
- 归档提交：`d7fdce0`（改名/清理）
- 冻结门禁：hidden 328/328、capbench PASS、**403 套全绿**（`988cba6`）
- v0.10：统一图迁移/直接边默认/gadapt 唯一语言入口/schema 数据化/核内无领域词检查
- v0.11：a–g 机制；七轴仍为 partial，未达标项见 `docs/v0.11-通用性-测量.md`
- 规模：25M 已测；2.5B 明确推到 v0.12，不做
- 发布：**无 GitHub Release、无对外 tag、无公开构建**
- 授权：保留所有权利；未附开源许可证

## 归档位置

- 本地 annotated tag：`sealed-v0.10-v0.11`（指向本封存文档提交）
- 离线 bundle：`../TlndbCompleter-sealed-v0.11.bundle`（含全部分支与 tag）
- 说明：`docs/封存-v0.10-v0.11.md`

## 恢复

```bash
git checkout sealed-v0.10-v0.11
gcc -std=c11 -O2 -Wall -Wextra -Wpedantic -Werror -o build_aip main.c -lm
```

不要把 tag/Release 推到公开远端；除非明确改变开源决定。
