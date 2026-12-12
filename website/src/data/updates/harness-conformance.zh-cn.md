---
title: '用 KHP 检查 agent harness'
date: '2026-11-14'
types: [spec, conformance]
summary: 'khp check 现在可以用脚本化的对话轮次测试 agent harness，观察不到的义务报告为“未检查”。对 kit 的检查不变。'
source: 'kitharness/kitharness 的 CHANGES.md 和 spec/conformance.md（Agent harnesses）'
---

KHP 草案为协议的另一方加上了一致性检查：agent harness。`khp check --harness`
用固定脚本驱动适配器，不调用模型，检查会话记录、预览、修复提示、草稿、错误和文件处理。

有些义务用这种方式观察不到：模型的推理、审批界面的行为、对无关进程的隐私保护。报告对它们写
**未检查**，从不算通过。harness 一致性不给 kit 增加任何要求，kit 的等级和检查都不变。这一版仍是草案。
