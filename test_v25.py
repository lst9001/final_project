from datetime import datetime,timezone
from zoneinfo import ZoneInfo
import pandas as pd
import pytest
import agent,app
from freshness import audit,expected_day
from news_tools import filter_entries,render_news
from bot import Bot

def test_freshness():
    now=datetime(2026,12,14,19,tzinfo=ZoneInfo('Asia/Taipei'))
    data={'price':pd.DataFrame({'date':['2026-12-11']}),'holders':pd.DataFrame({'date':['2026-12-11']})}
    r=audit(data,{},'live','2330',now)['items']; assert '可能過期' in r['price']['status']; assert '合理' in r['holders']['status']; assert r['margin']['date'] is None
    assert str(expected_day(now.replace(hour=10)))=='2026-12-11'
def test_demo_label(): assert agent.analyze('2330',agent.Source())[0]['freshness']['items']['price']['status']=='合成資料'
def test_news_filter():
    now=datetime(2026,12,14,tzinfo=timezone.utc)
    rows=[dict(title=t,link='https://example.com',published=d) for t,d in [('華邦電 新聞','Sun, 13 Dec 2026 09:00:00 GMT'),('23445 無關','Sun, 13 Dec 2026 09:00:00 GMT'),('華邦電 舊聞','Sun, 01 Nov 2026 09:00:00 GMT')]]
    assert len(filter_entries(rows,'2344','華邦電',now))==1
    assert '&lt;script&gt;' in render_news([{'title':'<script>'}])
def test_bot(tmp_path):
    b=Bot('demo',tmp_path/'watch.json'); assert '/stock' in b.handle('/start'); assert '2344' in b.handle('/add 2344'); assert '2344' not in b.handle('/remove 2344'); assert '收盤' in b.handle('/stock 2330')
def test_missing_pdf():
    from documents import search_document
    with pytest.raises(ValueError,match='上傳'): search_document('自行上傳','2330',None,'毛利率')
def test_freshness_ui(): assert '資料時效檢查' in list(app.staged_overview('demo','2330',False))[-1][1]
