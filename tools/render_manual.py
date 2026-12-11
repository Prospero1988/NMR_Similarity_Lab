"""Render the repository manual as a standalone offline HTML help file."""
from pathlib import Path
import html,re

def inline(text):
    text=html.escape(text)
    text=re.sub(r'`([^`]+)`',r'<code>\1</code>',text)
    text=re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',text)
    text=re.sub(r'\[([^]]+)\]\(([^)]+)\)',r'<a href="\2">\1</a>',text)
    return text

def render_manual(source,destination):
    lines=Path(source).read_text(encoding='utf-8').splitlines();parts=[];paragraph=[];toc=[];i=0;heading_number=0
    def flush():
        if paragraph:parts.append('<p>'+inline(' '.join(paragraph))+'</p>');paragraph.clear()
    while i<len(lines):
        line=lines[i]
        if not line.strip():flush();i+=1;continue
        if line.startswith('#'):
            flush();level=len(line)-len(line.lstrip('#'));title=line[level:].strip();anchor=f'section-{heading_number}';heading_number+=1
            parts.append(f'<h{level} id="{anchor}">'+inline(title)+f'</h{level}>')
            if level>=2:toc.append((anchor,title))
        elif line.startswith('|'):
            flush();rows=[]
            while i<len(lines) and lines[i].startswith('|'):
                cells=[c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?',c.replace(' ','')) for c in cells):rows.append(cells)
                i+=1
            parts.append('<table><thead><tr>'+''.join('<th>'+inline(c)+'</th>' for c in rows[0])+'</tr></thead><tbody>')
            for row in rows[1:]:parts.append('<tr>'+''.join('<td>'+inline(c)+'</td>' for c in row)+'</tr>')
            parts.append('</tbody></table>');continue
        elif re.match(r'^\d+\. ',line) or line.startswith('- '):
            flush();ordered=bool(re.match(r'^\d+\. ',line));tag='ol' if ordered else 'ul';parts.append('<'+tag+'>')
            while i<len(lines) and (bool(re.match(r'^\d+\. ',lines[i])) if ordered else lines[i].startswith('- ')):
                value=re.sub(r'^\d+\. ','',lines[i]) if ordered else lines[i][2:];i+=1
                while i<len(lines) and lines[i].startswith('   '):value+=' '+lines[i].strip();i+=1
                parts.append('<li>'+inline(value)+'</li>')
            parts.append('</'+tag+'>');continue
        else:paragraph.append(line.strip())
        i+=1
    flush()
    nav='<nav><strong>Spis treści</strong><ul>'+''.join(f'<li><a href="#{anchor}">'+html.escape(title)+'</a></li>' for anchor,title in toc)+'</ul></nav>'
    css='body{max-width:1000px;margin:36px auto;padding:0 24px;font:16px/1.6 "Segoe UI",Arial,sans-serif;color:#142536;background:#fff}h1{font-size:30px}h2{border-bottom:1px solid #d5dee5;padding-bottom:7px;margin-top:38px}h3{margin-top:26px}nav{background:#f3f6f8;padding:18px 24px}nav ul{columns:2}a{color:#075b78}table{border-collapse:collapse;width:100%;margin:20px 0}td,th{border:1px solid #d5dee5;padding:9px 12px;text-align:left}th{background:#183e5b;color:white}tr:nth-child(even){background:#f3f6f8}code{font:14px Consolas,monospace;background:#eff3f6;padding:2px 4px;overflow-wrap:anywhere}@media print{body{font-size:11pt;margin:0}nav{display:none}h2{break-after:avoid}tr{break-inside:avoid}}'
    title=parts.pop(0) if parts and parts[0].startswith('<h1') else ''
    Path(destination).write_text('<!doctype html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NMR Similarity Lab — instrukcja po polsku</title><style>'+css+'</style><main>'+title+nav+'\n'.join(parts)+'</main></html>',encoding='utf-8')

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1];render_manual(root/'docs/USER_MANUAL_PL.md',root/'INSTRUKCJA_PL.html')
