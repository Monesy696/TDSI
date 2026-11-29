#!/usr/bin/env python3
"""Build dependency-free, reproducible research visuals from public sources."""
import csv
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs/assets"
COLORS = {"idea": "#cfbaff", "hypothesis": "#ebc68f", "partial": "#91bdf2", "implemented": "#8fe0c2", "evidence": "#8fe0c2"}
LABELS = {"idea": "原始思想 / 研究立场", "hypothesis": "理论假说 / 待验证", "partial": "工程部分覆盖", "implemented": "已有工程实现", "evidence": "实测 / 含限制"}


def txt(x, y, value, size=18, fill="#e8edf3", weight=400, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" {extra}>{html.escape(str(value))}</text>'


def wrap(value, width):
    # Chinese glyphs take roughly two Latin columns at these sizes.
    total = sum(2 if ord(char) > 255 else 1 for char in value)
    line_count = max(1, (total + width - 1) // width)
    width = (total + line_count - 1) // line_count
    lines, line, count = [], "", 0
    for char in value:
        advance = 2 if ord(char) > 255 else 1
        if count + advance > width and char not in "，。；：、！？）】":
            lines.append(line)
            line, count = "", 0
        line += char
        count += advance
    if line:
        lines.append(line)
    return lines


def svg(width, height, title, description, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
<title id="title">{html.escape(title)}</title><desc id="desc">{html.escape(description)}</desc>
<defs><pattern id="grid" width="36" height="36" patternUnits="userSpaceOnUse"><path d="M 36 0 L 0 0 0 36" fill="none" stroke="#233044" stroke-width="0.7"/></pattern><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10" fill="none" stroke="#8fe0c2" stroke-width="1.5"/></marker></defs>
<rect width="{width}" height="{height}" rx="24" fill="#0d1522"/><rect width="{width}" height="{height}" fill="url(#grid)" opacity="0.35"/>
<g font-family="'Noto Sans CJK SC','Microsoft YaHei','PingFang SC',sans-serif">{body}</g></svg>\n'''


def build():
    data = json.loads((ROOT / "docs/research-map.json").read_text())
    rows = list(csv.DictReader((ROOT / "core/results/pilot/summary.csv").open(newline="")))
    ASSETS.mkdir(parents=True, exist_ok=True)
    hero = txt(64, 54, "OPEN RESEARCH  /  TRUST · ABSTRACTION · GROWTH", 16, "#8fe0c2", 600, 'letter-spacing="2"')
    hero += txt(55, 201, "TDSI", 142, "#f1f1e7", 700, 'letter-spacing="-7"')
    hero += txt(64, 258, "信任驱动的自生长智能", 36, "#f1f1e7", 500)
    hero += txt(66, 303, "让可信结构支持未知探索，让抽象打开新的问题空间。", 22, "#a5b4c6")
    hero += '<g transform="translate(1055 183)"><circle r="111" fill="none" stroke="#37405b"/><ellipse rx="140" ry="53" transform="rotate(-35)" fill="none" stroke="#8fe0c2"/><ellipse rx="140" ry="53" transform="rotate(35)" fill="none" stroke="#bca5f0"/><circle r="38" fill="#142e30" stroke="#8fe0c2"/><circle cx="107" cy="-80" r="8" fill="#8fe0c2"/><circle cx="-95" cy="90" r="6" fill="#bca5f0"/></g>'
    hero += '<path d="M64 345H1316" stroke="#344155"/>'
    for i, (en, cn) in enumerate([("UNDERSTAND", "理论体系让人理解"), ("VERIFY", "实验结果让人信任"), ("PARTICIPATE", "开放研究让人留下")]):
        x = 66 + i * 424
        hero += txt(x, 383, en, 12, "#8fe0c2", 600, 'letter-spacing="2"') + txt(x, 418, cn, 23, "#e8edf3", 500)
    (ASSETS / "hero.svg").write_text(svg(1380, 458, "TDSI · 信任驱动的自生长智能", "理论体系负责让人理解，实验结果负责让人信任，开放式研究负责让人愿意留下来。", hero))

    body = txt(56, 56, "THE COMPLETE RESEARCH LANDSCAPE", 14, "#8fe0c2", 600, 'letter-spacing="2"')
    body += txt(56, 111, "TDSI 理论全景", 43, "#f1f1e7", 600)
    body += txt(56, 151, "24 个概念 · 8 个层次 · 完整愿景与工程覆盖分开阅读", 21, "#a5b4c6")
    for i, status in enumerate(["idea", "hypothesis", "partial", "evidence"]):
        x = 58 + i * 335
        label = "实现 / 有限实测" if status == "evidence" else LABELS[status]
        body += f'<circle cx="{x}" cy="190" r="5" fill="{COLORS[status]}"/>' + txt(x + 15, 196, label, 17, "#bdc8d6")
    for i, group in enumerate(data["groups"]):
        y = 250 + i * 250
        body += txt(56, y, group["label"], 23, "#f1f1e7", 600)
        body += txt(56, y + 31, group["caption"], 17, "#91a0b4")
        nodes = [n for n in data["nodes"] if n["group"] == group["id"]]
        for j, n in enumerate(nodes):
            x, top, color = 56 + j * 450, y + 52, COLORS[n["status"]]
            body += f'<rect x="{x}" y="{top}" width="428" height="156" rx="14" fill="#152030" stroke="#334155"/>'
            body += f'<rect x="{x}" y="{top+20}" width="3" height="116" rx="1" fill="{color}"/>'
            body += txt(x + 20, top + 26, n["en"], 11, color, 500, 'letter-spacing="1"')
            body += txt(x + 20, top + 60, n["title"], 23, "#edf0ed", 600)
            for k, line in enumerate(wrap(n["summary"], 45)):
                body += txt(x + 20, top + 92 + k * 23, line, 16, "#b4c0d0")
            body += txt(x + 20, top + 140, LABELS[n["status"]], 12, color)
        if i in (1, 2, 6):
            for x in (485, 935):
                body += f'<path d="M{x} {y+130}h20" stroke="#8fe0c2" stroke-width="1.5" marker-end="url(#arrow)"/>'
    y = 2295
    body += '<rect x="56" y="2245" width="1328" height="202" rx="14" fill="#14272a" stroke="#39625e"/>'
    body += txt(80, y, "把层次连接起来的三条递归路径", 23, "#8fe0c2", 600)
    for k, line in enumerate([
        "成长：候选提名 → 独立验证 → 节点授权 / TAU → MRA → 新表示与新问题 → 再提名",
        "纠错：反例 / 漂移 / 依赖更新 → 撤回并复核 → LAU → 新证据唤醒 → 创新循环",
        "延续：认知检查点 → 隔离 CART / 分叉成长 → 独立检验与回归 → 选择性融合"
    ]):
        body += txt(80, y + 41 + k * 34, line, 19, "#d3e0dc")
    body += txt(56, 2490, "箭头表示候选机制关系；颜色表示当前证据身份。完整关系与来源见交互图谱。", 17, "#a5b4c6")
    body += txt(56, 2524, "本图不构成总体成长假说已获证实的声明。来源：docs/research-map.json · 2026-11-29", 15, "#7e91a7")
    (ASSETS / "theory-panorama.svg").write_text(svg(1440, 2560, "TDSI 完整可视化理论全景", "八层二十四个概念，覆盖研究锚点、双循环、MRA、TAU与LAU、主动成长、连续性与CART、两阶段架构及成长指标。", body))

    body = txt(56, 60, "HOW THE IDEAS EVOLVED", 14, "#8fe0c2", 600, 'letter-spacing="2"') + txt(56, 115, "思想不是版本号，是问题不断展开", 37, "#f1f1e7", 600)
    for i, item in enumerate(data["timeline"]):
        y = 190 + i * 124
        if i < len(data["timeline"]) - 1:
            body += f'<path d="M78 {y+12}V{y+124}" stroke="#384c61" stroke-width="2"/>'
        body += f'<circle cx="78" cy="{y}" r="8" fill="{("#8fe0c2" if i==6 else "#cfbaff")}"/>'
        body += txt(108, y + 7, item["tag"], 20, "#8fe0c2", 600)
        body += txt(327, y + 7, item["title"], 24, "#edf0ed", 600)
        body += txt(327, y + 45, item["change"], 18, "#a5b4c6")
    body += txt(56, 1080, "早期时间缺口保留；4.0 是确认检查点，4.1–4.3 是讨论标签，Core 是代码版本。", 17, "#a5b4c6")
    (ASSETS / "idea-evolution.svg").write_text(svg(1380, 1120, "TDSI 思想发展过程", "从熟练行为的信任启发到结构重组、问题空间扩张、共同检查点、节点授权、分布式愿景和真实试运行。", body))

    body = txt(56, 56, "EVIDENCE, WITH ITS LIMITS", 14, "#8fe0c2", 600, 'letter-spacing="2"') + txt(56, 109, "EXP-001：让结果保持完整", 37, "#f1f1e7", 600)
    body += txt(56, 151, "20 个配对种子 · 4 组 · 3,200 条学习任务 · 集中式符号 pilot", 21, "#a5b4c6")
    for x, value, label in [(56, "+5 / 800", "D 相对 C 多解决的任务"), (506, "6 / 12 = 6 / 12", "C 与 D 最终探测持平"), (956, "0 / 2", "四组保留高阶模板通过数")]:
        body += f'<rect x="{x}" y="190" width="428" height="122" rx="12" fill="#152030" stroke="#334155"/>'
        body += txt(x + 20, 245, value, 34, "#8fe0c2", 600) + txt(x + 20, 282, label, 18, "#b4c0d0")
    body += txt(56, 358, "各组全程成功数 / 800", 20, "#edf0ed", 600)
    for i, row in enumerate(rows):
        y = 397 + i * 56
        width = int(row["solved"]) / 800 * 850
        body += txt(56, y + 8, row["arm"], 20, "#e8edf3", 600)
        body += f'<rect x="100" y="{y-14}" width="850" height="26" rx="4" fill="#223044"/><rect x="100" y="{y-14}" width="{width:.3f}" height="26" rx="4" fill="{("#8fe0c2" if row["arm"]=="D" else "#6b8ba8")}"/>'
        body += txt(976, y + 8, row["solved"] + " / 800", 20, "#e8edf3")
    body += txt(56, 662, "D 的平均逻辑工作单位约低 2%；该代理计量不代表真实速度。", 20, "#d6c49d")
    body += txt(56, 704, "模板重叠、累计预算未严格匹配、基线强度限制解释；总体成长假说仍开放。", 19, "#a5b4c6")
    body += txt(56, 747, "数值由 core/results/pilot/summary.csv 生成；下一步：EXP-001-R1 强对照与等预算。", 16, "#7e91a7")
    (ASSETS / "pilot-evidence.svg").write_text(svg(1440, 790, "EXP-001 实测与局限", "A B C D 分别解决620、646、642、647题；C D最终探测同为6/12，所有组的两类高阶模板均未通过。", body))

    payload = {**data, "evidence": rows, "labels": LABELS}
    template = (ROOT / "docs/templates/atlas.html").read_text()
    # Escape HTML end tags in embedded JSON, even though current sources are owned.
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (ROOT / "docs/index.html").write_text(template.replace("__RESEARCH_DATA__", encoded))


if __name__ == "__main__":
    build()
