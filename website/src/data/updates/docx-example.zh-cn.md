---
title: '一个示例 kit：python-docx，basic 等级'
date: '2026-11-15'
types: [implementations]
summary: 'examples/docx-python 把 python-docx 包成有六个工具的 MCP 服务器，说明给现成的文件库包一层就能达到 basic 等级。'
link: '/cases/#library'
source: 'kitharness/kitharness 的 examples/docx-python；khp check 于 2026-11-18 运行'
---

kitharness/kitharness 里的 `examples/docx-python` 是一个小小的、按第三方方式写的 kit：围绕 python-docx 的
Python MCP 服务器，能编辑真实 `.docx` 文件里的正文段落和简单表格。所有路径都留在工作区内，一次运行的
步骤要么全做要么不做，链接只当数据报告，只声明 basic 等级，不多说。

它的 README 逐个文件讲解，并给出测试它的 `khp check` 命令。2026 年 11 月 18 日，这条命令以 basic
等级通过；见[实现登记表](/zh-cn/cases/#registry)。
