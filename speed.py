"""Bounded parallel data acquisition and local historical snapshots."""
import os, time, json, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import OrderedDict
import pandas as pd
import requests
from datetime import timedelta
from freshness import now_tw,expected_day

TTL={'price':300,'institution':1800,'foreign':1800,'margin':1800,'short':1800,'holders':86400,'revenue':86400,'financial':86400,'broker':1800}
LOCK=threading.RLock()
CACHE=OrderedDict()
POOL=ThreadPoolExecutor(max_workers=3)
GATES={}
def cached(key,ttl,fn):
    with LOCK: gate=GATES.setdefault(key,threading.Lock())
    with gate:
        with LOCK:
            hit=CACHE.get(key)
            if hit and time.monotonic()-hit[0]<ttl: return hit[1],True
        value=fn()
        with LOCK:
            CACHE[key]=(time.monotonic(),value); CACHE.move_to_end(key)
            while len(CACHE)>128: CACHE.popitem(last=False)
        return value,False

def dataset(symbol,k,ds):
    start=time.perf_counter()
    def fetch():
        token=os.getenv('FINMIND_TOKEN','')
        params={'dataset':ds,'data_id':symbol,'start_date':str(now_tw().date()-timedelta(days=800 if k in ('revenue','financial') else 380)),'end_date':str(now_tw().date())}
        url='https://api.finmindtrade.com/api/v4/data'
        if k=='broker':
            url='https://api.finmindtrade.com/api/v4/taiwan_stock_trading_daily_report'
            params={'data_id':symbol,'date':str(expected_day(now_tw()))}
        response=requests.get(url,params=params,headers={'Authorization':'Bearer '+token} if token else {},timeout=(3,6))
        response.raise_for_status()
        j=response.json()
        if not isinstance(j.get('data'),list) or not j['data']: raise ValueError('無資料／權限或日期待確認')
        return pd.DataFrame(j['data'])
    try:
        frame,hit=cached((symbol,k,str(now_tw().date()),ds),TTL.get(k,300),fetch)
        return k,frame,None,{'秒':round(time.perf_counter()-start,3),'快取':hit}
    except Exception as e:
        return k,None,type(e).__name__ if not isinstance(e,ValueError) else '無資料／權限或格式待確認',{'秒':round(time.perf_counter()-start,3),'快取':False}

def load_tw(symbol,broker,datasets,only_price=False):
    import v26
    out={}; errors={}; timing={}
    tasks={}
    for k,ds in datasets.items():
        if only_price and k!='price': continue
        if k=='broker' and not broker:
            errors[k]='未啟用付費分點'; continue
        tasks[POOL.submit(dataset,symbol,k,ds)]=k
    for future in as_completed(tasks):
        k,frame,error,elapsed=future.result(); timing[k]=elapsed
        if error: errors[k]=error
        else: out[k]=frame
    if not only_price:
        start=time.perf_counter()
        v26.holder_fallback(symbol,out,errors)
        timing['TDCC備援檢查']={'秒':round(time.perf_counter()-start,3)}
    return out,errors,timing

def snapshot_path(symbol):
    import agent
    agent.validate_symbol(symbol)
    p=Path(os.getenv('STOCKWATCH_SNAPSHOT_DIR','.stockwatch_snapshots'))
    p.mkdir(parents=True,exist_ok=True)
    return p/(symbol+'.json')

def save_snapshot(symbol,source):
    import agent
    if source.mode!='live': raise ValueError('僅允許真實 live 來源建立快照')
    data,errors=source.fetch(symbol)
    agent.prices(data['price'])
    try: news=agent.news(symbol,'live')
    except Exception: news=[]
    obj={'version':1,'symbol':symbol,'captured_at':now_tw().isoformat(),'origin':'live API cache or network','datasets':{k:{'rows':agent.records(df),'provider':df.attrs.get('provider')} for k,df in data.items()},'errors':errors,'news':news}
    path=snapshot_path(symbol); temp=path.with_suffix('.tmp')
    with LOCK:
        temp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8'); temp.replace(path)
    return str(path),obj['captured_at']

def read_snapshot(symbol):
    path=snapshot_path(symbol)
    if not path.exists(): raise ValueError('尚無真實快照，請先按建立 live 快照')
    obj=json.loads(path.read_text(encoding='utf8'))
    if obj.get('version')!=1 or obj.get('symbol')!=symbol or obj.get('origin')!='live API cache or network': raise ValueError('快照格式不符')
    return obj

def snapshot_data(symbol):
    obj=read_snapshot(symbol); data={}
    for k,v in obj['datasets'].items():
        frame=pd.DataFrame(v['rows'])
        if v.get('provider'): frame.attrs['provider']=v['provider']
        data[k]=frame
    return data,dict(obj['errors']),obj['captured_at']
