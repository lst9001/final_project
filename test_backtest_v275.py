import numpy as np
import pandas as pd
import pytest
from backtest_compare import prepare,run,compare,explain

def sample():
    dates=pd.bdate_range('2025-01-01',periods=150)
    close=100+np.arange(150)*.2+np.sin(np.arange(150)/5)*10
    return pd.DataFrame({'date':dates,'open':close,'close':close})

def test_compare_same_dates_and_costs():
    m,e,d,t,p=compare(sample(),'2025-02-01','2025-06-30',[(5,20),(10,30),(20,60)],.001425,.003,.001)
    assert len(m)==4 and len(e)==4 and all(x.index.equals(next(iter(e.values())).index) for x in e.values())
    assert (m['成本影響（百分點）']>=-1e-9).all()
    assert (m['最大回撤 %']<=0).all() and len(t)>0
    assert '不代表未來' in explain(m)

def test_next_open():
    p=pd.DataFrame({'date':pd.date_range('2025-01-01',periods=6),'open':[10,10,11,13,10,9],'close':[10,10,12,9,8,7]})
    p,idx=prepare(p)
    m,e,d,t=run(p,idx,1,2,0,0,0)
    assert t.iloc[0]['日期']=='2025-01-04' and t.iloc[0]['原始價格']==13
    assert t.iloc[1]['日期']=='2025-01-05'

def test_benchmark_cost_and_first_drawdown():
    p=pd.DataFrame({'date':pd.date_range('2025-01-01',periods=3),'open':[100]*3,'close':[100]*3})
    p,idx=prepare(p)
    m,e,d,t=run(p,idx,1,2,.001,.003,.001,100000,True)
    assert m['return']<0 and d.iloc[0]<0 and len(t)==2
    assert t.iloc[0]['證交稅']==0 and t.iloc[1]['證交稅']>0

def test_bounds():
    with pytest.raises(ValueError): compare(sample(),'2025-06-01','2025-01-01',[(5,20)],0,0,0)
    with pytest.raises(ValueError): compare(sample(),'','',[(20,5)],0,0,0)
    with pytest.raises(ValueError): compare(sample(),'','',[(5,20)],-.01,0,0)

def test_zero_cost():
    m,*_=compare(sample(),'','',[(5,20)],0,0,0)
    assert (m['交易成本（元）']==0).all() and (m['成本影響（百分點）']==0).all()

def test_ui_demo():
    import app
    result=app.compare_ui('demo','2330','','',5,20,10,30,20,60,.1425,.3,.1,100000,'策略 A')
    assert len(result)==7 and len(result[1])==4 and len(result[2].data)==4
