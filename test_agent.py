import pytest, numpy as np, pandas as pd
from agent import *

def test_price():
    p=prices(demo('2330')['price']); assert p.ma60.notna().sum()==91; assert p.iloc[-1]['return']==pytest.approx(-.05)
def test_streak(): assert streak([1,-1,-2,-3])==-3 and streak([1,0])==0
def test_institution(): assert inst_table(demo('2330')['institution']).foreign.tail(5).sum()==-10000
def test_holders(): assert holder_table(demo('2330')['holders']).iloc[-1].sum()==pytest.approx(100)
def test_full():
    r,p,t=analyze('2330',Source()); assert not r['errors']; assert r['score_coverage']==100; assert r['fundamental']['gross_margin']==pytest.approx(55); assert r['fundamental']['revenue_yoy']==pytest.approx(20); assert '單日漲跌達3%' in r['alerts']; assert r['chip']['broker_top5_share']==100

def test_missing():
    s=Source(); s.cache['2330']=(__import__('time').monotonic(),({'price':demo('2330')['price']},{})); r,_,_=analyze('2330',s); assert r['score'] is None and 'institution' in r['errors']
def test_invalid():
    with pytest.raises(ValueError): validate_symbol('../secret')
    with pytest.raises(ValueError): prices(pd.DataFrame({'date':['2025-01-01'],'close':[0]}))
def test_scan(): assert len(scan(['2330','2317'],Source()))==2
@pytest.mark.parametrize('fee',[0,.001425])
def test_backtest(fee):
    r,e=backtest(prices(demo('2330')['price']),fee=fee); assert len(e)==150 and r['mdd_pct']<=0 and np.isfinite(e).all()
def test_cost():
    p=prices(demo('2330')['price']); assert backtest(p,fee=.01)[0]['total_return_pct']<=backtest(p,fee=0)[0]['total_return_pct']
def test_next_open():
    p=prices(pd.DataFrame({'date':pd.date_range('2025-01-01',periods=8),'close':[1,1,1,2,2,2,2,2],'open':[1,1,1,1,2,2,2,2]})); r,e=backtest(p,fast=1,slow=3,fee=0,tax=0,slippage=0); assert r['total_return_pct']==0

def test_rag(tmp_path):
    import fitz
    p=tmp_path/'a.pdf'; d=fitz.open(); d.new_page().insert_text((50,50),'Gross margin outlook is 55 percent.'); d.new_page().insert_text((50,50),'Unrelated equipment'); d.save(p); d.close(); assert __import__('rag').search(p,'Gross margin outlook')[0][0]['page']==1

def test_news_demo(): assert all(x['url'] is None for x in news('2330'))
def test_dashboard():
    import matplotlib.pyplot as plt
    r,p,t=analyze('2330',Source()); f=dashboard(r,p,t); assert len(f.axes)==3; plt.close(f)


