#!/usr/bin/env python3
"""Record a real KHP session for the site's session replay (src/data/sessions/docx-basic.json).

No model is involved: this script is a fixed MCP client. It starts khp's public example kit
(examples/docx-python, an MCP server over stdio) on a fresh temporary workspace, makes a fixed
sequence of calls, and saves the real requests and results (long lists trimmed).

Run it with a Python that has the example's requirements installed, kept outside this repository:

    python3 -m venv /tmp/khp-docx-venv
    /tmp/khp-docx-venv/bin/pip install -r ../examples/docx-python/requirements.txt
    /tmp/khp-docx-venv/bin/python -B scripts/record-session.py

The khp checkout is only read (the server runs with -B, so it writes no bytecode there).
"""

import argparse
import asyncio
import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

from docx import Document
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SITE = Path(__file__).resolve().parent.parent
OUT = SITE / "src" / "data" / "sessions" / "docx-basic.json"
DOC = "Report.docx"
ACTOR = "Example Owner"


def make_fixture(folder: Path) -> None:
    """A small synthetic report, written with python-docx (no third-party content)."""
    doc = Document()
    doc.add_heading("Quarterly report", level=1)
    doc.add_paragraph("This draft still needs a summary.")
    doc.add_paragraph("Figures are in the table below.")
    table = doc.add_table(rows=3, cols=2)
    for r, row in enumerate([["Task", "Status"], ["Collect figures", "In progress"], ["Write summary", "Not started"]]):
        for c, text in enumerate(row):
            table.cell(r, c).text = text
    doc.core_properties.author = "KHP site fixture"
    doc.save(folder / DOC)


# Each step: what a person or agent would want at that point (for the caption), and the call.
STEPS = [
    {
        "note": {"en": "Read the document as JSON before touching it.", "zh-cn": "动手之前先把文档读成 JSON。"},
        "tool": "docx_inspect",
        "args": {"path": DOC},
    },
    {
        "note": {"en": "Search the command catalogue instead of loading one tool per command.", "zh-cn": "在命令目录里搜索，而不是给每个命令一个工具。"},
        "tool": "docx_commands",
        "args": {"path": DOC, "query": "set text"},
    },
    {
        "note": {
            "en": "An edit with a wrong row index (the table has rows 0 to 2). The kit refuses it with a code and a fix, and rolls back the step that had already succeeded.",
            "zh-cn": "一次行号写错的修改（表格只有第 0 到 2 行）。kit 拒绝它，给出错误码和修正提示，并把已经成功的那一步也撤回。",
        },
        "tool": "docx_run",
        "args": {
            "path": DOC,
            "steps": [
                {"command": "paragraph.set-text", "params": {"paragraph": 1, "text": "Figures are collected; the summary is drafted."}},
                {"command": "table.set-cell", "params": {"table": 0, "row": 3, "column": 1, "text": "Done"}},
            ],
        },
    },
    {
        "note": {"en": "The same edit with the right address. All steps apply together, then the file is saved once.", "zh-cn": "地址改对后再做一次。所有步骤一起生效，文件只保存一次。"},
        "tool": "docx_run",
        "args": {
            "path": DOC,
            "steps": [
                {"command": "paragraph.set-text", "params": {"paragraph": 1, "text": "Figures are collected; the summary is drafted."}},
                {"command": "table.set-cell", "params": {"table": 0, "row": 1, "column": 1, "text": "Done"}},
                {"command": "table.set-cell", "params": {"table": 0, "row": 2, "column": 1, "text": "In review"}},
            ],
        },
    },
    {
        "note": {"en": "Ask the kit to check the saved file.", "zh-cn": "让 kit 检查保存后的文件。"},
        "tool": "docx_check",
        "args": {"path": DOC},
    },
    {
        "note": {"en": "Read it again to confirm what changed.", "zh-cn": "再读一遍，确认改了什么。"},
        "tool": "docx_inspect",
        "args": {"path": DOC},
    },
]


def trim(tool: str, result: dict) -> dict:
    """Keep results readable: the commands list without full schemas."""
    if tool == "docx_commands" and "commands" in result:
        result = {**result, "commands": [
            {k: v for k, v in c.items() if k in ("id", "title", "description", "closest")} for c in result["commands"]
        ]}
        result["_trimmed"] = "parameter schemas omitted"
    return result


def status_of(result: dict) -> str:
    if "error" in result:
        return "error"
    if result.get("diagnostics"):
        return "diagnostics"
    return "ok"


def summarise(tool: str, result: dict) -> str:
    if "error" in result:
        e = result["error"]
        return f"{e['code']} at step {e.get('index', 0)}, rolled back {len(result.get('rolledBack', []))}"
    if tool == "docx_inspect":
        return result.get("summary", "")
    if tool == "docx_commands":
        return ", ".join(c["id"] for c in result["commands"])
    if tool == "docx_run":
        return f"{len(result['completed'])} steps, saved" if result.get("saved") else f"{len(result['completed'])} steps"
    if tool == "docx_check":
        return f"{len(result['diagnostics'])} diagnostics"
    return ""


async def record(khp: Path) -> dict:
    kit = khp / "examples" / "docx-python"
    commit = subprocess.run(["git", "-C", str(khp), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    manifest = json.loads((kit / "kit.json").read_text())
    with tempfile.TemporaryDirectory(prefix="khp-record-") as tmp:
        workspace = Path(tmp) / "workspace"
        workspace.mkdir()
        make_fixture(workspace)
        params = StdioServerParameters(
            command=sys.executable,
            args=["-B", str(kit / "server.py"), "--workspace", str(workspace), "--actor", ACTOR],
            cwd=tmp,
        )
        steps = []
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                init = await session.initialize()
                tools = await session.list_tools()
                for step in STEPS:
                    res = await session.call_tool(step["tool"], step["args"])
                    result = res.structuredContent or json.loads(res.content[0].text)
                    steps.append({
                        "tool": step["tool"],
                        "args": step["args"],
                        "status": status_of(result),
                        "summary": summarise(step["tool"], result),
                        "note": step["note"],
                        "isError": bool(res.isError),
                        "result": trim(step["tool"], result),
                    })
    return {
        "id": "docx-basic",
        "kind": "recording",
        "recorded": date.today().isoformat(),
        "driver": "scripted",
        "driverNote": {
            "en": "The calls were made by a fixed script (scripts/record-session.py), not chosen by a model. The wrong row index in the third call is deliberate.",
            "zh-cn": "调用由固定脚本（scripts/record-session.py）发出，不是模型选的。第三次调用里写错的行号是故意的。",
        },
        "kit": {
            "id": manifest["id"],
            "name": manifest["name"],
            "level": manifest["level"],
            "source": "https://github.com/kitharness/kitharness/tree/" + commit + "/examples/docx-python",
            "repo": "kitharness/kitharness",
            "commit": commit,
            "server": f"{init.serverInfo.name} {init.serverInfo.version}",
            "tools": [t.name for t in tools.tools],
        },
        "file": DOC,
        "fixture": {
            "en": "A synthetic two-paragraph report with a three-row table, written by the recording script.",
            "zh-cn": "录制脚本生成的一份合成报告：一个标题、两段正文和一张三行的表。",
        },
        "steps": steps,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--khp", type=Path, default=SITE.parent, help="khp checkout (read only)")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    data = asyncio.run(record(args.khp.resolve()))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {args.out} ({len(data['steps'])} steps)")


if __name__ == "__main__":
    main()
