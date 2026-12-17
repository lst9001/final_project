import re, html
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode, urlparse
import requests
NAMES={'2330':'台積電','2344':'華邦電','2408':'南亞科','2337':'旺宏','2317':'鴻海','2454':'聯發科','MU':'Micron','SNDK':'SanDisk','NVDA':'NVIDIA','MSFT':'Microsoft'}
def company_name(symbol):
    if symbol in NAMES: return NAMES[symbol]
    if symbol[0].isdigit():
        try:
            r=requests.get('https://api.finmindtrade.com/api/v4/data',params={'dataset':'TaiwanStockInfo'},timeout=(3,6)); r.raise_for_status()
            return next(str(x['stock_name']) for x in r.json()['data'] if str(x['stock_id'])==symbol)
        except Exception: pass
    return symbol

def filter_entries(entries,symbol,name,now=None):
    now=now or datetime.now(timezone.utc); out=[]; seen=set()
    pattern=re.compile(r'(?<![A-Za-z0-9])'+re.escape(symbol)+r'(?![A-Za-z0-9])',re.I)
    for e in entries:
        title=str(e.get('title','')).strip(); url=str(e.get('link',''))
        if not title or not (pattern.search(title) or (name!=symbol and name.casefold() in title.casefold())): continue
        try: dt=parsedate_to_datetime(e.get('published','')); dt=dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
        except Exception: continue
        if not now-timedelta(days=7)<=dt<=now+timedelta(minutes=5): continue
        key=re.sub(r'\s+','',title.rsplit(' - ',1)[0]).casefold()
        if key in seen or urlparse(url).scheme!='https': continue
        seen.add(key); out.append({'title':title,'url':url,'date':dt.isoformat(),'publisher':e.get('source',{}).get('title'),'scope':'僅標題，未讀全文'})
    return [dict(e,id=f'N{i+1}') for i,e in enumerate(sorted(out,key=lambda x:x['date'],reverse=True)[:12])]
def fetch_news(symbol):
    import feedparser
    name=company_name(symbol); url='https://news.google.com/rss/search?'+urlencode({'q':f'"{name}" when:7d','hl':'zh-TW','gl':'TW','ceid':'TW:zh-Hant'})
    r=requests.get(url,timeout=(3,6)); r.raise_for_status(); return filter_entries(feedparser.parse(r.content).entries,symbol,name)
def render_news(items):
    if not items: return '<p>近七日沒有通過公司與日期篩選的新聞，或來源未提供資料。</p>'
    out=[]
    for x in items:
        url=x.get('url'); title=html.escape(str(x.get('title','新聞來源無法取得'))); link=f'<a href="{html.escape(url,quote=True)}" target="_blank" rel="noopener noreferrer">閱讀原文 ↗</a>' if isinstance(url,str) and urlparse(url).scheme=='https' else ''
        out.append(f'<div class="kpi-card"><strong>{title}</strong><p>{html.escape(str(x.get("publisher") or "來源未提供"))} · {html.escape(str(x.get("date") or "日期未知"))}</p>{link}<p>僅標題，未讀全文</p></div>')
    return ''.join(out)
