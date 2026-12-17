"""Deterministic, long-only educational backtests; no orders or LLM."""
import numpy as np
import pandas as pd

TRADE_COLUMNS=['策略','日期','動作','原始價格','模擬成交價','持股數（模擬）','手續費','證交稅','滑價成本','本次完整交易損益 %','原因']
METRIC_COLUMNS=['策略','總報酬率 %','最大回撤 %','夏普比率','勝率 %','買賣操作次數','交易成本（元）','無成本報酬率 %','成本影響（百分點）']

def prepare(p,start='',end=''):
    p=p.copy()
    p['date']=pd.to_datetime(p['date'],errors='raise').dt.tz_localize(None).dt.normalize()
    p=p.sort_values('date').drop_duplicates('date').reset_index(drop=True)
    for c in ('open','close'):
        p[c]=pd.to_numeric(p[c],errors='coerce')
        if not (np.isfinite(p[c]) & (p[c]>0)).all(): raise ValueError('需要有效開盤及收盤價')
    def bound(s,default):
        if not str(s or '').strip(): return default
        return pd.Timestamp(str(s).strip()).normalize()
    begin=bound(start,p.date.min()); finish=bound(end,p.date.max())
    if begin>finish: raise ValueError('開始日期不可晚於結束日期')
    idx=np.flatnonzero((p.date>=begin)&(p.date<=finish))
    if len(idx)<2: raise ValueError('選定期間至少需要兩個交易日')
    return p,idx

def run(p,idx,fast,slow,fee,tax,slip,capital=100000.,benchmark=False,label=''):
    if not all(np.isfinite(x) for x in (fee,tax,slip,capital)) or min(fee,tax,slip)<0 or max(fee,tax,slip)>=.1 or fee+tax>=1 or capital<=0:
        raise ValueError('交易成本或本金不合法')
    if not benchmark and not (1<=fast<slow and slow<len(p)):
        raise ValueError('均線參數不合法或歷史資料不足')
    dates=pd.DatetimeIndex(p.date.iloc[idx])
    signal=(p.close.rolling(fast).mean()>p.close.rolling(slow).mean()).astype(int).shift(1).fillna(0) if not benchmark else None
    cash=float(capital); units=0.; entry=0.; records=[]; equity=[]; wins=[]; cost=0.
    def trade(i,buy,price,reason):
        nonlocal cash,units,entry,cost
        fill=price*(1+slip if buy else 1-slip)
        if buy:
            entry=cash; qty=cash/(fill*(1+fee)); commission=qty*fill*fee; duty=0.
            units=qty; cash=0.; pnl=None
        else:
            qty=units; commission=qty*fill*fee; duty=qty*fill*tax
            cash=qty*fill-commission-duty; units=0.; pnl=(cash/entry-1)*100; wins.append(pnl>0)
        slippage=qty*abs(fill-price); cost+=commission+duty+slippage
        records.append([label,p.date.iloc[i].strftime('%Y-%m-%d'),'買入' if buy else '賣出',price,fill,qty,commission,duty,slippage,pnl,reason])
    for pos,i in enumerate(idx):
        target=1 if benchmark else int(signal.iloc[i])
        price=float(p.open.iloc[i])
        if target and not units: trade(i,True,price,'期初買入' if benchmark else '前一交易日均線訊號')
        elif not target and units: trade(i,False,price,'前一交易日均線訊號')
        if pos==len(idx)-1 and units: trade(i,False,float(p.close.iloc[i]),'期末收盤平倉')
        equity.append(cash+units*float(p.close.iloc[i]))
    e=pd.Series(equity,index=dates,name=label)
    # Initial capital is included in the peak and first daily return.
    peak=np.maximum.accumulate(np.r_[capital,e.values])[1:]
    dd=pd.Series((e.values/peak-1)*100,index=dates,name=label)
    ret=pd.Series(np.r_[capital,e.values]).pct_change().dropna()
    sd=ret.std()
    m={'return':(float(e.iloc[-1])/capital-1)*100,'mdd':float(dd.min()),'sharpe':float(ret.mean()/sd*np.sqrt(252)) if sd>0 else None,'win':float(np.mean(wins)*100) if wins else None,'orders':len(records),'cost':cost}
    return m,e,dd,pd.DataFrame(records,columns=TRADE_COLUMNS)

def compare(p,start,end,pairs,fee,tax,slip,capital=100000.):
    p,idx=prepare(p,start,end)
    if not pairs: raise ValueError('至少選擇一組均線')
    if any(not (1<=f<s and s<len(p)) for f,s in pairs): raise ValueError('長均線須大於短均線且歷史資料足夠')
    if any(idx[-1]<s for f,s in pairs): raise ValueError('選定期間無足夠均線暖機資料')
    curves={}; drawdowns={}; logs=[]; metrics=[]
    choices=[(f'MA{f}/{s}',f,s,False) for f,s in dict.fromkeys(pairs)]+[('買入持有',1,2,True)]
    for name,f,s,b in choices:
        m,e,dd,log=run(p,idx,f,s,fee,tax,slip,capital,b,name)
        free,_,_,_=run(p,idx,f,s,0,0,0,capital,b,name)
        curves[name]=e; drawdowns[name]=dd; logs.append(log)
        metrics.append([name,m['return'],m['mdd'],m['sharpe'],m['win'],m['orders'],m['cost'],free['return'],free['return']-m['return']])
    result=pd.DataFrame(metrics,columns=METRIC_COLUMNS)
    trades=pd.concat(logs,ignore_index=True)
    return result,curves,drawdowns,trades,p.iloc[idx].copy()

def explain(metrics):
    best=metrics.loc[metrics['總報酬率 %'].idxmax()]
    safe=metrics.loc[metrics['最大回撤 %'].idxmax()]
    low=metrics.loc[metrics['交易成本（元）'].idxmin()]
    return (f"本期間最高報酬：{best['策略']}（{best['總報酬率 %']:.2f}%）。\n"
            f"本期間最小最大回撤：{safe['策略']}（{safe['最大回撤 %']:.2f}%）。\n"
            f"直接交易成本最低：{low['策略']}（{low['交易成本（元）']:.2f} 元）。\n"
            "成本影響為同策略無成本與含成本報酬之差，含複利效果，並非單純費用總和。"
            "\n以上僅比較所選歷史期間；不代表未來績效，也不構成買賣建議。")
