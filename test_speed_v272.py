import pytest
import fitz
import agent, app, rag, speed
import pandas as pd

def test_distinct_metrics(tmp_path):
    p=tmp_path/'report.pdf'
    with fitz.open() as d:
        page=d.new_page()
        page.insert_text((40,40),'Revenue 20 billion\nGross margin 55%\nEPS 8.2\nEquipment repair')
        d.save(p)
    for q,expected in [('營收','Revenue'),('毛利率','Gross margin'),('每股盈餘 EPS','EPS')]:
        rows,_=rag.search(p,q)
        assert rows and all(expected in x['text'] for x in rows)
    assert not rag.search(p,'營運展望')[0]
    rows=rag.extract_metrics(p)
    assert any(x[0]=='毛利率' and x[1]=='55%' for x in rows)

def test_snapshot_offline(tmp_path,monkeypatch):
    monkeypatch.setenv('STOCKWATCH_SNAPSHOT_DIR',str(tmp_path))
    src=agent.Source('live')
    monkeypatch.setattr(src,'fetch',lambda s:(agent.demo(s),{}))
    monkeypatch.setattr(agent,'news',lambda *a:[])
    speed.save_snapshot('2330',src)
    monkeypatch.setattr(speed.requests,'get',lambda *a,**kw:pytest.fail('unexpected network'))
    result,_,_=agent.analyze('2330',agent.Source('snapshot'))
    assert result['mode']=='snapshot' and '歷史真實快照' in result['source']
    assert '歷史快照' in result['freshness']['items']['price']['status']
    with pytest.raises(ValueError): speed.save_snapshot('2330',agent.Source('demo'))

def test_parallel_partial(monkeypatch):
    def fake(s,k,ds):
        return (k,pd.DataFrame({'date':['2026-01-01'],'close':[10]}) if k=='price' else None,None if k=='price' else 'Timeout',{'秒':0})
    monkeypatch.setattr(speed,'dataset',fake)
    monkeypatch.setattr(agent.v26,'holder_fallback',lambda *a:None)
    out,errors,timing=speed.load_tw('2330',False,{'price':'a','revenue':'b'})
    assert 'price' in out and errors['revenue']=='Timeout' and len(timing)==3

def test_staged_demo():
    first,last=list(app.staged_overview('demo','2330',False))
    assert '行情完成' in first[0] and '總耗時' in last[0] and len(last)==10

def test_cache_ttl():
    seen=[]
    assert speed.cached(('unit-v272',),60,lambda:seen.append(1) or 7)==(7,False)
    assert speed.cached(('unit-v272',),60,lambda:8)==(7,True)

def test_backtest_price_only(monkeypatch):
    monkeypatch.setattr(agent,'analyze',lambda *a:pytest.fail('unexpected full analysis'))
    m,f=app.simulate('demo','2330',5,20,.1425,.3,.1)
    assert len(m)==6
