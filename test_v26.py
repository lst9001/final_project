from datetime import date, datetime
from types import SimpleNamespace as N
from zoneinfo import ZoneInfo
import pandas as pd
import pytest
import agent, app, bot, premarket, v26

@pytest.fixture(autouse=True)
def isolated(tmp_path,monkeypatch):
    monkeypatch.setenv('STOCKWATCH_STATE_DIR',str(tmp_path))
    monkeypatch.setattr(v26,'CACHE',v26.OrderedDict())
    monkeypatch.setattr(v26,'AI_COUNT',0)
    monkeypatch.setattr(v26,'AI_WINDOW',0)
    monkeypatch.setattr(v26,'AI_BLOCKED_UNTIL',0)

def sample():
    return pd.DataFrame({'資料日期':['20261211']*17,'證券代號':['2330']*17,'持股分級':list(range(1,18)),'占集保庫存數比例%':[2]*14+[72,0,100]})

def test_tdcc_excludes_total_and_adjustment():
    x=v26.parse_tdcc(sample(),'2330',date(2026,12,17))
    assert len(x)==15 and x.percent.sum()==100
    h=agent.holder_table(x).iloc[-1]; assert h.large==78 and h.small==6 and h.middle==16

def test_tdcc_rejects_missing_grades():
    with pytest.raises(ValueError): v26.parse_tdcc(sample().iloc[1:],'2330',date(2026,12,17))

def test_tdcc_fallback_one_week(monkeypatch):
    monkeypatch.setattr(v26,'tdcc_download',sample)
    d=agent.demo('2330'); d.pop('holders'); errors={'holders':'HTTPError'}
    v26.holder_fallback('2330',d,errors); assert 'holders' not in errors
    s=agent.Source(); s.cache['2330']=(v26.time.monotonic(),(d,errors)); r,_,_=agent.analyze('2330',s)
    assert r['chip']['holders_pct']['large']==78 and r['chip']['large_delta_pp'] is None and r['score_coverage']==75
    assert '前一期' in r['chip']['holders_note']

def test_tdcc_history_dedup(monkeypatch):
    monkeypatch.setattr(v26,'tdcc_download',sample)
    h=v26.tdcc_holders('2330'); assert len(h)==15 and len(v26.tdcc_holders('2330'))==15
    v26.CACHE.clear(); later=sample(); later['資料日期']='20261216'; monkeypatch.setattr(v26,'tdcc_download',lambda:later)
    assert len(v26.tdcc_holders('2330'))==30

def test_cn_report_and_missing():
    r,_,_=agent.analyze('2330',agent.Source()); r['errors']['broker']='未啟用付費分點'; text=v26.format_report(r)
    assert all(x in text for x in ('收盤價','成交量','外資 淨買賣超','營收年增','毛利率','籌碼評分','資料日期','券商分點（未啟用付費分點）'))
    assert '缺項：[\'' not in text and '合成資料' in text
    assert '核心行情' in v26.format_report({'symbol':'2330','errors':{'fatal':'KeyError'},'alerts':[]})

def test_cache_reuses_and_limits():
    count=[]; f=lambda:count.append(1) or len(count)
    assert v26.cached('same',30,f)==v26.cached('same',30,f)==1
    assert v26.cached('same',0,f)==2

def test_ai_summary_and_limit(monkeypatch):
    r,_,_=agent.analyze('2330',agent.Source()); seen=[]
    def create(**kw):
        seen.append(kw); return N(choices=[N(message=N(content='測試摘要'))])
    cli=N(chat=N(completions=N(create=create)))
    for _ in range(4): assert v26.auto_analysis(r,[],cli)=='測試摘要'
    assert '額度' in v26.auto_analysis(r,[],cli) and len(seen)==4
    assert seen[0]['max_completion_tokens']==650 and 'openai/gpt-oss-' in seen[0]['model']

def test_ai_fallback(monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY',raising=False)
    assert '缺少' in v26.auto_analysis({},[])
    class Limit(Exception): status_code=429
    def create(**kw): raise Limit()
    cli=N(chat=N(completions=N(create=create)))
    assert '未取得' in v26.auto_analysis({},[],cli) and '額度' in v26.auto_analysis({},[],cli)

def test_dedupe_success_and_retry():
    seen=[]
    assert v26.send_once('x',lambda:seen.append(1)); assert not v26.send_once('x',lambda:seen.append(2)); assert seen==[1]
    def fail(): raise RuntimeError('offline')
    with pytest.raises(RuntimeError): v26.send_once('y',fail)
    assert v26.send_once('y',lambda:seen.append(3)); assert seen==[1,3]

def test_chart_and_delivery(monkeypatch):
    src=agent.Source(); r,p,t=agent.analyze('2330',src); assert v26.chart_png(r,p,t).startswith(b'\x89PNG')
    assert not v26.deliver_postmarket(['2330'],src)['sent']
    r['mode']='live'; src.mode='live'; monkeypatch.setattr(agent,'analyze',lambda *a:(r,p,t)); monkeypatch.setattr(agent,'news',lambda *a:[])
    monkeypatch.setattr(v26,'auto_analysis',lambda *a:'測試摘要'); sent=[]; monkeypatch.setattr(v26,'telegram_send',lambda **kw:sent.append(kw))
    first=v26.deliver_postmarket(['2330'],src,[r]); second=v26.deliver_postmarket(['2330'],src,[r]); assert first['sent']>=3 and second['sent']==0
    assert any(x.get('photo',b'').startswith(b'\x89PNG') for x in sent)

def test_premarket_ui_bot_and_time(monkeypatch,tmp_path):
    heading,fig,df,report=v26.premarket_ui('demo'); assert '合成' in heading and len(df)==7 and len(fig.data)==1 and 'VIX' in report
    b=bot.Bot('demo',tmp_path/'watch.json'); assert '合成資料' in b.handle('/premarket') and '/premarket' in b.handle('/help')
    monkeypatch.setattr(premarket,'fm',lambda *a:pytest.fail('非試撮時段不得查詢'))
    with pytest.raises(ValueError): premarket.breadth(datetime(2026,12,17,13,tzinfo=ZoneInfo('Asia/Taipei')))


def test_demo_bot_no_llm(monkeypatch,tmp_path):
    monkeypatch.setattr(agent,'ai_agent',lambda *a:pytest.fail('unexpected LLM'))
    b=bot.Bot('demo',tmp_path/'watch.json')
    assert '不使用 LLM' in b.handle('/ai 2330')
