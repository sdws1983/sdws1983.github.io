"""Build the reading library from editable papers.json. Python 3, stdlib only."""
from collections import Counter
from html import escape
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent
LEVELS = ('必读', '推荐', '选读')
LEVEL_CLASS = {'必读': 'required', '推荐': 'recommended', '选读': 'optional'}


def text(value):
    return escape(str(value or ''), quote=True)


def link(url, label):
    if not url.startswith('https://'):
        raise ValueError(f'Expected HTTPS link: {url}')
    return f'<a href="{text(url)}" target="_blank" rel="noopener noreferrer">{text(label)}</a>'


def field(label, value):
    return f'<div><dt>{text(label)}</dt><dd>{text(value)}</dd></div>' if value else ''


def paper_card(p):
    level = LEVEL_CLASS[p['level']]
    url = 'https://doi.org/' + p['doi']
    citation = f"{p['authors']} ({p['year']}). {p['journal']}. {p['volume_pages']}"
    badges = f'<span class="level-badge level-{level}">{p["level"]}</span><span class="type-badge">{text(p["type"])}</span>'
    if p['status'] not in ('正式发表', '专著章节'):
        badges += f'<span class="status-badge">{text(p["status"])}</span>'
    if p['corrections']:
        badges += '<span class="status-badge">有关联更正</span>'
    tags = ''.join(f'<span>{text(tag)}</span>' for tag in p['tags'])
    fields = field('阅读与使用边界', p['boundary']) + field('研究对象', p['organism'])
    fields += field('版本状态', p['status']) + field('在线 / 首次发表日期', p['online_date'])
    if '混合记录' in p['status']:
        fields += field('记录说明', p['record_note'])
    if p['corrections']:
        fields += '<div><dt>关联更正</dt><dd>' + ' · '.join(link(u, f'更正 {i+1}') for i,u in enumerate(p['corrections'])) + '</dd></div>'
    fields += '<div><dt>核对来源</dt><dd>' + ' · '.join(link(u, f'来源 {i+1}') for i,u in enumerate(p['sources'])) + '</dd></div>'
    return f'''<article class="paper-card" id="{p['id']}" data-type="{text(p['type'])}" data-level="{p['level']}" data-year="{p['year']}">
<div class="paper-year">{p['year']}<span>{p['id']}</span></div><div class="paper-content">
<div class="paper-badges">{badges}</div>
<h3 class="title-{level}">{link(url,p['title'])}</h3>
<p class="citation">{text(citation)}</p><p class="paper-subcategory">{text(p['subcategory'])}</p>
<p class="reading-note">{text(p['note'])}</p><div class="paper-tags" aria-label="类别标签">{tags}</div>
<details><summary>阅读边界与书目信息</summary><div class="reading-detail"><dl>{fields}</dl>
<div class="paper-links">{link(url,'阅读原文')}<span class="doi">DOI: {text(p['doi'])}</span><a href="#{p['id']}">本条链接</a></div></div></details>
</div></article>'''


def markdown(data, papers):
    counts = Counter(p['level'] for p in papers)
    count_note = '，'.join(f'{level}{counts[level]}篇' for level in LEVELS)
    lines = ['# 研究文献阅读库', '', f"更新日期：{data['updated']}", '',
             f"{len(data['directions'])}个方向，共{len(papers)}条记录。{count_note}。", '',
             '注释依据摘要与公开书目信息整理。版本状态、关联更正和阅读边界逐条保留。', '']
    for group in data['directions']:
        lines += [f"## {group['name']}", '', group['description'], '']
        for p in group['papers']:
            lines += [f"### {p['id']} · {p['level']} · {p['year']} · {p['title']}", '',
                      f"{p['authors']} ({p['year']}). {p['journal']}. {p['volume_pages']}", '',
                      f"类型：{p['type']}。子方向：{p['subcategory']}。版本：{p['status']}。", '',
                      f"原文：https://doi.org/{p['doi']}", '',
                      f"研究对象：{p['organism']}", '', f"标签：{'；'.join(p['tags'])}", '',
                      f"阅读提示：{p['note']}", '', f"阅读边界：{p['boundary']}", '']
            if p['record_note']:
                lines += [f"书目核对：{p['record_note']}", '']
            if p['corrections']:
                lines += ['关联更正：' + '；'.join(p['corrections']), '']
            lines += ['核对来源：' + '；'.join(p['sources']), '']
    (ROOT / 'reading-guide.md').write_text('\n'.join(lines), encoding='utf-8')


def main():
    data = json.loads((ROOT / 'papers.json').read_text(encoding='utf-8'))
    groups = data['directions']
    papers = [p for group in groups for p in group['papers']]
    assert len({g['id'] for g in groups}) == len(groups) == 7
    assert len({p['id'] for p in papers}) == len(papers), 'Duplicate record ID'
    for p in papers:
        assert p['level'] in LEVELS and re.fullmatch(r'R\d{4}', p['id'])
        assert re.fullmatch(r'10\.\d{4,9}/\S+', p['doi'])
        assert all(p[k] for k in ('title','type','subcategory','note','boundary','status','authors','journal'))
    counts = Counter(p['level'] for p in papers)
    types = Counter(p['type'] for p in papers)
    for group in groups:
        group['papers'].sort(key=lambda p:(LEVELS.index(p['level']),p['year'],p['id']))
    hub = (ROOT.parent / 'index.html').read_text(encoding='utf-8')
    header = re.search(r'<header class="site-header">.*?</header>',hub,re.S)[0]
    footer = re.search(r'<footer class="site-footer">.*?</footer>',hub,re.S)[0]
    options = ''.join(f'<option value="{g["id"]}">{text(g["name"])}</option>' for g in groups)
    type_options = ''.join(f'<option value="{text(t)}">{text(t)}（{n}）</option>' for t,n in types.items())
    level_options = ''.join(f'<option value="{level}">{level}（{counts[level]}）</option>' for level in LEVELS)
    nav = ''.join(f'<a href="#direction-{g["id"]}"><span>{g["id"]}</span>{text(g["name"])}<small>{len(g["papers"])}</small></a>' for g in groups)
    sections = []
    for group in groups:
        c = Counter(p['level'] for p in group['papers'])
        breakdown = ' · '.join(f'{level} {c[level]}' for level in LEVELS)
        cards = ''.join(paper_card(p) for p in group['papers'])
        sections.append(f'''<section class="direction" id="direction-{group['id']}" data-direction="{group['id']}">
<div class="direction-heading"><span class="direction-letter">{group['id']}</span><div><h2>{text(group['name'])}</h2><p class="core-question">{text(group['description'])}</p><p class="level-breakdown">{breakdown}</p></div><span class="direction-count">{len(group['papers'])} 篇</span></div>
<div class="paper-list">{cards}</div></section>''')
    css_version = hashlib.sha256((ROOT/'paper.css').read_bytes()).hexdigest()[:10]
    js_version = hashlib.sha256((ROOT/'paper.js').read_bytes()).hexdigest()[:10]
    total = len(papers)
    page = f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#071f1b">
<title>研究文献阅读库 — HuangLab</title><meta name="description" content="七个研究方向、{total}条文献，分为必读{counts['必读']}篇、推荐{counts['推荐']}篇与选读{counts['选读']}篇。附中文注释、类别标签、阅读边界及原文链接。">
<link rel="stylesheet" href="/site.css"><link rel="stylesheet" href="/lab-docs/docs.css"><link rel="stylesheet" href="paper.css?v={css_version}"></head>
<body data-page="lab-docs" data-title-en="Research Reading — HuangLab" data-title-zh="研究文献阅读库 — HuangLab"><a class="skip-link" href="#main">跳到正文</a>{header}
<main id="main"><section class="document-hero paper-hero"><div class="wrap"><div class="breadcrumb"><a href="/">首页</a> / <a href="/lab-docs/">实验室文档</a> / 文献阅读</div>
<p class="eyebrow">HUANGLAB / READING COLLECTION</p><h1>按研究方向，<br>读懂关键文献。</h1><p class="document-subtitle">七个研究方向，从必读与推荐文献开始，按课题需要延伸阅读。</p>
<div class="collection-stats"><span><strong>{total}</strong> 文献条目</span><span><strong>{len(groups)}</strong> 研究方向</span><span><strong>{counts['必读']}</strong> 必读</span><span><strong>{counts['推荐']}</strong> 推荐</span><span><strong>{counts['选读']}</strong> 选读</span></div>
<div class="document-actions"><a href="#reading-list">浏览文献</a><a href="reading-guide.md" download>下载完整导读</a><button type="button" id="print-page">打印 / 保存 PDF</button></div></div></section>
<section class="collection-intro wrap"><p><span class="level-badge level-required">必读</span> 建立核心知识框架。<span class="level-badge level-recommended">推荐</span> 拓展方法与研究设计。<span class="level-badge level-optional">选读</span> 按课题需要查阅。<br>展开每条文献可查看阅读边界、版本状态和核对来源。</p>
<details class="scope-note"><summary>关于分类、版本与注释</summary><p>每条文献设一个主方向，交叉主题保留为标签。各方向默认按阅读等级、年份排列，也可切换为年份顺序。注释基于摘要与公开书目信息整理；具体证据和适用范围见逐篇阅读边界。预印本、待确认记录与关联更正均已单列标记。</p><p>内容更新：<time datetime="{data['updated']}">{data['updated']}</time>。共{total}条记录。</p></details></section>
<div class="wrap reading-layout" id="reading-list"><aside class="reading-sidebar"><p class="sidebar-label">研究方向 / DIRECTIONS</p><nav aria-label="研究方向">{nav}</nav><a class="back-hub" href="/lab-docs/">返回实验室文档</a></aside>
<div class="reading-main"><form class="filters" id="filters" hidden role="search" aria-label="筛选文献"><label class="search-label">搜索文献<input id="search" type="search" placeholder="题名、作者、标签、记录编号或 DOI…" autocomplete="off"></label>
<div class="filter-row"><label>研究方向<select id="direction"><option value="all">全部方向</option>{options}</select></label><label>阅读等级<select id="level"><option value="all">全部等级（{total}）</option><option value="core">必读＋推荐（{counts['必读']+counts['推荐']}）</option>{level_options}</select></label><label>文献类型<select id="type"><option value="all">全部类型</option>{type_options}</select></label><label>方向内排序<select id="sort"><option value="level">阅读等级优先</option><option value="oldest">年份从早到晚</option><option value="newest">年份从新到旧</option></select></label><button type="reset">重置</button></div>
<div class="filter-status"><span id="result-count" role="status" aria-live="polite">显示 {total} / {total} 篇</span><button type="button" id="expand-all" aria-pressed="false">展开全部详情</button></div></form>
<noscript><p>文献已按方向与阅读等级完整列出。启用 JavaScript 可使用搜索和筛选。</p></noscript><p id="empty-state" hidden>没有匹配的文献，请更换关键词或重置筛选。</p>{''.join(sections)}
<p class="reading-end">记录问题、方法与证据，也记录结论成立的条件。</p></div></div></main>{footer}<script src="/site.js" defer></script><script src="paper.js?v={js_version}" defer></script></body></html>'''
    (ROOT/'index.html').write_text(page+'\n',encoding='utf-8')
    markdown(data,papers)
    print(f'Built {len(groups)} directions, {total} records: '+', '.join(f'{level} {counts[level]}' for level in LEVELS))


if __name__ == '__main__':
    main()
