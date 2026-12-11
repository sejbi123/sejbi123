"""Render public owned, non-fork repository statistics from the GitHub REST API."""
import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

USER = 'sejbi123'
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets' / 'activity.svg'

def request(url):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'sejbi123-portfolio', 'X-GitHub-Api-Version': '2022-11-28'}
    if os.environ.get('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return json.load(response)

def render(repos=None):
    available = repos is not None
    repos = repos or []
    langs = Counter(r['language'] for r in repos if r.get('language'))
    values = [len(repos), sum(r.get('stargazers_count', 0) for r in repos), len(langs)] if available else ['—'] * 3
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="285" viewBox="0 0 1000 285">', '<rect x="1" y="1" width="998" height="283" rx="14" fill="#091321" stroke="#244358"/>']
    def txt(x,y,s,size=18,color='#edf5ff',weight='normal',anchor='start'):
        parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
    txt(23,31,'PUBLIC REPOSITORY SNAPSHOT',17,'#64e5ed','bold')
    txt(975,31,'GITHUB API',14,'#9ab5ca',anchor='end')
    for i,(label,val) in enumerate(zip(['Owned repositories','Total stars','Primary languages'], values)):
        x=23+321*i
        parts.append(f'<rect x="{x}" y="48" width="310" height="94" rx="9" fill="#0e2031" stroke="#244358"/>')
        txt(x+17,96,val,35,'#64e5ed','bold');txt(x+17,123,label,17,'#9ab5ca')
    if available and langs:
        txt(23,170,'Top primary languages by repository count',16,'#9ab5ca')
        colors=['#64e5ed','#b19aff','#6ae1b4','#8fa9c2','#d1bb83']
        items=langs.most_common(4); other=sum(langs.values())-sum(v for _,v in items)
        if other: items.append(('Other',other))
        total=sum(langs.values()); x=23
        for i,(lang,v) in enumerate(items):
            w=954*v/total;parts.append(f'<rect x="{x:.2f}" y="183" width="{w:.2f}" height="12" fill="{colors[i]}"/>');x+=w
            # labels have their own evenly spaced columns; long language names are truncated
            lx=23+i*191;txt(lx,224,f'{lang[:16]} · {v}',14,colors[i])
    elif available:
        txt(23,188,'No primary-language data available.',17,'#9ab5ca')
    else:
        txt(23,188,'Awaiting the first successful GitHub Actions run.',19,'#9ab5ca')
    footer=(datetime.now(timezone.utc).strftime('Updated %Y-%m-%d UTC') if available else 'No statistics generated yet') + '  |  Public owned non-fork repositories only'
    txt(23,262,footer,14,'#9ab5ca');parts.append('</svg>');return '\n'.join(parts)+'\n'

if __name__=='__main__':
    import sys
    if '--placeholder' in sys.argv:
        OUT.write_text(render(),encoding='utf-8')
    else:
        repos=[]; page=1
        while True:
            batch=request(f'https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}')
            if not isinstance(batch,list): raise RuntimeError('Unexpected GitHub response')
            repos.extend(r for r in batch if not r.get('private') and not r.get('fork') and r.get('owner',{}).get('login','').lower()==USER)
            if len(batch)<100: break
            page+=1
        OUT.write_text(render(repos),encoding='utf-8')
