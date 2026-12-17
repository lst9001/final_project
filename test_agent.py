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
    p=tmp_path/'a.pdf'; d=fitz.open(); d.new_page().insert_text((50,50),'Gross margin outlook is 55 percent.'); d.new_page().insert_text((50,50),'Unrelated equipment'); d.save(p); d.close(); assert pdf_search(p,'Gross margin outlook')[0]['page']==1

def test_notify_demo(): assert not telegram('test')['sent']
def test_news_demo(): assert all(x['url'] is None for x in news('2330'))
def test_dashboard():
    import matplotlib.pyplot as plt
    r,p,t=analyze('2330',Source()); f=dashboard(r,p,t); assert len(f.axes)==3; plt.close(f)


def test_groq_tool_loop(monkeypatch):
    from types import SimpleNamespace as N
    monkeypatch.delenv('GROQ_MODEL',raising=False)
    calls=[]
    def create(**kwargs):
        calls.append(dict(kwargs, messages=list(kwargs['messages'])))
        m=N(content=None,tool_calls=[N(id='call1',function=N(name='stock',arguments='{"symbol":"2330"}'))]) if len(calls)==1 else N(content='模擬回答',tool_calls=None)
        return N(choices=[N(message=m)])
    result=ai_agent('分析2330',Source(),['2330'],client=N(chat=N(completions=N(create=create))))
    assert result['answer']=='模擬回答' and result['trace'][0]['tool']=='stock'
    assert calls[0]['model']=='openai/gpt-oss-120b' and calls[1]['messages'][-1]['tool_call_id']=='call1'

def test_groq_client_configuration(monkeypatch):
    import sys
    from types import SimpleNamespace as N
    seen={}
    def factory(**kw):
        seen.update(kw)
        return N(chat=N(completions=N(create=lambda **kwargs:N(choices=[N(message=N(content='mock',tool_calls=None))]))))
    monkeypatch.setitem(sys.modules,'openai',N(OpenAI=factory))
    monkeypatch.setenv('GROQ_API_KEY','fake-test-key')
    ai_agent('test',Source(),['2330'])
    assert seen['base_url']=='https://api.groq.com/openai/v1' and seen['api_key']=='fake-test-key'


def test_tool_limit_final_synthesis():
    from types import SimpleNamespace as N
    calls=[]
    def create(**kwargs):
        calls.append(kwargs)
        if len(calls)<=5:
            msg=N(content=None,tool_calls=[N(id='call'+str(len(calls)),function=N(name='document',arguments='{"question":"Revenue"}'))])
        else:
            msg=N(content='現有證據不足',tool_calls=None)
        return N(choices=[N(message=msg)])
    result=ai_agent('question',Source(),['2330'],client=N(chat=N(completions=N(create=create))))
    assert len(calls)==6 and 'tools' not in calls[-1] and result['answer']=='現有證據不足'
