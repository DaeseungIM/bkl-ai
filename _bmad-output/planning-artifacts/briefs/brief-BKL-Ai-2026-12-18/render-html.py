"""Render the brief and its appendix into one offline HTML review document."""
from pathlib import Path
import html
import re

ROOT = Path(__file__).resolve().parent


def inline(text):
    tokens = []

    def stash(markup):
        tokens.append(markup)
        return f'\x00{len(tokens)-1}\x00'

    text = re.sub(r'`([^`]+)`', lambda m: stash('<code>' + html.escape(m[1]) + '</code>'), text)

    def link(m):
        label, url = m.groups()
        url = '#appendix' if url == 'addendum.md' else url
        if not (url.startswith('https://') or url.startswith('#')):
            return html.escape(label)
        extra = ' target="_blank" rel="noopener noreferrer"' if url.startswith('https://') else ''
        return stash(f'<a href="{html.escape(url, quote=True)}"{extra}>{html.escape(label)}</a>')

    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', link, text)
    text = html.escape(text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    for i, token in enumerate(tokens):
        text = text.replace(f'\x00{i}\x00', token)
    for word, kind in [('제안', 'proposal'), ('미결', 'open')]:
        text = text.replace(f'<code>[{word}]</code>', f'<span class="badge {kind}">[{word}]</span>')
    return text


def read(name):
    text = (ROOT / name).read_text(encoding='utf-8-sig')
    return re.sub(r'\A---\r?\n.*?\r?\n---\r?\n', '', text, count=1, flags=re.S).strip()


def render(text, prefix):
    lines = text.splitlines()
    out, toc = [], []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith('# '):
            i += 1
            continue
        heading = re.match(r'^(#{2,3}) (.+)$', line)
        if heading:
            level, title = len(heading[1]), heading[2]
            anchor = f'{prefix}-{len(toc)+1}'
            toc.append((level, title, anchor))
            out.append(f'<h{level} id="{anchor}">{inline(title)}</h{level}>')
            i += 1
        elif line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', c) for c in cells):
                    rows.append(cells)
                i += 1
            title = rows[0][0]
            out.append(f'<div class="table-wrap" tabindex="0" role="region" aria-label="{html.escape(title, quote=True)} 표"><table><thead><tr>')
            out.extend(f'<th scope="col">{inline(c)}</th>' for c in rows[0])
            out.append('</tr></thead><tbody>')
            for row in rows[1:]:
                out.append('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in row) + '</tr>')
            out.append('</tbody></table></div>')
        elif line.startswith('> '):
            quote = []
            while i < len(lines) and lines[i].strip().startswith('> '):
                quote.append(lines[i].strip()[2:])
                i += 1
            out.append('<aside class="notice">' + inline(' '.join(quote)) + '</aside>')
        elif re.match(r'^(?:- |\d+\. )', line):
            ordered = bool(re.match(r'^\d+\. ', line))
            pattern = r'^\d+\. ' if ordered else r'^- '
            tag = 'ol' if ordered else 'ul'
            out.append(f'<{tag}>')
            while i < len(lines) and re.match(pattern, lines[i].strip()):
                item = re.sub(pattern, '', lines[i].strip())
                out.append('<li>' + inline(item) + '</li>')
                i += 1
            out.append(f'</{tag}>')
        else:
            paragraph = [line]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r'^(?:#|\||>|- |\d+\. )', lines[i].strip()):
                paragraph.append(lines[i].strip())
                i += 1
            out.append('<p>' + inline(' '.join(paragraph)) + '</p>')
    return '\n'.join(out), toc


body, toc = render(read('brief.md'), 'brief')
appendix, _ = render(read('addendum.md'), 'source')
nav = ''.join(f'<a href="#{anchor}"><span>{n:02}</span>{html.escape(title)}</a>' for n, (level, title, anchor) in enumerate(toc, 1) if level == 2)
page = '''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>수입통관 데이터 분석 대시보드 · 제품 브리프 v0.1</title>
<style>
:root{--ink:#172e3b;--muted:#566876;--line:#dce4e8;--accent:#086b63;--paper:#fff;--bg:#f3f5f6}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:30px}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.85 "Malgun Gothic","Apple SD Gothic Neo",sans-serif;word-break:keep-all;overflow-wrap:anywhere}
a{color:var(--accent);text-underline-offset:4px}a:hover{text-decoration-thickness:2px}a:focus-visible,button:focus-visible,summary:focus-visible,.table-wrap:focus-visible{outline:3px solid #c47a14;outline-offset:4px}
.skip{position:absolute;left:16px;top:-100px;background:#fff;padding:12px;z-index:5}.skip:focus{top:10px}
.layout{max-width:1340px;margin:auto;padding:40px 32px 80px;display:grid;grid-template-columns:240px minmax(0,1fr);gap:38px}.rail{position:sticky;top:35px;align-self:start}.brand{font-size:12px;letter-spacing:2px;font-weight:700;color:var(--accent)}.rail-title{font-size:20px;font-weight:700;margin:8px 0 24px}.nav a{display:flex;gap:12px;color:var(--muted);text-decoration:none;padding:10px 0;border-bottom:1px solid var(--line);font-size:13px;line-height:1.6}.nav a:hover{color:var(--accent)}.nav span{font-size:11px;color:#71818b;font-variant-numeric:tabular-nums}
.meta{font-size:12px;color:var(--muted);margin-top:24px}.print{margin-top:18px;border:1px solid #b4c5cc;border-radius:8px;padding:9px 14px;background:white;color:var(--ink);font:inherit;font-size:13px;cursor:pointer}
main{background:var(--paper);border:1px solid var(--line);border-radius:16px;overflow:hidden;min-width:0;box-shadow:0 10px 30px #172e3b06}.hero{padding:48px 52px 36px;border-top:6px solid var(--accent);background:linear-gradient(120deg,#edf6f3,#fff 75%)}.eyebrow{font-size:12px;letter-spacing:1.4px;color:var(--accent);font-weight:700}.draft{display:inline-block;margin-left:12px;background:#fff1d9;color:#805411;border:1px solid #ebd5ac;border-radius:100px;padding:2px 10px;letter-spacing:0}h1{font-size:clamp(27px,3vw,38px);line-height:1.45;letter-spacing:-1.3px;margin:20px 0 12px}.subtitle{color:var(--muted);font-size:15px;margin:0}.hero-meta{display:flex;flex-wrap:wrap;gap:8px 22px;font-size:12px;color:var(--muted);margin-top:24px}
.content{padding:8px 52px 42px}h2{font-size:22px;line-height:1.5;letter-spacing:-.5px;margin:44px 0 20px;border-top:1px solid var(--line);padding-top:28px}h3{font-size:18px;margin:30px 0 14px}p{margin:16px 0}strong{font-weight:700}ul,ol{padding-left:24px;margin:16px 0}li{padding-left:5px;margin:12px 0}li::marker{color:var(--accent);font-weight:700}
.notice{background:#f3f7f8;border-left:3px solid #648c98;padding:18px 20px;margin-top:24px;font-size:13px;color:#425864;line-height:1.9}.badge{display:inline-block;font-size:12px;line-height:1.6;border-radius:4px;padding:1px 5px;white-space:nowrap}.proposal{color:#315f91;background:#edf3fb}.open{color:#8a5816;background:#fff1d9}code{font:13px/1.6 Consolas,monospace;background:#eff3f5;padding:2px 5px;border-radius:4px;color:#36505f}
.table-wrap{overflow-x:auto;margin:22px 0;border:1px solid var(--line);border-radius:9px}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.8}th{background:#edf4f3;color:#21473f;text-align:left;font-size:13px}th,td{padding:15px 17px;vertical-align:top;border-bottom:1px solid var(--line)}tr:last-child td{border-bottom:0}th:first-child,td:first-child{width:26%;min-width:145px}tbody tr:nth-child(even){background:#fafcfc}
.appendix{margin-top:42px;border:1px solid var(--line);border-radius:10px;background:#fafcfc}.appendix>summary{padding:22px 24px;font-size:18px;font-weight:700;cursor:pointer;color:var(--accent)}.appendix-content{padding:0 24px 24px;font-size:14px}.appendix h2{font-size:19px}.appendix h3{font-size:16px}.appendix table{font-size:12px;min-width:650px}.foot{font-size:12px;color:var(--muted);border-top:1px solid var(--line);padding-top:20px;margin-top:36px}
@media(max-width:1000px){.layout{grid-template-columns:190px minmax(0,1fr);gap:24px;padding:24px 20px}.hero{padding:32px}.content{padding:8px 32px 32px}}
@media(max-width:760px){.layout{display:block;padding:16px 12px 40px}.rail{position:static;padding:8px 8px 22px}.rail-title{margin-bottom:12px}.nav{display:none}.meta{display:none}.print{margin-top:0}.hero{padding:28px 22px}.content{padding:0 22px 28px}h2{font-size:20px;margin-top:32px}body{font-size:15px}th,td{padding:12px}.appendix-content{padding:0 14px 20px}}
@media print{@page{size:A4;margin:17mm 15mm}body{background:#fff;color:#000;font-size:10pt;line-height:1.7}.layout{display:block;padding:0;max-width:none}.rail,.skip{display:none}main{border:0;border-radius:0;box-shadow:none;overflow:visible}.hero{padding:0 0 18px;background:none;border-top:3px solid #086b63}.content{padding:0}h1{font-size:23pt}h2{font-size:14pt;margin:24px 0 12px;padding-top:14px;break-after:avoid}h3{break-after:avoid}li,tr,.notice{break-inside:avoid}.table-wrap{overflow:visible}table{font-size:9pt}thead{display:table-header-group}th,td{padding:8px}a{color:inherit}.appendix{break-before:page;border:0;background:#fff}.appendix>summary{padding:8px 0}.appendix-content{padding:0}.appendix table{min-width:0;font-size:8pt}.foot{font-size:8pt}}
</style></head><body>
<a class="skip" href="#main">본문 바로가기</a>
<div class="layout"><aside class="rail"><div class="brand">BKL-Ai / BMAD</div><div class="rail-title">제품 브리프</div><nav class="nav" aria-label="문서 목차">__NAV__<a href="#appendix"><span>＋</span>자료 근거와 후속 검토</a></nav><div class="meta">문서 버전 v0.1<br>작성·수정 2026.12.18<br>상태: 검토용 초안</div><button class="print" type="button" onclick="window.print()">인쇄 / PDF 저장</button></aside>
<main id="main"><header class="hero"><div class="eyebrow">PRODUCT BRIEF <span class="draft">검토용 초안 v0.1</span></div><h1>수입통관 데이터 분석<br>대시보드</h1><p class="subtitle">관세사별 엑셀을 공통 기준으로 연결하고, 신고·품목 단위를 구분해 분석합니다.</p><div class="hero-meta"><span>첫 사용자 DaePal</span><span>범위 단일 엑셀 분석</span><span>BMAD 분석 단계</span></div></header>
<article class="content">__BODY__
<details class="appendix" id="appendix"><summary>자료 근거와 후속 검토 · 부록 펼치기</summary><div class="appendix-content">__APPENDIX__</div></details>
<footer class="foot">이 문서는 brief.md와 addendum.md를 바탕으로 만든 검토용 HTML입니다. 확정·제안·미결 구분을 유지하며, 미결사항은 다음 대화에서 확인합니다.</footer></article></main></div>
<script>
const appendix = document.querySelector('#appendix');
document.querySelectorAll('a[href="#appendix"]').forEach(a => a.addEventListener('click', () => { appendix.open = true; }));
if(location.hash === '#appendix') appendix.open = true;
let appendixWasOpen;
window.addEventListener('beforeprint', () => { appendixWasOpen = appendix.open; appendix.open = true; });
window.addEventListener('afterprint', () => { appendix.open = appendixWasOpen; });
</script></body></html>'''
page = page.replace('__NAV__', nav).replace('__BODY__', body).replace('__APPENDIX__', appendix)
target = ROOT / 'brief.html'
target.write_text(page, encoding='utf-8')
print(target)
