#!/usr/bin/env python3
"""Record real KHP sessions with the reference implementation's kits, for the home page's hero.

No model is involved: this script is a fixed MCP client. For each kit it makes a fresh temporary
workspace, writes a small fixture file with the kit's own tools (create + commands), then makes a
fixed sequence of calls and saves the real requests, results (trimmed) and rendered previews:

    src/data/sessions/<kit>.json      the session, read by SessionReplay.astro
    public/sessions/<kit>/<n>.webp    the previews the kit rendered (resized with cwebp)

The kits are served by the Kition SDK's command line, `kition mcp`. Use a throwaway Kition home so
your own ~/.kition is not touched, and point the server at kit executables:

    v=0.3.0 p=darwin-arm64
    base=https://github.com/KitionAI/kition-sdk/releases/download/sdk-v$v
    export KITION_HOME=/tmp/khp-kition-home
    mkdir -p $KITION_HOME/bin && curl -fsSL "$base/kition-$v-$p.tar.gz" | tar -xz -C $KITION_HOME/bin kition
    $KITION_HOME/bin/kition kit install table          # kits the SDK release carries
    # kits it does not carry yet: build them from their public repositories and name them
    (cd ../../kition-slide && cargo build -p kition-slide)
    export KITION_KIT_SLIDE_BINARY=$PWD/../../kition-slide/target/debug/kition-slide

Run it with a Python that has the `mcp` package (outside the repository), and cwebp on the PATH:

    python3 -m venv /tmp/khp-mcp-venv && /tmp/khp-mcp-venv/bin/pip install mcp
    /tmp/khp-mcp-venv/bin/python -B scripts/record-kits.py --kition $KITION_HOME/bin/kition slide sheet

Every kit's plan below is fixed; nothing is chosen at run time except reading ids the kit answered.
"""

import argparse
import asyncio
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SITE = Path(__file__).resolve().parent.parent
SESSIONS = SITE / "src" / "data" / "sessions"
PUBLIC = SITE / "public" / "sessions"
KITS_ROOT = SITE.parent.parent  # local checkouts of KitionAI/kition-<kit>, for the commit of a source build
PREVIEW_WIDTH = 1200


def L(en: str, zh: str) -> dict:
    return {"en": en, "zh-cn": zh}


class Recorder:
    def __init__(self, session: ClientSession, kit: str, tmp: Path):
        self.s = session
        self.kit = kit
        self.tmp = tmp
        self.steps: list[dict] = []
        self.images = 0

    async def raw(self, tool: str, args: dict) -> tuple[dict, list[bytes], bool, str]:
        res = await self.s.call_tool(tool, args)
        images = [base64.b64decode(c.data) for c in res.content if c.type == "image"]
        text = next((c.text for c in res.content if c.type == "text"), "")
        return res.structuredContent or {}, images, bool(res.isError), text

    async def setup(self, tool: str, args: dict) -> dict:
        """A call that only prepares the fixture: not part of the recorded session."""
        result, _, err, text = await self.raw(tool, args)
        if err:
            raise SystemExit(f"setup call {tool} failed: {text}")
        return result

    async def call(self, tool: str, args: dict, note: dict, alt: dict | None = None, crop: tuple | None = None) -> dict:
        result, images, err, text = await self.raw(tool, args)
        step = {"tool": tool, "args": args, "status": status_of(result, err), "summary": summary_of(text, result, err), "note": note}
        if images and alt:
            name = f"{len(self.steps)}.webp"
            self.images += 1
            png = self.tmp / f"{self.kit}-{len(self.steps)}.png"
            png.write_bytes(images[0])
            out = PUBLIC / self.kit / name
            out.parent.mkdir(parents=True, exist_ok=True)
            w = int(subprocess.run(["sips", "-g", "pixelWidth", str(png)], capture_output=True, text=True).stdout.split()[-1])
            h = int(subprocess.run(["sips", "-g", "pixelHeight", str(png)], capture_output=True, text=True).stdout.split()[-1])
            # `crop` (x, y, width, height in preview pixels): keep the top of a tall page, without the
            # grey backdrop around it (the rest is blank paper); the alt text says so.
            cut = ["-crop", *map(str, crop)] if crop else []
            if crop:
                w, h = crop[2], crop[3]
            resize = ["-resize", str(PREVIEW_WIDTH), "0"] if w > PREVIEW_WIDTH else []
            subprocess.run(["cwebp", "-quiet", "-q", "84", *cut, *resize, str(png), "-o", str(out)], check=True)
            scale = min(1, PREVIEW_WIDTH / w)
            step["preview"] = {"image": f"/sessions/{self.kit}/{name}", "width": round(w * scale), "height": round(h * scale), "alt": alt}
        if err and not getattr(self, "allow_error", False):
            raise SystemExit(f"{tool} failed unexpectedly: {text[:400]}")
        step["result"] = trim(result)
        self.steps.append(step)
        print(f"  {len(self.steps):02d} {tool} -> {step['status']}: {step['summary']}", file=sys.stderr)
        return result


def _clip(self, name: str, frames: list[bytes], fps: int, step: int, alt: dict) -> None:
    """Encode kit-rendered frames as a short muted clip (H.264 mp4 + webm, and a poster) and attach
    it to step `step` as its preview video."""
    d = self.tmp / f"{self.kit}-{name}"
    d.mkdir(exist_ok=True)
    for i, f in enumerate(frames):
        (d / f"{i:04d}.png").write_bytes(f)
    out = PUBLIC / self.kit
    out.mkdir(parents=True, exist_ok=True)
    vf = "scale='min(960,iw)':-2:flags=lanczos,format=yuv420p"
    src = ["-framerate", str(fps), "-i", str(d / "%04d.png")]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *src, "-vf", vf, "-c:v", "libx264", "-profile:v", "main", "-crf", "26", "-preset", "slow", "-movflags", "+faststart", "-an", str(out / f"{name}.mp4")], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *src, "-vf", vf, "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "38", "-row-mt", "1", "-an", str(out / f"{name}.webm")], check=True)
    poster = d / "0000.png"
    subprocess.run(["cwebp", "-quiet", "-q", "82", "-resize", "960", "0", str(poster), "-o", str(out / f"{name}.webp")], check=True)
    w = int(subprocess.run(["sips", "-g", "pixelWidth", str(poster)], capture_output=True, text=True).stdout.split()[-1])
    h = int(subprocess.run(["sips", "-g", "pixelHeight", str(poster)], capture_output=True, text=True).stdout.split()[-1])
    scale = min(1, 960 / w)
    old = self.steps[step].get("preview", {}).get("image")
    if old:
        (SITE / "public" / old.lstrip("/")).unlink(missing_ok=True)  # the clip's poster replaces it
    self.steps[step]["preview"] = {
        "video": {"mp4": f"/sessions/{self.kit}/{name}.mp4", "webm": f"/sessions/{self.kit}/{name}.webm", "frames": len(frames), "fps": fps},
        "image": f"/sessions/{self.kit}/{name}.webp",
        "width": round(w * scale), "height": round(h * scale), "alt": alt,
    }
    print(f"  clip {name}: {len(frames)} frames, mp4 {(out / f'{name}.mp4').stat().st_size // 1024} KB", file=sys.stderr)


Recorder.clip = _clip


def _clip_from_video(self, name: str, src: Path, step: int, alt: dict, poster_at: float) -> None:
    """Re-encode a video the kit exported (small, muted, at most 960 px wide) as mp4 and webm, with
    a poster frame taken at `poster_at` seconds, and attach it to step `step`."""
    out = PUBLIC / self.kit
    out.mkdir(parents=True, exist_ok=True)
    vf = "scale='min(960,iw)':-2:flags=lanczos,format=yuv420p"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-vf", vf, "-c:v", "libx264", "-profile:v", "main", "-crf", "27", "-preset", "slow", "-movflags", "+faststart", "-an", str(out / f"{name}.mp4")], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-vf", vf, "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "40", "-row-mt", "1", "-an", str(out / f"{name}.webm")], check=True)
    png = self.tmp / f"{self.kit}-{name}-poster.png"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(poster_at), "-i", str(src), "-frames:v", "1", "-vf", "scale='min(960,iw)':-2", str(png)], check=True)
    subprocess.run(["cwebp", "-quiet", "-q", "82", str(png), "-o", str(out / f"{name}.webp")], check=True)
    w = int(subprocess.run(["sips", "-g", "pixelWidth", str(png)], capture_output=True, text=True).stdout.split()[-1])
    h = int(subprocess.run(["sips", "-g", "pixelHeight", str(png)], capture_output=True, text=True).stdout.split()[-1])
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip()
    old = self.steps[step].get("preview", {}).get("image")
    if old:
        (SITE / "public" / old.lstrip("/")).unlink(missing_ok=True)  # the clip's poster replaces it
    self.steps[step]["preview"] = {
        "video": {"mp4": f"/sessions/{self.kit}/{name}.mp4", "webm": f"/sessions/{self.kit}/{name}.webm", "duration": round(float(probe or 0), 2)},
        "image": f"/sessions/{self.kit}/{name}.webp",
        "width": w, "height": h, "alt": alt,
    }
    print(f"  clip {name}: mp4 {(out / f'{name}.mp4').stat().st_size // 1024} KB, webm {(out / f'{name}.webm').stat().st_size // 1024} KB", file=sys.stderr)


Recorder.clip_from_video = _clip_from_video


def status_of(result: dict, err: bool) -> str:
    if err or "error" in result:
        return "error"
    d = result.get("diagnostics")
    found = d if isinstance(d, list) else (d or {}).get("new", []) if isinstance(d, dict) else []
    # Notes (severity info) are shown but do not turn the line amber.
    if any(x.get("severity") in ("error", "warning") for x in found if isinstance(x, dict)):
        return "diagnostics"
    return "ok"


def summary_of(text: str, result: dict, err: bool) -> str:
    if err or "error" in result:
        e = result.get("error", {})
        return f"{e.get('code', 'error')}: {e.get('message', text)}"[:160]
    line = text.split("\n", 1)[0]
    # The server's first line is a sentence; the JSON follows it. Keep the sentence, without the
    # change list and the reminders addressed to the model.
    line = line.split(" {", 1)[0]
    line = re.split(r" Changes:", line, maxsplit=1)[0]
    line = re.sub(r" Call \w+ when it is done\.", "", line)
    line = line.replace(" Use more specific keywords.", "")
    return line.strip()[:200]


def trim(result: dict) -> dict:
    """Keep results readable and the page light: depth, list length and string length are capped.
    Bulky members (base64 data, colour tables, schemas, the long `edit` hint) are replaced by "…"."""
    drop = {"data", "schema", "edit", "colorMap", "params_schema", "result_schema"}

    def walk(v, depth=0):
        if isinstance(v, dict):
            if depth >= 5:
                return "{…}"
            return {k: ("…" if k in drop and not isinstance(x, (int, float, bool)) else walk(x, depth + 1)) for k, x in v.items()}
        if isinstance(v, list):
            if depth >= 5:
                return "[…]"
            items = [walk(x, depth + 1) for x in v[:8]]
            if len(v) > 8:
                items.append(f"… {len(v) - 8} more")
            return items
        if isinstance(v, str) and len(v) > 240:
            return v[:240] + "…"
        return v

    r = walk(result)
    if isinstance(r.get("commands"), list):
        r["commands"] = [{k: c[k] for k in ("id", "title", "description") if k in c} if isinstance(c, dict) else c for c in r["commands"][:5]]
    return r


def shape_ids(inspect_result: dict) -> dict:
    """name or placeholder kind -> tool id, from a slide_inspect of one slide."""
    out = {}
    for s in inspect_result.get("part", {}).get("shapes", []):
        out[s.get("placeholder") or s.get("name")] = s
    return out


# ---------------------------------------------------------------- Slide

async def plan_slide(r: Recorder) -> dict:
    deck = "Project update.pptx"
    work = "build.kslide"
    # Fixture: a four-slide project update in the kit's grey "Paper" theme, made with the kit's own
    # commands and saved as .pptx.
    await r.setup("slide_create", {"path": work})
    await r.setup("slide_run", {"path": work, "steps": [
        {"command": "theme.set", "params": {"name": "Paper"}},
        {"command": "theme.fonts", "params": {"name": "Inter"}},
        {"command": "slide.new", "params": {"layout": "titleAndContent", "title": "Where we are", "body": "Offline mode is in testing with 40 field staff\nSync errors fell from 3.1% to 0.4% of sessions\nThe beta build ships on 4 December"}},
        {"command": "slide.new", "params": {"layout": "titleOnly", "title": "Testers per week"}},
        {"command": "chart.insert", "params": {"type": "column", "rect": [60, 130, 840, 370], "categories": ["Wk 42", "Wk 43", "Wk 44", "Wk 45"], "series": [{"name": "Active testers", "values": [12, 18, 26, 33]}]}},
        {"command": "slide.new", "params": {"layout": "titleAndContent", "title": "Next steps", "body": "Fix the two open sync issues\nTrain the second group of testers\nConfirm the beta date by 28 November"}},
    ]})
    s1 = shape_ids(await r.setup("slide_inspect", {"path": work, "target": {"slide": 1}}))
    styling = [
        {"command": "text.set", "params": {"id": s1["ctrTitle"]["toolId"], "text": "Field app"}},
        {"command": "text.set", "params": {"id": s1["subTitle"]["toolId"], "text": "Project update · week 46"}},
        {"command": "format.fontSize", "params": {"ids": [s1["ctrTitle"]["toolId"]], "size": 60}},
        {"command": "format.bold", "params": {"ids": [s1["ctrTitle"]["toolId"]], "on": True}},
    ]
    for n in (2, 3, 4):
        sh = shape_ids(await r.setup("slide_inspect", {"path": work, "target": {"slide": n}}))
        styling.append({"command": "format.bold", "params": {"ids": [sh["title"]["toolId"]], "on": True}})
        if "obj" in sh:
            styling.append({"command": "format.fontSize", "params": {"ids": [sh["obj"]["toolId"]], "size": 24}})
    await r.setup("slide_run", {"path": work, "steps": styling})
    saved = await r.setup("slide_run", {"path": work, "steps": [{"command": "file.saveBytes", "params": {"format": "pptx"}}]})
    data = saved["completed"][0]["result"]
    data = data.get("data") if isinstance(data, dict) else data
    (r.ws / deck).write_bytes(base64.b64decode(data))
    (r.ws / work).unlink()

    # The session. The request: add week 47 to the chart and move the deck to the Harbor theme.
    first = await r.call("slide_inspect", {"path": deck, "target": {"slide": 3}, "preview": True},
        L("Open the deck on slide 3 and look at it: the shapes as JSON, each with a stable id, and the slide as the kit renders it.",
          "打开这份幻灯片，看第 3 页：形状以 JSON 列出，每个都有稳定的 id，再加上 kit 渲染出来的这一页。"),
        L("Slide 3, “Testers per week”: a grey column chart for weeks 42 to 45, as the kit rendered it.", "kit 渲染的第 3 页“Testers per week”：第 42 到 45 周的灰色柱状图。"))
    chart = next(s["toolId"] for s in first["part"]["shapes"] if s.get("kind") == "chart")
    await r.call("slide_commands", {"path": deck, "query": "chart data theme"},
        L("Search the kit’s command catalogue for the chart’s data and the theme, instead of loading one tool per command.",
          "在 kit 的命令目录里搜索图表数据和主题的命令，而不是为每个命令加载一个工具。"))
    await r.call("slide_run", {"path": deck, "draft": True, "steps": [
        {"command": "chart.data", "params": {"id": chart, "categories": ["Wk 42", "Wk 43", "Wk 44", "Wk 45", "Wk 46"], "series": [{"name": "Active testers", "values": [12, 18, 26, 33, 40]}]}},
        {"command": "theme.set", "params": {"name": "Harbor"}}]},
        L("Add this week to the chart and apply the Harbor theme, in a draft: the file stays as it was until a person merges. The answer already reports new diagnostics.",
          "给图表加上本周的数据，换成 Harbor 主题，都写进草稿：在有人合并之前文件不变。返回结果里已经报告了新的诊断。"))
    await r.call("slide_check", {"path": deck, "draft": True},
        L("Check the draft. Harbor’s fonts are not available to the kit, so the slides would be drawn with a stand-in. Each finding has a stable code.",
          "检查草稿。kit 没有 Harbor 主题用的字体，幻灯片会用替代字体绘制。每条发现都有稳定的编码。"))
    await r.call("slide_run", {"path": deck, "draft": True, "steps": [{"command": "theme.fonts", "params": {"name": "Inter"}}]},
        L("Keep Harbor’s colours but use a font the kit has. The answer says both warnings are resolved.",
          "保留 Harbor 的配色，换成 kit 有的字体。返回结果说两条警告都已解决。"))
    await r.call("slide_inspect", {"path": deck, "target": {"slide": 3}, "draft": True, "preview": True},
        L("Look at the slide again as rendered now: five weeks, in the new theme’s colours.", "再看一遍现在渲染出来的这一页：五周的数据，新主题的配色。"),
        L("Slide 3 in the draft: the column chart now has five weeks, drawn in Harbor’s blue.", "草稿中的第 3 页：柱状图现在有五周，用 Harbor 的蓝色绘制。"))
    await r.call("slide_draft_ready", {"path": deck},
        L("Hand the draft to the person. Merging or discarding it is theirs; no tool does it.", "把草稿交给人审阅。合并还是丢弃由人决定，没有工具能代劳。"))
    return {
        "file": deck,
        "fixture": L("A four-slide project update (title, status, a chart, next steps) that this script builds with the kit’s own commands and saves as .pptx before the session starts.",
                     "一份四页的项目进展（封面、状态、图表、下一步），由本脚本在会话开始前用 kit 自己的命令做好，存成 .pptx。"),
    }


# ---------------------------------------------------------------- Sheet

async def plan_sheet(r: Recorder) -> dict:
    book = "Budget.xlsx"
    # Fixture: a small event budget with formulas, made with the kit's own commands.
    await r.setup("sheet_create", {"path": book})
    await r.setup("sheet_run", {"path": book, "steps": [
        {"command": "range.setValues", "params": {"range": "A1", "values": [
            ["Item", "Planned", "Spent", "Remaining"],
            ["Venue", 4000, 3600, "=B2-C2"],
            ["Catering", 2500, 2650, "=B3-C3"],
            ["Travel", 1800, 1200, "=B4-C4"],
            ["Printing", 600, 540, "=B5-C5"],
            ["Equipment", 0, 380, "=B6-C6"],
            ["Total", "=SUM(B2:B6)", "=SUM(C2:C6)", "=SUM(D2:D6)"]]}},
        {"command": "format.bold", "params": {"range": "A1:D1", "on": True}},
        {"command": "format.bold", "params": {"range": "A7:D7", "on": True}},
        {"command": "format.fillColor", "params": {"range": "A1:D1", "color": "#DCEFF3"}},
        {"command": "format.numberFormat", "params": {"range": "B2:D7", "code": "#,##0"}},
        {"command": "column.setWidth", "params": {"cols": "A", "chars": 14}},
        {"command": "column.setWidth", "params": {"cols": "B:E", "chars": 11}},
    ]})
    view = {"range": "A1:E7"}
    await r.call("sheet_inspect", {"path": book, "target": view, "preview": True, "scale": 2},
        L("Open the workbook and look at the budget: cells and formulas as JSON, and the range as the kit renders it.",
          "打开工作簿看预算表：单元格和公式以 JSON 列出，再加上 kit 渲染出来的这一块区域。"),
        L("The budget as the kit rendered it: five items with planned, spent and remaining amounts, and a total row.", "kit 渲染的预算表：五个项目的计划、已花和剩余金额，以及合计行。"))
    await r.call("sheet_commands", {"path": book, "query": "set values percentage format"},
        L("Search the kit’s command catalogue for writing a block of cells and a percentage format.",
          "在 kit 的命令目录里搜索写入一块单元格和设置百分比格式的命令。"))
    await r.call("sheet_run", {"path": book, "draft": True, "steps": [
        {"command": "range.setValues", "params": {"range": "E1", "values": [["Used"], ["=C2/B2"], ["=C3/B3"], ["=C4/B4"], ["=C5/B5"], ["=C6/B6"], ["=C7/B7"]]}},
        {"command": "format.bold", "params": {"range": "E1", "on": True}},
        {"command": "format.fillColor", "params": {"range": "E1", "color": "#DCEFF3"}},
        {"command": "format.numberFormat", "params": {"range": "E2:E7", "code": "0%"}}]},
        L("The request: add a column with the share of each plan already spent. The formulas go to a draft; the file stays as it was until a person merges.",
          "要求是：加一列，显示每项计划已经花掉的比例。公式写进草稿，在有人合并之前文件不变。"))
    await r.call("sheet_inspect", {"path": book, "target": view, "draft": True, "preview": True, "scale": 2},
        L("Look at the draft: Equipment was never planned, so its share divides by zero.",
          "看草稿：Equipment 这一项没有计划金额，比例的公式除以了零。"),
        L("The draft with the new Used column: percentages for four items, and #DIV/0! for Equipment, which has no planned amount.", "加了 Used 列的草稿：四项显示百分比，没有计划金额的 Equipment 显示 #DIV/0!。"))
    checked = await r.call("sheet_check", {"path": book, "draft": True},
        L("Check the draft. The kit reports the formula error with a stable code and the cell it is in.",
          "检查草稿。kit 用稳定的编码报告这个公式错误，并指明所在的单元格。"))
    cell = next((d.get("target", {}).get("cell") for d in checked.get("diagnostics", []) if d.get("code") == "sheet.formula-error"), None)
    if cell != "E6":
        raise SystemExit(f"sheet: expected a formula error in E6, got {checked}")
    await r.call("sheet_run", {"path": book, "draft": True, "steps": [
        {"command": "cell.set", "params": {"cell": "E6", "input": '=IF(B6=0,"unplanned",C6/B6)'}}]},
        L("Guard the formula instead of deleting it: an item with no plan says so. The answer says the error is resolved.", "给公式加上保护，而不是删掉它：没有计划的项目直接写明。返回结果说这个错误已经解决。"))
    await r.call("sheet_inspect", {"path": book, "target": view, "draft": True, "preview": True, "scale": 2},
        L("Look at the draft again as rendered now.", "再看一遍现在渲染出来的草稿。"),
        L("The draft after the fix: the Used column shows percentages, and “unplanned” for Equipment.", "修正后的草稿：Used 列显示百分比，Equipment 显示 unplanned。"))
    await r.call("sheet_draft_ready", {"path": book},
        L("Hand the draft to the person, who merges or discards it.", "把草稿交给人，由人合并或丢弃。"))
    return {
        "file": book,
        "fixture": L("A five-line event budget with formulas for the remaining amounts and the totals, written by this script with the kit’s own commands before the session starts.",
                     "一份五行的活动预算，剩余金额和合计都是公式，由本脚本在会话开始前用 kit 自己的命令写好。"),
    }


# ---------------------------------------------------------------- Doc

def at(block: int, off: int) -> dict:
    return {"command": "select.range", "params": {"anchor": {"block": block, "off": off}, "focus": {"block": block, "off": off}}}


async def plan_doc(r: Recorder) -> dict:
    memo = "Office move.docx"
    # Fixture: a short memo typed as plain paragraphs (no heading styles), with the kit's own commands.
    p0 = "Office move: plan for March"
    p1 = "We move to the new office on the second floor in the week of 9 March. Desks, phones and the shared printer move on Friday 13 March; the old office closes that evening."
    p2 = "What each team needs to do"
    p3 = "Pack personal items by Thursday 12 March and label every box with your name and new desk number. IT disconnects computers on Friday morning."
    await r.setup("doc_create", {"path": memo})
    steps = [at(0, 0)]
    for i, text in enumerate([p0, p1, p2, p3]):
        if i:
            steps.append({"command": "text.newParagraph", "params": {}})
        steps.append({"command": "text.insert", "params": {"text": text}})
    await r.setup("doc_run", {"path": memo, "steps": steps})

    await r.call("doc_inspect", {"path": memo, "preview": True, "maxSize": 1200},
        L("Open the memo: its paragraphs as JSON, each with an index and a stable id, and the page as the kit lays it out.",
          "打开这份备忘：段落以 JSON 列出，每段有序号和稳定的 id，再加上 kit 排出来的页面。"),
        L("The top of page 1 as the kit laid it out: four paragraphs, all in the Normal style, so the headings look like body text.", "kit 排出来的第 1 页上半部分：四段文字都是正文样式，标题看起来和正文一样。"), crop=(88, 84, 520, 230))
    await r.call("doc_commands", {"path": memo, "query": "heading style"},
        L("Search the command catalogue for heading styles: a heading should be a style, not just bold text.",
          "在命令目录里搜索标题样式：标题应该是样式，而不只是加粗的文字。"))
    await r.call("doc_run", {"path": memo, "draft": True, "steps": [
        at(0, 0), {"command": "paragraph.heading1", "params": {}},
        at(2, 0), {"command": "paragraph.heading2", "params": {}},
        at(3, len(p3.encode())), {"command": "text.newParagraph", "params": {}},
        {"command": "text.insert", "params": {"text": "Parking passes for the new building are at reception from Monday 9 March."}}]},
        L("The request: make the two headings real headings and add a line about parking. The edits go to a draft; the file stays as it was until a person merges.",
          "要求是：把两个标题设成真正的标题样式，再加一句停车的事。修改写进草稿，在有人合并之前文件不变。"))
    await r.call("doc_check", {"path": memo, "draft": True},
        L("Check the draft. The only finding is a note: the theme font is drawn with a substitute here. The file keeps its font, so there is nothing to fix.",
          "检查草稿。唯一的发现是一条提示：这里没有主题字体，用替代字体绘制。文件里的字体不变，所以不需要修正。"))
    await r.call("doc_inspect", {"path": memo, "draft": True, "preview": True, "maxSize": 1200},
        L("Look at the draft as laid out now: two headings and the new paragraph.", "看现在排出来的草稿：两个标题，以及新加的一段。"),
        L("The top of page 1 in the draft: a large heading, a smaller section heading, and a new last paragraph about parking.", "草稿中第 1 页的上半部分：一个大标题、一个小节标题，最后新加了一段停车的说明。"), crop=(88, 84, 520, 230))
    await r.call("doc_draft_ready", {"path": memo},
        L("Hand the draft to the person, who merges or discards it.", "把草稿交给人，由人合并或丢弃。"))
    return {
        "file": memo,
        "fixture": L("A four-paragraph memo typed by this script with the kit’s own commands before the session starts, all in the Normal style.",
                     "一份四段的备忘，由本脚本在会话开始前用 kit 自己的命令输入，全部是正文样式。"),
    }


# ---------------------------------------------------------------- PDF

async def plan_pdf(r: Recorder) -> dict:
    notes = "Site visit notes.pdf"
    # Fixture: a one-page Letter PDF of visit notes, the text placed with the kit's own command.
    await r.setup("pdf_create", {"path": notes, "size": {"width": 612, "height": 792}})
    lines = [
        ([72, 72], "Site visit notes", 22, True),
        ([72, 104], "Library, east wing. Visited on 14 November.", 11, False),
        ([72, 150], "Lighting", 14, True),
        ([72, 172], "All reading-room lamps work. Two corridor lights flicker near room 12.", 11, False),
        ([72, 214], "Building", 14, True),
        ([72, 236], "A water stain on the ceiling above the north stairwell has grown since June.", 11, False),
        ([72, 254], "The fire doors close properly. The ramp handrail is loose at the bottom.", 11, False),
        ([72, 296], "Next visit", 14, True),
        ([72, 318], "Early December, after the roof inspection.", 11, False),
    ]
    await r.setup("pdf_run", {"path": notes, "steps": [
        {"command": "page_add_text", "params": {"page": 1, "at": at_, "text": t, "size": size, "bold": bold, "color": "#1d232b", "width": 468}} for at_, t, size, bold in lines]})

    await r.call("pdf_inspect", {"path": notes, "preview": True, "maxSize": 1200},
        L("Open the PDF: its pages as JSON, and page 1 as the kit renders it.", "打开这份 PDF：页面以 JSON 列出，再加上 kit 渲染出来的第 1 页。"),
        L("The top of page 1 as the kit rendered it: visit notes with three short sections.", "kit 渲染的第 1 页上半部分：一份分三小节的巡查记录。"), crop=(88, 84, 520, 270))
    await r.call("pdf_commands", {"path": notes, "query": "highlight comment"},
        L("Search the command catalogue for comments: a highlight and a note are annotations, not changes to the page text.",
          "在命令目录里搜索批注：高亮和便笺是批注，不改页面上的文字。"))
    await r.call("pdf_run", {"path": notes, "draft": True, "steps": [
        {"command": "comment_add", "params": {"page": 1, "type": "highlight", "find": "water stain on the ceiling above the north stairwell", "color": "#FFE066", "author": "Facilities"}},
        {"command": "comment_add", "params": {"page": 1, "type": "note", "at": [530, 230], "contents": "Ask the roofer to check the drain above the stairwell before December.", "author": "Facilities"}}]},
        L("The request: flag the stairwell stain for the roofer. A highlight finds the text on the page, and a note says what to do. Both go to a draft.",
          "要求是：把楼梯间的水渍标出来给修屋顶的人看。高亮按文字在页面上找到位置，便笺写明要做什么。两处都写进草稿。"))
    await r.call("pdf_check", {"path": notes, "draft": True},
        L("Check the draft. Only notes: the text uses standard fonts that every viewer supplies.",
          "检查草稿。只有提示：文字用的是每个阅读器都自带的标准字体。"))
    await r.call("pdf_inspect", {"path": notes, "draft": True, "preview": True, "maxSize": 1200},
        L("Look at the page again as rendered now: the highlight and the note icon.", "再看一遍现在渲染出来的页面：高亮和便笺图标。"),
        L("The top of page 1 in the draft: the sentence about the water stain is highlighted in yellow, with a note icon beside it.", "草稿中第 1 页的上半部分：关于水渍的那句话被标成黄色，旁边有一个便笺图标。"), crop=(88, 84, 520, 270))
    await r.call("pdf_draft_ready", {"path": notes},
        L("Hand the draft to the person, who merges or discards it.", "把草稿交给人，由人合并或丢弃。"))
    return {
        "file": notes,
        "fixture": L("A one-page PDF of visit notes, created by this script with the kit’s own commands before the session starts.",
                     "一页的巡查记录 PDF，由本脚本在会话开始前用 kit 自己的命令生成。"),
    }


# ---------------------------------------------------------------- Vector

def created_ids(run_result: dict) -> list:
    return [c.get("result", {}).get("id") for c in run_result.get("completed", []) if isinstance(c.get("result"), dict) and "id" in c["result"]]


async def plan_vector(r: Recorder) -> dict:
    card = "Open day card.kvector"
    # Fixture: an 800 x 500 card drawn with the kit's own commands.
    await r.setup("vector_create", {"path": card, "size": {"width": 800, "height": 500}})
    made = await r.setup("vector_run", {"path": card, "steps": [
        {"command": "shape.rectangle", "params": {"x": 0, "y": 0, "width": 800, "height": 500}},
        {"command": "shape.ellipse", "params": {"x": 540, "y": 70, "width": 300, "height": 300}},
        {"command": "text.add", "params": {"x": 60, "y": 230, "text": "Community garden", "size": 54, "color": "#FFFFFF"}},
        {"command": "text.add", "params": {"x": 60, "y": 300, "text": "Open day", "size": 54, "color": "#FFFFFF"}},
        {"command": "text.add", "params": {"x": 60, "y": 380, "text": "Saturday 6 June, 10:00 to 16:00", "size": 24, "color": "#CFE3EA"}},
    ]})
    bg, sun = created_ids(made)[:2]
    await r.setup("vector_run", {"path": card, "steps": [
        {"command": "paint.setFill", "params": {"ids": [bg], "color": "#12384D"}},
        {"command": "paint.setFill", "params": {"ids": [sun], "color": "#1B7FA6"}},
        {"command": "paint.setStroke", "params": {"ids": [bg, sun], "none": True}},
    ]})

    await r.call("vector_inspect", {"path": card, "preview": True},
        L("Open the card: the artboard, layers and objects as JSON, each with an id, and the card as the kit renders it.",
          "打开这张卡片：画板、图层和对象以 JSON 列出，每个都有 id，再加上 kit 渲染出来的卡片。"),
        L("The card as the kit rendered it: a dark blue card with the title, the date, and a blue circle.", "kit 渲染的卡片：深蓝底色，标题、日期，以及一个蓝色的圆。"))
    await r.call("vector_commands", {"path": card, "query": "set fill rectangle"},
        L("Search the command catalogue for the fill and for a rectangle.", "在命令目录里搜索填充和矩形的命令。"))
    ran = await r.call("vector_run", {"path": card, "draft": True, "steps": [
        {"command": "paint.setFill", "params": {"ids": [sun], "color": "#F2C14E"}},
        {"command": "shape.rectangle", "params": {"x": 60, "y": 410, "width": 150, "height": 44, "radius": 22}},
        {"command": "text.add", "params": {"x": 82, "y": 440, "text": "Free entry", "size": 20, "color": "#12384D"}}]},
        L("The request: make the circle a warm sun and add a “Free entry” badge. The edits go to a draft; the file stays as it was until a person merges.",
          "要求是：把圆改成暖色的太阳，再加一个“Free entry”的标签。修改写进草稿，在有人合并之前文件不变。"))
    badge = created_ids(ran)[0] if created_ids(ran) else None
    await r.call("vector_run", {"path": card, "draft": True, "steps": [
        {"command": "paint.setFill", "params": {"ids": [badge], "color": "#F2C14E"}},
        {"command": "paint.setStroke", "params": {"ids": [badge], "none": True}}]},
        L("Give the new badge the sun’s colour, by the id the last answer gave it.", "用上一次返回的 id，给新标签填上太阳的颜色。"))
    await r.call("vector_check", {"path": card, "draft": True},
        L("Check the draft: nothing off the artboard, no missing fonts.", "检查草稿：没有对象跑出画板，也不缺字体。"))
    await r.call("vector_inspect", {"path": card, "draft": True, "preview": True},
        L("Look at the card again as rendered now.", "再看一遍现在渲染出来的卡片。"),
        L("The card in the draft: the circle is now a yellow sun, and a yellow “Free entry” badge sits under the date.", "草稿中的卡片：圆变成了黄色的太阳，日期下面多了一个黄色的“Free entry”标签。"))
    await r.call("vector_draft_ready", {"path": card},
        L("Hand the draft to the person, who merges or discards it.", "把草稿交给人，由人合并或丢弃。"))
    return {
        "file": card,
        "fixture": L("An 800 × 500 card drawn by this script with the kit’s own commands before the session starts.",
                     "一张 800 × 500 的卡片，由本脚本在会话开始前用 kit 自己的命令画好。"),
    }


# ---------------------------------------------------------------- Photo

async def plan_photo(r: Recorder) -> dict:
    img = "Hills at dusk.psd"
    # Fixture: a landscape composed with the kit's own commands (a gradient sky, a sun, hills and
    # water as shape layers). No photograph and no third-party picture.
    await r.setup("photo_create", {"path": img, "size": {"width": 1200, "height": 800}})
    await r.setup("photo_run", {"path": img, "steps": [
        {"command": "gradient.fill.add", "params": {"from": [0, 0], "to": [0, 760], "stops": [[0, "#1d2b4f"], [0.55, "#c46a7c"], [1, "#f6b56b"]]}},
        {"command": "shape.add", "params": {"kind": "ellipse", "name": "Sun", "rect": [700, 300, 240, 240], "fill": "#ffd98a"}},
        {"command": "shape.add", "params": {"kind": "polygon", "sides": 3, "name": "Far hill", "rect": [520, 360, 900, 520], "fill": "#3a3558"}},
        {"command": "shape.add", "params": {"kind": "polygon", "sides": 3, "name": "Left hill", "rect": [-200, 330, 900, 560], "fill": "#2a2744"}},
        {"command": "shape.add", "params": {"kind": "polygon", "sides": 3, "name": "Near hill", "rect": [250, 470, 1000, 420], "fill": "#1d1b33"}},
        {"command": "shape.add", "params": {"kind": "rect", "name": "Lake", "rect": [0, 700, 1200, 100], "fill": "#151428"}},
    ]})

    await r.call("photo_inspect", {"path": img, "preview": True, "maxSize": 1200},
        L("Open the image: its layers as JSON, each with an id, and the picture as the kit renders it.",
          "打开这张图：图层以 JSON 列出，每个都有 id，再加上 kit 渲染出来的画面。"),
        L("The image as the kit rendered it: hills at dusk under a pink and orange sky, with a pale sun.", "kit 渲染的画面：粉橙色天空下黄昏的山丘，一轮淡黄的太阳。"))
    await r.call("photo_commands", {"path": img, "query": "hue saturation adjustment layer"},
        L("Search the command catalogue for an adjustment that changes the colours without touching the layers under it.",
          "在命令目录里搜索一种调整：改变颜色，但不改动下面的图层。"))
    await r.call("photo_run", {"path": img, "draft": True, "steps": [
        {"command": "layer.newAdjustmentLayer.hueSaturation", "params": {"hue": PHOTO_HUE, "saturation": 10}},
        {"command": "image.crop", "params": {"x": 0, "y": 125, "width": 1200, "height": 675}},
        {"command": "text.add", "params": {"x": 64, "y": 150, "text": "Morning in the hills", "size": 60, "color": "#ffffff"}}]},
        L("The request: a cool morning version, cropped to 16:9, with a title. An adjustment layer shifts the colours and stays editable; the crop and the title follow. All in a draft.",
          "要求是：做一个清冷的早晨版本，裁成 16:9，加上标题。调整图层改变颜色，之后还能再改；然后裁剪、加标题。全部写进草稿。"))
    await r.call("photo_check", {"path": img, "draft": True},
        L("Check the draft.", "检查草稿。"))
    await r.call("photo_inspect", {"path": img, "draft": True, "preview": True, "maxSize": 1200},
        L("Look at the image again as rendered now.", "再看一遍现在渲染出来的画面。"),
        L("The draft: the same scene shifted to morning colours (a blue sky, green hills, a lilac sun), cropped to 16:9, with the title “Morning in the hills”.", "草稿：同一个画面换成早晨的颜色（蓝天、绿山、淡紫的太阳），裁成 16:9，加上标题“Morning in the hills”。"))
    await r.call("photo_draft_ready", {"path": img},
        L("Hand the draft to the person, who merges or discards it. The layers stay editable in the .psd.",
          "把草稿交给人，由人合并或丢弃。图层在 .psd 里仍然可以编辑。"))
    return {
        "file": img,
        "fixture": L("A 1200 × 800 landscape composed by this script from a gradient and shape layers with the kit’s own commands, before the session starts. No photograph.",
                     "一张 1200 × 800 的风景，由本脚本在会话开始前用 kit 自己的命令，以渐变和形状图层拼成，不是照片。"),
    }


# ---------------------------------------------------------------- Scene

async def plan_scene(r: Recorder) -> dict:
    scene = "Still life.kscene"
    # Fixture: three primitives on a floor with materials and a studio light, made with
    # the kit's own commands.
    await r.setup("scene_create", {"path": scene})
    await r.setup("scene_run", {"path": scene, "steps": [
        {"command": "edit.delete", "params": {"objects": ["Cube"]}},
        {"command": "object.addPlane", "params": {"name": "Floor", "size": 40}},
        {"command": "object.addUvSphere", "params": {"name": "Ball", "radius": 0.8, "location": [-1.2, 0.3, 0.8], "segments": 64, "rings": 32}},
        {"command": "object.addCube", "params": {"name": "Block", "size": 1.2, "location": [1.1, 0.6, 0.6], "rotation": [0, 0, 25]}},
        {"command": "object.addTorus", "params": {"name": "Ring", "majorRadius": 0.55, "minorRadius": 0.17, "location": [0.2, -1.1, 0.17]}},
        {"command": "material.new", "params": {"name": "Clay", "baseColor": "#d9d4cc", "roughness": 0.9}},
        {"command": "material.assign", "params": {"material": "Clay", "objects": ["Floor"]}},
        {"command": "material.new", "params": {"name": "Teal", "baseColor": "#1b7fa6", "roughness": 0.35}},
        {"command": "material.assign", "params": {"material": "Teal", "objects": ["Ball"]}},
        {"command": "material.new", "params": {"name": "Sand", "baseColor": "#e3b86a", "roughness": 0.6}},
        {"command": "material.assign", "params": {"material": "Sand", "objects": ["Block", "Ring"]}},
        {"command": "light.studio", "params": {"target": [0, 0, 0.6], "preset": "product"}},
        {"command": "world.set", "params": {"color": "#c9ccd1", "strength": 0.6}},
    ]})
    view = {"view": "camera"}
    await r.call("scene_inspect", {"path": scene, "preview": True, "target": view, "maxSize": 1200},
        L("Open the scene: its objects, materials, lights and camera as JSON, and the view through the camera as the kit renders it.",
          "打开这个场景：对象、材质、灯光和摄像机以 JSON 列出，再加上 kit 渲染出来的摄像机视角。"),
        L("The scene through its camera, as the kit rendered it: a teal ball, a sand-coloured block and a ring on a light floor.", "kit 渲染的摄像机视角：浅色地面上一个蓝绿色的球、一个沙色的方块和一个圆环。"))
    await r.call("scene_commands", {"path": scene, "query": "material keyframe parent"},
        L("Search the command catalogue for materials, parenting and keyframes.", "在命令目录里搜索材质、父子关系和关键帧的命令。"))
    await r.call("scene_run", {"path": scene, "steps": [
        {"command": "material.set", "params": {"material": "Teal", "baseColor": "#e4572e", "roughness": 0.15}},
        {"command": "object.addIcoSphere", "params": {"name": "Pebble", "radius": 0.32, "subdivisions": 1, "location": [1.0, -0.6, 0.32]}},
        {"command": "material.assign", "params": {"material": "Teal", "objects": ["Pebble"]}},
        {"command": "object.addEmpty", "params": {"name": "Turntable", "location": [0, 0, 0]}},
        {"command": "object.parent", "params": {"objects": ["Ball", "Block", "Ring", "Pebble"], "parent": "Turntable"}},
        {"command": "animation.insertKey", "params": {"objects": ["Turntable"], "properties": ["rotation"], "frame": 1}},
        {"command": "object.transform", "params": {"objects": ["Turntable"], "rotation": [0, 0, 360]}},
        {"command": "animation.insertKey", "params": {"objects": ["Turntable"], "properties": ["rotation"], "frame": 97}},
        {"command": "animation.setInterpolation", "params": {"objects": ["Turntable"], "properties": ["rotation"], "interpolation": "linear"}}]},
        L("The request: make the ball glossy coral, add a small faceted pebble, and put the objects on a turntable that turns once in four seconds. This kit keeps no drafts, so the edit goes to the file, saved once.",
          "要求是：把球改成有光泽的珊瑚红，加一颗小的多面体石子，再把物体放到一个四秒转一圈的转台上。这个 kit 不保留草稿，修改直接写进文件，只保存一次。"))
    await r.call("scene_check", {"path": scene},
        L("Check the scene.", "检查场景。"))
    await r.call("scene_inspect", {"path": scene, "preview": True, "target": view, "maxSize": 1200},
        L("Look through the camera again. The clip is 48 previews of the turn, every other frame, each rendered by the kit.", "再从摄像机看一遍。这段视频是转台转动的 48 张预览，每隔一帧一张，都由 kit 渲染。"),
        L("Through the camera after the edit: the ball is now glossy coral and a faceted coral pebble lies in front of the block.", "修改后的摄像机视角：球变成了有光泽的珊瑚红，方块前面多了一颗同色的多面体石子。"))
    await r.call("scene_inspect", {"path": scene, "preview": True, "target": {"range": [0, 3.75], "frames": 6}, "maxSize": 1200},
        L("Look at the motion: six frames from the four-second turn, in one picture the kit draws.", "看运动：从四秒的转动里取六帧，由 kit 画成一张图。"),
        L("Six frames of the turntable’s turn, labelled with their times, as one sheet the kit rendered.", "kit 渲染的一张图：转台转动的六帧，每帧标有时间。"))
    # The turntable clip: through the camera, one preview every other frame of the turn, each drawn by
    # the kit (not part of the session's calls), put together with ffmpeg.
    frames = []
    for n in range(0, 96, 2):
        _, images, err, text = await r.raw("scene_inspect", {"path": scene, "preview": True, "target": {"view": "camera", "time": n / 24}, "maxSize": 960})
        if err or not images:
            raise SystemExit(f"scene: frame {n}: {text[:200]}")
        frames.append(images[0])
    r.clip("turntable", frames, fps=12, step=len(r.steps) - 2,
        alt=L("The coral ball, the block, the ring and the pebble turning once on the turntable: 48 previews the kit rendered, played as a clip.",
              "珊瑚红的球、方块、圆环和石子在转台上转一圈：kit 渲染的 48 张预览，连起来播放。"))
    return {
        "file": scene,
        "mediaNote": L("The clip is 48 previews the kit rendered through the scene’s camera, every other frame of the turn, put together with ffmpeg.",
                       "视频由 kit 通过场景摄像机渲染的 48 张预览（转动中每隔一帧一张）用 ffmpeg 连成。"),
        "fixture": L("Three primitives on a floor, with materials and a studio light, built by this script with the kit’s own commands before the session starts.",
                     "地面上的三个基本几何体，带材质和影棚灯光，由本脚本在会话开始前用 kit 自己的命令搭好。"),
    }


SCENE_BACKDROP_Z = 0


# ---------------------------------------------------------------- Motion

async def plan_motion(r: Recorder) -> dict:
    proj = "Concert title.kmotion"
    # Fixture: a four-second 1280 x 720 title card, made with the kit's own commands.
    await r.setup("motion_create", {"path": proj, "size": {"width": 1280, "height": 720}})
    await r.setup("motion_run", {"path": proj, "steps": [
        {"command": "comp.settings", "params": {"duration": 4}},
        {"command": "layer.newSolid", "params": {"name": "Background", "color": "#0f2233"}},
        {"command": "effect.apply", "params": {"effect": "Gradient Ramp", "params": {"Start of Ramp": [640, 300], "Start Color": "#1d4a63", "End of Ramp": [640, 1000], "End Color": "#08131d", "Ramp Shape": 2}}},
        {"command": "layer.newText", "params": {"text": "Spring concert", "name": "Title", "position": [640, 350], "size": 110, "fill": "#ffffff", "justify": "center", "style": "Bold"}},
        {"command": "layer.newText", "params": {"text": "Saturday 18 April, 7 pm", "name": "Date", "position": [640, 440], "size": 40, "fill": "#9fc3d4", "justify": "center"}},
    ]})
    first = await r.setup("motion_inspect", {"path": proj})
    layers = {l["name"]: l["id"] for l in first["details"]["info"]["layers"]}
    await r.setup("motion_export", {"path": proj, "format": "mp4", "to": "before.mp4"})

    sheet = {"range": [0, 3.9], "frames": 6}
    await r.call("motion_inspect", {"path": proj, "preview": True, "target": sheet, "maxSize": 1200},
        L("Open the project: its composition and layers as JSON, each with an id, and six frames of the four seconds as the kit renders them. The clip is the kit’s own export of the project as it is.",
          "打开这个项目：合成和图层以 JSON 列出，每个都有 id，再加上 kit 渲染的四秒里的六帧。视频是 kit 自己导出的当前项目。"),
        L("The title card before the edit: “Spring concert” and the date stand still over a dark blue background for four seconds.", "修改前的标题卡：深蓝背景上，“Spring concert”和日期静止四秒。"))
    await r.call("motion_commands", {"path": proj, "query": "text preset"},
        L("Search the command catalogue for text animations.", "在命令目录里搜索文字动画的命令。"))
    await r.call("motion_run", {"path": proj, "draft": True, "steps": [
        {"command": "layer.applyTextPreset", "params": {"layer": layers["Title"], "preset": "blurSlide", "start": 0.2}},
        {"command": "layer.setText", "params": {"layer": layers["Date"], "text": "Sunday 19 April, 6 pm", "fill": "#f2c14e"}},
        {"command": "layer.applyTextPreset", "params": {"layer": layers["Date"], "preset": "fadeUpCharacters", "start": 1.0}}]},
        L("The request: give the title an entrance, change the date and show it in amber, and bring the date in after the title. In a draft.",
          "要求是：给标题加一个出场动画，改日期并用琥珀色显示，让日期在标题之后出现。写进草稿。"))
    await r.call("motion_check", {"path": proj, "draft": True},
        L("Check the draft.", "检查草稿。"))
    await r.call("motion_inspect", {"path": proj, "preview": True, "draft": True, "target": sheet, "maxSize": 1200},
        L("Look at six frames of the draft: the title rises out of a blur word by word, and the date follows.", "看草稿的六帧：标题一个词一个词地从模糊中升起，日期随后出现。"),
        L("Six frames of the draft: “Spring concert” slides up out of a blur, then “Sunday 19 April, 6 pm” fades up in amber.", "草稿的六帧：“Spring concert”从模糊中滑上来，随后“Sunday 19 April, 6 pm”以琥珀色渐显。"))
    exported = await r.call("motion_export", {"path": proj, "draft": True, "format": "mp4", "to": "after.mp4"},
        L("Export the draft as a video: the kit renders every frame. This is the clip shown here.", "把草稿导出成视频：kit 渲染每一帧。这里播放的就是这段视频。"))
    await r.call("motion_draft_ready", {"path": proj},
        L("Hand the draft to the person, who merges or discards it.", "把草稿交给人，由人合并或丢弃。"))
    r.clip_from_video("before", r.ws / "before.mp4", 0, poster_at=3.5,
        alt=L("The kit’s export of the title card before the edit: the title and the date stand still.", "kit 导出的修改前的标题卡：标题和日期都是静止的。"))
    after = next((f["path"] for f in exported.get("files", []) if f.get("path", "").endswith(".mp4")), "after.mp4")
    r.clip_from_video("after", r.ws / after, len(r.steps) - 2, poster_at=3.5,
        alt=L("The kit’s export of the draft: the title slides up out of a blur, then the new date fades up in amber.", "kit 导出的草稿：标题从模糊中滑上来，随后新的日期以琥珀色渐显。"))
    return {
        "file": proj,
        "mediaNote": L("The clips are the kit’s own MP4 exports of the project before the edit and of the draft, scaled to 960 px wide and re-encoded smaller with ffmpeg.",
                       "视频是 kit 自己导出的 MP4（修改前的项目和草稿），用 ffmpeg 缩到 960 像素宽并重新压缩。"),
        "fixture": L("A four-second title card made by this script with the kit’s own commands before the session starts.",
                     "一段四秒的标题卡，由本脚本在会话开始前用 kit 自己的命令做好。"),
    }


PHOTO_HUE = -140


PLANS = {"slide": plan_slide, "sheet": plan_sheet, "doc": plan_doc, "pdf": plan_pdf, "vector": plan_vector, "photo": plan_photo, "scene": plan_scene, "motion": plan_motion}

LABELS = {
    "slide": {"name": "Slide", "kind": L("Slides", "幻灯片")},
}


def kit_source(kit: str, executable: str | None) -> dict:
    checkout = KITS_ROOT / f"kition-{kit}"
    if executable and str(checkout) in executable:
        commit = subprocess.run(["git", "-C", str(checkout), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        return {"build": "source", "commit": commit, "source": f"https://github.com/KitionAI/kition-{kit}/tree/{commit}"}
    return {"build": "release", "source": f"https://github.com/KitionAI/kition-{kit}"}


async def record(kit: str, kition: str) -> None:
    plan = PLANS[kit]
    sdk = subprocess.run([kition, "--version"], capture_output=True, text=True, check=True).stdout.strip()
    executable = os.environ.get(f"KITION_KIT_{kit.upper()}_BINARY")
    shutil.rmtree(PUBLIC / kit, ignore_errors=True)
    with tempfile.TemporaryDirectory(prefix=f"khp-record-{kit}-") as tmp:
        ws = Path(tmp) / "workspace"
        ws.mkdir()
        params = StdioServerParameters(command=kition, args=["mcp", "--workspace", str(ws), "--no-install"], env=dict(os.environ), cwd=tmp)
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                init = await session.initialize()
                tools = [t.name for t in (await session.list_tools()).tools if t.name.startswith(kit + "_")]
                # The client checks each result against the tool's output schema. A mismatch is the
                # server's bug, not the session's: note it (printed, and kept in the JSON) and go on.
                mismatches: list[str] = []
                check = session._validate_tool_result

                async def tolerant(name, result, check=check, mismatches=mismatches):
                    try:
                        await check(name, result)
                    except RuntimeError as e:
                        mismatches.append(f"{name}: {e}"[:300])
                        print(f"  output schema mismatch: {name}: {e}"[:300], file=sys.stderr)

                session._validate_tool_result = tolerant
                rec = Recorder(session, kit, Path(tmp))
                rec.ws = ws
                meta = await plan(rec)
    interface = next((s["result"].get("interface") for s in rec.steps if isinstance(s.get("result"), dict) and s["result"].get("interface")), None)
    m = re.match(r"(\S+) (kit\.[a-z]+)@(\S+)", interface or "")
    manifest = json.loads((KITS_ROOT / f"kition-{kit}" / "kit.json").read_text())
    src = kit_source(kit, executable)
    out = {
        "id": kit,
        "kind": "recording",
        "recorded": date.today().isoformat(),
        "driver": "scripted",
        "driverNote": L(
            f"Every call was made by a fixed script (scripts/record-kits.py), not chosen by a model. Kit {manifest['name']} {manifest['version']}, served over MCP by kition {sdk.split()[1]} (the Kition SDK’s command line).",
            f"每次调用都由固定脚本（scripts/record-kits.py）发出，不是模型选的。kit：{manifest['name']} {manifest['version']}，由 kition {sdk.split()[1]}（Kition SDK 的命令行）通过 MCP 提供。",
        ),
        "kit": {
            "id": manifest["id"],
            "name": manifest["name"],
            "version": m.group(3) if m else manifest["version"],
            "level": manifest.get("level"),
            "interface": interface,
            "repo": f"KitionAI/kition-{kit}",
            **src,
            "server": f"{init.serverInfo.name} {init.serverInfo.version}",
            "sdk": sdk,
            "tools": tools,
        },
        "file": meta["file"],
        "fixture": meta["fixture"],
        **({"mediaNote": meta["mediaNote"]} if meta.get("mediaNote") else {}),
        **({"schemaMismatches": sorted(set(m.split(":")[0] + ": " + m.split("tool ", 1)[-1] for m in mismatches))} if mismatches else {}),
        "steps": rec.steps,
    }
    path = SESSIONS / f"{kit}.json"
    path.write_text(json.dumps(out, indent="\t", ensure_ascii=False) + "\n")
    print(f"wrote {path.relative_to(SITE)} ({len(rec.steps)} steps, {rec.images} previews)", file=sys.stderr)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kition", required=True, help="the kition executable (Kition SDK command line)")
    ap.add_argument("kits", nargs="+", choices=sorted(PLANS))
    a = ap.parse_args()
    for kit in a.kits:
        print(f"{kit}:", file=sys.stderr)
        asyncio.run(record(kit, a.kition))


if __name__ == "__main__":
    main()
