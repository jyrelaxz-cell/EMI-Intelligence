#!/usr/bin/env python3
import argparse, calendar, hashlib, html, json, re, time
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import quote_plus, parse_qs, urlparse
import feedparser, requests, yaml
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
CFG=yaml.safe_load((ROOT/'config/settings.yml').read_text(encoding='utf-8'))
UA='EMI-Intelligence-Weekly/1.0 (+GitHub Pages research digest)'

def clean(s,limit=600):
    s=BeautifulSoup(html.unescape(str(s or '')),'html.parser').get_text(' ',strip=True)
    s=re.sub(r'\s+',' ',s)
    return s[:limit].rstrip()

def norm_url(url):
    try:
        u=urlparse(url); qs=parse_qs(u.query)
        if 'url' in qs: return qs['url'][0]
        return f'{u.scheme}://{u.netloc}{u.path}'.rstrip('/')
    except Exception:return url

def dt_from(entry):
    st=entry.get('published_parsed') or entry.get('updated_parsed')
    return datetime.fromtimestamp(calendar.timegm(st),timezone.utc) if st else datetime.now(timezone.utc)

def category(text):
    low=text.lower(); scores={k:sum(1 for w in ws if w.lower() in low) for k,ws in CFG['categories'].items()}
    return max(scores,key=scores.get) if max(scores.values(),default=0)>0 else 'Industry Trends'

def source_weight(source):
    low=source.lower(); return max([v for k,v in CFG.get('source_weights',{}).items() if k.lower() in low] or [1.0])

def score(item,now):
    text=(item['title']+' '+item['summary']).lower(); days=max(0,(now-item['_dt']).total_seconds()/86400)
    rec=max(0,3-days/4); technical=sum(.35 for w in ['db','ghz','mhz','conductiv','resistiv','attenuation','shielding effectiveness','aec-q200','cispr','iec ','mil-std','thickness'] if w in text)
    launch=sum(.4 for w in ['launch','introduc','unveil','new product','series','portfolio'] if w in text)
    return round(source_weight(item['source'])+rec+min(technical,2.4)+min(launch,1.6),2)

def relevant(text):
    low=text.lower()
    if any(x.lower() in low for x in CFG['exclude_keywords']): return False
    return any(x.lower() in low for x in CFG['include_keywords'])

def why(cat,text):
    maps={'Materials':'Potential input for formulation, shielding architecture, or material benchmarking; verify frequency band, thickness, SE, conductivity, and environmental durability.',
    'Product Launches':'May change the supplier or component shortlist; verify commercial availability, region, qualification status, lead time, and complete datasheet.',
    'End Applications':'Shows where EMC constraints are becoming design-critical; translate the use case into frequency, attenuation, grounding, thermal, packaging, and reliability requirements.',
    'Industry Trends':'Useful for technology and market direction; separate measured technical evidence from forecasts and secondary reporting.'}
    return maps[cat]

def fetch_feed(name,url,weight_hint=None):
    out=[]
    try:
        r=requests.get(url,headers={'User-Agent':UA},timeout=25); r.raise_for_status(); feed=feedparser.parse(r.content)
        for e in feed.entries:
            title=clean(e.get('title'),240); summary=clean(e.get('summary') or e.get('description'),620)
            link=norm_url(e.get('link','')); source=clean(e.get('source',{}).get('title') if isinstance(e.get('source'),dict) else '') or clean(feed.feed.get('title')) or name
            text=title+' '+summary
            if title and link and relevant(text): out.append({'title':title,'summary':summary or 'Open the original source for details.','url':link,'source':source,'_dt':dt_from(e)})
    except Exception as ex: print(f'WARN {name}: {ex}')
    return out

def dedupe(items):
    chosen=[]; seen=set()
    for x in sorted(items,key=lambda z:z['score'],reverse=True):
        key=norm_url(x['url']).lower()
        if key in seen: continue
        nt=re.sub(r'\W+',' ',x['title'].lower())
        if any(SequenceMatcher(None,nt,re.sub(r'\W+',' ',y['title'].lower())).ratio()>.88 for y in chosen): continue
        seen.add(key); chosen.append(x)
    return chosen

def main(dry=False):
    now=datetime.now(timezone.utc); cutoff=now-timedelta(days=int(CFG['lookback_days'])); candidates=[]
    for q in CFG['queries']:
        url='https://news.google.com/rss/search?q='+quote_plus(q)+'&hl=en-US&gl=US&ceid=US:en'
        candidates += fetch_feed('Google News: '+q,url)
    for f in CFG.get('direct_feeds',[]): candidates += fetch_feed(f['name'],f['url'],f.get('weight'))
    for x in candidates:
        x['category']=category(x['title']+' '+x['summary']); x['score']=score(x,now); x['why_it_matters']=why(x['category'],x['title']+' '+x['summary'])
    items=[x for x in dedupe(candidates) if x['_dt']>=cutoff and x['score']>=float(CFG['min_score'])][:int(CFG['max_items'])]
    print(f'{len(candidates)} candidates; {len(items)} selected')
    if dry:return
    issue={'id':now.strftime('%Y-W%W'),'title':'EMI Weekly Digest · '+now.strftime('%Y-%m-%d'),'period':f'{cutoff.date().isoformat()} to {now.date().isoformat()}','generated_at':now.isoformat(timespec='minutes'),'items':[]}
    for x in items:
        x=x.copy(); x['published']=x.pop('_dt').date().isoformat(); issue['items'].append(x)
    idir=ROOT/'data/issues'; idir.mkdir(parents=True,exist_ok=True); (idir/f"{issue['id']}.json").write_text(json.dumps(issue,ensure_ascii=False,indent=2),encoding='utf-8')
    issues=[]
    for p in sorted(idir.glob('*.json'),reverse=True):
        try: issues.append(json.loads(p.read_text(encoding='utf-8')))
        except Exception as e: print('WARN archive',p,e)
    (ROOT/'docs/data/issues.json').write_text(json.dumps({'issues':issues},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--dry-run',action='store_true'); a=ap.parse_args(); main(a.dry_run)
