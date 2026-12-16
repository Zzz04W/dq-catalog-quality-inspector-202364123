#!/usr/bin/env python3
"""生成题目A报告所需的两张可复现 SVG 图。数据源为质量巡检结果汇总.xlsx。"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / '图表'
OUT.mkdir(parents=True, exist_ok=True)

TABLES = [
    ('products', 400, 38),
    ('customers', 2500, 2118),
    ('orders', 25997, 24498),
    ('refunds', 200, 47),
]
DIMS = [
    ('完整性', 73.60), ('唯一性', 99.27), ('规范性', 82.77),
    ('有效性', 97.37), ('准确性', 94.64), ('时效性', 99.36),
]


def esc(s: str) -> str:
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def chart1():
    w, h = 1400, 860
    x0, y0, cw, ch = 130, 120, 1150, 600
    maxv = 26000
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             '<rect width="100%" height="100%" fill="#ffffff"/>',
             '<text x="40" y="58" font-family="PingFang SC, Microsoft YaHei, sans-serif" font-size="30" font-weight="700" fill="#162a47">图1 按表的记录数与问题命中次数对比</text>',
             '<text x="40" y="92" font-family="PingFang SC, Microsoft YaHei, sans-serif" font-size="16" fill="#64748b">统计口径：v2 全表；问题数为六维度规则命中次数之和，未按行去重</text>']
    for i in range(6):
        v = maxv * i / 5
        y = y0 + ch - ch * i / 5
        parts.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0+cw}" y2="{y:.1f}" stroke="#dbe4ef"/>')
        parts.append(f'<text x="{x0-12}" y="{y+5:.1f}" text-anchor="end" font-size="14" fill="#64748b">{int(v):,}</text>')
    group = cw / len(TABLES)
    for i, (name, records, issues) in enumerate(TABLES):
        cx = x0 + group * (i + .5)
        bw = 64
        for j, (val, color, label) in enumerate([(records, '#4472c4', '记录数'), (issues, '#f0a43a', '问题命中次数')]):
            bh = ch * val / maxv
            x = cx - bw - 6 + j * (bw + 12)
            y = y0 + ch - bh
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{bh:.1f}" rx="4" fill="{color}"/>')
            parts.append(f'<text x="{x+bw/2:.1f}" y="{y-8:.1f}" text-anchor="middle" font-size="15" font-weight="700" fill="#1c2733">{val:,}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{y0+ch+32}" text-anchor="middle" font-size="16" fill="#1c2733">{esc(name)}</text>')
    parts += [
        f'<line x1="{x0}" y1="{y0+ch}" x2="{x0+cw}" y2="{y0+ch}" stroke="#94a3b8"/>',
        '<rect x="130" y="760" width="18" height="18" fill="#4472c4"/><text x="158" y="775" font-size="16" fill="#1c2733">记录数（行）</text>',
        '<rect x="330" y="760" width="18" height="18" fill="#f0a43a"/><text x="358" y="775" font-size="16" fill="#1c2733">问题命中次数（次）</text>',
        '<text x="40" y="815" font-size="14" fill="#64748b">图注：订单表和客户表贡献了主要问题命中；图中每个数值可回到《质量巡检结果汇总.xlsx》“质量分”“质量规则清单”工作表复核。</text>',
        '</svg>',
    ]
    (OUT / '图1_按表记录数与问题数对比.svg').write_text('\n'.join(parts), encoding='utf-8')


def chart2():
    w, h = 1400, 860
    x0, y0, cw, ch = 140, 120, 1120, 600
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             '<rect width="100%" height="100%" fill="#ffffff"/>',
             '<text x="40" y="58" font-family="PingFang SC, Microsoft YaHei, sans-serif" font-size="30" font-weight="700" fill="#162a47">图2 按质量维度的得分对比</text>',
             '<text x="40" y="92" font-family="PingFang SC, Microsoft YaHei, sans-serif" font-size="16" fill="#64748b">统计口径：四表等权平均，满分100分；明细见质量巡检结果汇总.xlsx“质量分”工作表</text>']
    for i in range(6):
        v = 100 * i / 5
        y = y0 + ch - ch * i / 5
        parts.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0+cw}" y2="{y:.1f}" stroke="#dbe4ef"/>')
        parts.append(f'<text x="{x0-12}" y="{y+5:.1f}" text-anchor="end" font-size="14" fill="#64748b">{int(v)}</text>')
    group = cw / len(DIMS)
    for i, (name, val) in enumerate(DIMS):
        cx = x0 + group * (i + .5)
        bw = 92
        bh = ch * val / 100
        x = cx - bw / 2
        y = y0 + ch - bh
        color = '#4472c4' if val >= 90 else '#f0a43a'
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{bh:.1f}" rx="4" fill="{color}"/>')
        parts.append(f'<text x="{cx:.1f}" y="{y-10:.1f}" text-anchor="middle" font-size="17" font-weight="700" fill="#1c2733">{val:.2f}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{y0+ch+32}" text-anchor="middle" font-size="17" fill="#1c2733">{esc(name)}</text>')
    parts += [
        f'<line x1="{x0}" y1="{y0+ch}" x2="{x0+cw}" y2="{y0+ch}" stroke="#94a3b8"/>',
        '<text x="130" y="775" font-size="16" fill="#64748b">注：规范性平均得分最低，主要受客户日期多格式、渠道别名与品类写法影响；时效性得分最高，但仍存在 282 行订单时间倒挂。</text>',
        '<text x="130" y="810" font-size="14" fill="#94a3b8">数据点来自“质量分”工作表四表得分的算术平均；本图用矢量格式输出，分辨率不受缩放影响。</text>',
        '</svg>',
    ]
    (OUT / '图1_按表的记录数与问题数对比.svg').write_text('\n'.join(parts), encoding='utf-8')


def chart2():
    w, h = 1400, 860
    x0, y0, cw, ch = 140, 120, 1120, 600
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             '<rect width="100%" height="100%" fill="#ffffff"/>',
             '<text x="40" y="58" font-family="PingFang SC, Microsoft YaHei, sans-serif" font-size="30" font-weight="700" fill="#162a47">图2 按质量维度的得分对比</text>',
             '<text x="40" y="92" font-family="PingFang SC, Microsoft YaHei, sans-serif" font-size="16" fill="#64748b">统计口径：四表各维度得分的算术平均；基准日 2026-12-01</text>']
    for i in range(11):
        v = i * 10
        y = y0 + ch - ch * i / 10
        parts.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0+cw}" y2="{y:.1f}" stroke="#dbe4ef"/>')
        parts.append(f'<text x="{x0-12}" y="{y+5:.1f}" text-anchor="end" font-size="14" fill="#64748b">{v}</text>')
    group = cw / len(DIMS)
    for i, (name, val) in enumerate(DIMS):
        cx = x0 + group * (i + .5)
        bw = 92
        bh = ch * val / 100
        x = cx - bw / 2
        y = y0 + ch - bh
        color = '#4472c4' if val >= 90 else '#f0a43a'
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{bh:.1f}" rx="4" fill="{color}"/>')
        parts.append(f'<text x="{cx:.1f}" y="{y-10:.1f}" text-anchor="middle" font-size="17" font-weight="700" fill="#1c2733">{val:.2f}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{y0+ch+32}" text-anchor="middle" font-size="17" fill="#1c2733">{esc(name)}</text>')
    parts += [
        f'<line x1="{x0}" y1="{y0+ch}" x2="{x0+cw}" y2="{y0+ch}" stroke="#94a3b8"/>',
        '<text x="130" y="775" font-size="16" fill="#64748b">图注：规范性平均得分最低，主要受客户日期多格式、渠道别名与品类写法影响；时效性得分最高，但仍存在 282 行订单时间倒挂。</text>',
        '<text x="130" y="810" font-size="14" fill="#94a3b8">数据点来自“质量分”工作表四表得分的算术平均；本图用矢量格式输出，分辨率不受缩放影响。</text>',
        '</svg>',
    ]
    (OUT / '图2_按质量维度的得分对比.svg').write_text('\n'.join(parts), encoding='utf-8')


if __name__ == '__main__':
    chart1()
    chart2()
    print(f'generated 2 SVG charts in {OUT}')
