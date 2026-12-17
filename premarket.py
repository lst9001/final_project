"""Read-only premarket report. Never sends unless --send is passed."""
import argparse, os, re, math
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo
import requests
import pandas as pd
import exchange_calendars as xc
TZ=ZoneInfo('Asia/Taipei')
FM='https://api.finmindtrade.com/api/v4/'

def number(v):
    n=float(str(v).replace(',','').replace('%',''))
    if not math.isfinite(n): raise ValueError('invalid number')
    return n

def fm(path, params):
    token=os.getenv('FINMIND_TOKEN')
    if not token: raise ValueError('未設定 FinMind Token')
    r=requests.get(FM+path,params=params,headers={'Authorization':'Bearer '+token},timeout=12)
    if r.status_code!=200: raise ValueError(f'FinMind HTTP {r.status_code}')
    j=r.json()
    if j.get('status',200)!=200 or not isinstance(j.get('data'),list): raise ValueError('FinMind 資料或權限異常')
    return j['data']

def last_us(now):
    cal=xc.get_calendar('XNYS'); day=now.astimezone(ZoneInfo('America/New_York')).date()
    session=cal.date_to_session(pd.Timestamp(day),direction='previous')
    if cal.session_close(session)>pd.Timestamp(now): session=cal.previous_session(session)
    return session.date()

def us_quote(symbol,now):
    import yfinance as yf
    expected=last_us(now)
    h=yf.Ticker(symbol).history(period='14d',auto_adjust=False,timeout=10)['Close'].dropna()
    h=h[[d.date()<=expected for d in h.index]]
    if len(h)<2 or h.index[-1].date()!=expected: raise ValueError('未取得預期美股交易日')
    a,b=map(number,h.iloc[-2:]); return {'value':b,'pct':(b/a-1)*100,'date':str(expected)}

def night_parse(rows,day):
    valid=[]
    for r in rows:
        if str(r.get('date'))!=str(day) or r.get('futures_id')!='TX' or r.get('trading_session')!='after_market' or not re.fullmatch(r'\d{6}',str(r.get('contract_date',''))): continue
        try:
            close,spread,pct,vol=map(number,[r['close'],r['spread'],r['spread_per'],r['volume']])
            if close>0 and vol>0: valid.append((str(r['contract_date']),close,spread,pct))
        except (ValueError,KeyError,TypeError): continue
    if not valid: raise ValueError('今日歸屬夜盤未公布或缺失')
    c,p,s,r=min(valid); return {'contract':c,'value':p,'points':s,'pct':r,'date':str(day)}

def night(now):
    return night_parse(fm('data',{'dataset':'TaiwanFuturesDaily','data_id':'TX','start_date':str(now.date()),'end_date':str(now.date())}),now.date())

def breadth_parse(rows,now,universe):
    if not time(8,30)<=now.time()<time(9): raise ValueError('不在盤前試撮時段')
    seen={}
    for r in rows:
        code=str(r.get('stock_id',''))
        if code not in universe: continue
        try:
            t=pd.Timestamp(r['date']); t=t.tz_localize(TZ) if t.tzinfo is None else t.tz_convert(TZ)
            if t.date()!=now.date() or not time(8,30)<=t.time()<time(9) or not 0<=(pd.Timestamp(now)-t).total_seconds()<=180: continue
            if str(r.get('TickType')) not in ('0','0.0'): continue
            p=number(r['close']); delta=number(r['change_price'])
            if p<=0 or p-delta<=0: continue
            if code not in seen or t>seen[code][0]: seen[code]=(t,delta)
        except (ValueError,KeyError,TypeError): continue
    if not seen: raise ValueError('無有效試撮快照，可能需 Sponsor Pro')
    v=[x[1] for x in seen.values()]; up=sum(x>0 for x in v); down=sum(x<0 for x in v)
    return {'up':up,'down':down,'flat':len(v)-up-down,'covered':len(v),'total':len(universe),'date':str(now.date()),'oldest':str(min(x[0] for x in seen.values())),'latest':str(max(x[0] for x in seen.values()))}

def breadth(now):
    if not time(8,30)<=now.time()<time(9): raise ValueError('非盤前試撮時段，無當日有效快照')
    info=fm('data',{'dataset':'TaiwanStockInfo'})
    # Four-digit non-zero-leading listed/OTC codes; approximate ordinary-stock universe.
    universe={str(r.get('stock_id')) for r in info if r.get('type') in ('twse','tpex') and re.fullmatch('[1-9][0-9]{3}',str(r.get('stock_id','')))}
    if not universe: raise ValueError('股票清單缺失')
    rows=[]
    if now.date()<datetime(2027,2,1).date(): rows=fm('taiwan_stock_tick_snapshot',{'data_id':''})
    else:
        ids=sorted(universe)
        for i in range(0,len(ids),50): rows.extend(fm('taiwan_stock_tick_snapshot',{'data_id':ids[i:i+50]}))
    return breadth_parse(rows,datetime.now(TZ),universe)

def sign(x): return (x>0)-(x<0)

def outlook(data):
    votes=[]
    if 'nasdaq' in data and 'dow' in data: votes.append(sign(data['nasdaq']['pct']) if sign(data['nasdaq']['pct'])==sign(data['dow']['pct']) else 0)
    if 'night' in data: votes.append(sign(data['night']['pct']))
    if 'breadth' in data and data['breadth']['covered']/data['breadth']['total']>=.6: votes.append(sign(data['breadth']['up']-data['breadth']['down']))
    if len(votes)<2: return '資料不足，不判斷方向',len(votes)
    return ('偏多' if sum(votes)>=2 else '偏空' if sum(votes)<=-2 else '多空分歧／中性'),len(votes)

def report(data,errors,now):
    direction,n=outlook(data); lines=[f'📊 台股盤前市場報告 | {now:%Y-%m-%d %H:%M} 台灣時間',f'開盤氣氛：{direction}（有效方向訊號 {n}/3）','']
    for k,label in [('nasdaq','那斯達克'),('dow','道瓊'),('sox','費半'),('tsm','台積電 ADR'),('vix','VIX')]:
        if k in data:
            r=data[k]; lines.append(f'{label} {r["value"]:,.2f}（{r["pct"]:+.2f}%） | {r["date"]} 美股交易日')
        else: lines.append(f'{label}：未取得（{errors.get(k,"未查詢")}）')
    if 'vix' in data:
        v=data['vix']['value']; lines.append('VIX 風險：'+('高於20，波動偏高' if v>20 else '低於20，相對穩定' if v<20 else '20，風險分界'))
    if 'night' in data:
        r=data['night']; lines.append(f'台指期夜盤 TX {r["contract"]}：{r["value"]:,.0f}，{r["points"]:+.0f}點 ({r["pct"]:+.2f}%) | 歸屬 {r["date"]}')
    else: lines.append('台指期夜盤：未取得（'+errors.get('night','未查詢')+'）')
    if 'breadth' in data:
        r=data['breadth']; lines.append(f'盤前試撮：漲 {r["up"]} / 跌 {r["down"]} / 平 {r["flat"]}；覆蓋 {r["covered"]}/{r["total"]}（{r["covered"]/r["total"]:.1%}）\n快照 {r["oldest"]} 至 {r["latest"]}；未覆蓋不計入。')
        if r['covered']/r['total']<.6: lines.append('覆蓋不足60%，不納入方向判斷。')
    else: lines.append('盤前試撮：未取得（'+errors.get('breadth','未查詢')+'）')
    lines += ['來源：Yahoo Finance 日線；FinMind 夜盤與試撮。','方向為規則式市場氣氛，不是上漲機率；VIX 不作方向投票。']
    return '\n'.join(lines)

def collect(now):
    from concurrent.futures import ThreadPoolExecutor
    tasks={k:(lambda s=s:us_quote(s,now)) for k,s in [('nasdaq','^IXIC'),('dow','^DJI'),('sox','^SOX'),('tsm','TSM'),('vix','^VIX')]}; tasks.update(night=lambda:night(now),breadth=lambda:breadth(now))
    data={}; errors={}
    with ThreadPoolExecutor(max_workers=7) as pool:
        futures={k:pool.submit(f) for k,f in tasks.items()}
        for k,f in futures.items():
            try: data[k]=f.result()
            except Exception as e: errors[k]=str(e) if isinstance(e,ValueError) and not isinstance(e,requests.RequestException) else type(e).__name__
    return data,errors

def send(text):
    token=os.environ['TELEGRAM_BOT_TOKEN']; chat=os.environ['TELEGRAM_CHAT_ID']
    try:
        r=requests.post(f'https://api.telegram.org/bot{token}/sendMessage',json={'chat_id':chat,'text':text[:4000]},timeout=15)
        if not r.ok or not r.json().get('ok'): raise RuntimeError('Telegram 發送失敗')
    except requests.RequestException: raise RuntimeError('Telegram 連線失敗') from None

def main():
    p=argparse.ArgumentParser(); p.add_argument('--send',action='store_true'); a=p.parse_args(); now=datetime.now(TZ)
    if not xc.get_calendar('XTAI').is_session(pd.Timestamp(now.date())): print('非台股交易日，略過'); return
    if a.send and not time(8,30)<=now.time()<time(9): print('不在盤前時段，略過發送'); return
    data,errors=collect(now); text=report(data,errors,datetime.now(TZ)); print(text)
    if a.send and datetime.now(TZ).time()<time(9):
        from v26 import send_once
        print('發送完成' if send_once('premarket|'+str(now.date()),lambda:send(text)) else '今日盤前通知已送達，略過')
if __name__=='__main__': main()
