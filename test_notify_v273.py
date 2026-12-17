import pytest
import agent,app,v26

@pytest.fixture(autouse=True)
def isolated(tmp_path,monkeypatch):
    monkeypatch.setenv('STOCKWATCH_STATE_DIR',str(tmp_path))

def sample():
    r,p,t=agent.analyze('2330',agent.Source())
    r['mode']='live'
    return r,{'2330':{'news':[],'photo':b'png'}}

def test_force_and_receipts(monkeypatch):
    r,prep=sample()
    monkeypatch.setattr(v26,'telegram_send',lambda **kw:None)
    src=agent.Source('live')
    first=v26.deliver_postmarket(['2330'],src,[r],prep)
    second=v26.deliver_postmarket(['2330'],src,[r],prep)
    forced=v26.deliver_postmarket(['2330'],src,[r],prep,force=True)
    assert first['sent']>0 and second['skipped']==first['sent'] and forced['sent']==first['sent']
    assert v26.deliver_postmarket(['2330'],src,[r],prep)['sent']==0

def test_partial_failure(monkeypatch):
    r,prep=sample()
    def send(**kw):
        if 'photo' in kw: raise RuntimeError('Telegram HTTP 403：Forbidden')
    monkeypatch.setattr(v26,'telegram_send',send)
    result=v26.deliver_postmarket(['2330'],agent.Source('live'),[r],prep,strict=False)
    assert result['sent']>0 and result['failed']==1 and '403' in result['details'][-1]['說明']

def test_reuse_scan(monkeypatch):
    r,prep=sample()
    monkeypatch.setattr(agent,'analyze',lambda *a:pytest.fail('unexpected fetch'))
    monkeypatch.setattr(agent,'news',lambda *a:pytest.fail('unexpected news'))
    monkeypatch.setattr(v26,'telegram_send',lambda **kw:None)
    saved={'mode':'live','codes':['2330'],'broker':False,'rows':[r],'prepared':prep}
    msg,df=app.notify('live','2330',False,True,False,saved,True)
    assert '重用巡檢' in msg and len(df)>0
    assert '重新掃描' in app.notify('live','2317',False,True,False,saved)

def test_connection_errors(monkeypatch):
    from types import SimpleNamespace as N
    monkeypatch.setenv('TELEGRAM_BOT_TOKEN','secret-token')
    monkeypatch.setenv('TELEGRAM_CHAT_ID','123456')
    monkeypatch.setattr(v26.requests,'post',lambda *a,**kw:N(ok=False,status_code=401,json=lambda:{'ok':False,'error_code':401,'description':'Unauthorized secret-token'}))
    out=v26.telegram_check()
    assert '401' in out and 'secret-token' not in out

def test_connection_success_no_send(monkeypatch):
    seen=[]
    monkeypatch.setattr(v26,'telegram_request',lambda method,*args:seen.append(method))
    assert '連線成功' in v26.telegram_check() and seen==['getMe','getChat']

def test_score_display():
    df,path,rows=app.scan_ui('demo','2330',False)
    assert df.iloc[0]['籌碼分數']=='42.50'
    app.Path(path).unlink()
