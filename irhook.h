/* irhook.h — IR 边界上的统一图桥接钩子（无类型依赖，供 ir.h / agent.h 共用） */
#ifndef AIP_IRHOOK_H
#define AIP_IRHOOK_H
typedef char *(*IrBridgeFn)(struct AI *ai, const char *a, unsigned rid, int neg, const char *b);
static IrBridgeFn g_ir_bridge = 0;
static inline void ir_set_bridge(IrBridgeFn f) { g_ir_bridge = f; }
#endif
