import pytest
import app
import agent
import matplotlib.pyplot as plt

def test_build():
    ui=app.build(); assert len(ui.config['components'])>50

def test_symbols():
    assert app.symbols('2330，nvda,2330')==['2330','NVDA']
    with pytest.raises(ValueError): app.symbols('')

def test_overview():
    r=app.overview('demo','2330',False); assert len(r)==12 and 'DEMO' in r[0] and r[-1]['評分覆蓋率 %']==100; plt.close(r[5])

def test_backtest_ui():
    m,f=app.simulate('demo','2330',5,20,.1425,.3,.1); assert len(m)==6; plt.close(f)

def test_scan_ui():
    d,p,r=app.scan_ui('demo','2330,2317',False); assert len(d)==len(r)==2; app.Path(p).unlink()

def test_notify_safe(monkeypatch):
    monkeypatch.setattr(agent,'telegram',lambda *x: pytest.fail('unexpected send'))
    assert '未發送' in app.notify('demo','2330',False,True)
    assert '未發送' in app.notify('live','2330',False,False)

def test_research_mock(monkeypatch):
    monkeypatch.setattr(agent,'ai_agent',lambda *x: {'answer':'測試','trace':[{'tool':'stock'}]})
    answer,trace=app.research('demo','2330',False,'分析',None); assert 'DEMO' in answer and trace[0]['tool']=='stock'

def test_pdf_ui(tmp_path):
    import fitz
    p=tmp_path/'sample.pdf'; d=fitz.open(); d.new_page().insert_text((50,50),'Gross margin outlook 55 percent'); d.save(p); d.close()
    assert app.retrieve(str(p),'Gross margin').iloc[0]['page']==1

def test_visual_dashboard():
    r=app.visual_overview('demo','2330',False)
    assert len(r)==10 and 'kpi-card' in r[1] and '42.50' in r[1]
    assert len(r[2].data)==5 and r[2].data[-1].type=='bar'
    assert r[3].data[-1].type=='pie' and sum(r[3].data[-1].values)==pytest.approx(100)
    assert app.THEME.table_text_color=='#e2e8f0'
    assert app.THEME.table_even_background_fill=='#172338'

def test_missing_chip_chart():
    r=app.chip_plot({'chip':{}},{})
    assert not r.data and any('股權資料不足' in x.text for x in r.layout.annotations)

def test_control_colors():
    for suffix in ('','_dark'):
        for k,v in app.CONTROL_COLORS.items():
            assert getattr(app.THEME,k+suffix)==v
    assert ':checked' in app.CSS and 'aria-selected=true' in app.CSS


def test_tab_order_v26():
    ui = app.build()
    labels = [c['props']['label'] for c in ui.config['components'] if c['type'] == 'tabitem']
    assert labels == ["01 綜合儀表板","02 快速研究","03 財報原文檢索","04 策略回測","05 盤前市場","06 盤後巡檢與通知","07 排程與限制"]


def test_financial_answer_single_call(monkeypatch):
    import documents
    from types import SimpleNamespace as N
    evidence=[{'id':'P1-0','page':1,'text':'Gross margin outlook 55 percent','file':'demo.pdf'}]
    monkeypatch.setattr(documents,'query_document',lambda *args:evidence)
    calls=[]
    def create(**kwargs):
        calls.append(kwargs)
        return N(choices=[N(message=N(content='55% [P1-0，PDF 第1頁]'))])
    answer,rows=documents.answer_document('自行上傳','2330','demo.pdf','Gross margin',client=N(chat=N(completions=N(create=create))))
    assert len(calls)==1 and 'tools' not in calls[0] and rows==evidence and '55%' in answer

def test_financial_answer_empty(monkeypatch):
    import documents
    monkeypatch.setattr(documents,'query_document',lambda *args:[])
    answer,rows=documents.answer_document('自行上傳','2330','demo.pdf','unknown',client=object())
    assert not rows and '未找到' in answer

def test_financial_answer_failure_keeps_evidence(monkeypatch):
    import documents
    evidence=[{'page':1,'text':'Revenue'}]
    monkeypatch.setattr(documents,'query_document',lambda *args:evidence)
    answer,rows=documents.answer_document('自行上傳','2330','demo.pdf','Revenue',client=object())
    assert rows==evidence and '已保留' in answer


def test_quick_research_no_llm(monkeypatch):
    monkeypatch.setattr(agent,'ai_agent',lambda *a:pytest.fail('unexpected LLM'))
    answer,trace=app.quick_research('demo','2330',False)
    assert '2330' in answer and '未呼叫 LLM' in trace[0]['方法']

def test_quick_document_no_model(tmp_path,monkeypatch):
    import fitz,rag
    p=tmp_path/'sample.pdf'
    with fitz.open() as d:
        d.new_page().insert_text((50,50),'Gross margin outlook 55 percent'); d.save(p)
    monkeypatch.setattr(rag,'_model',lambda:pytest.fail('unexpected model'))
    status,preview,df=app.quick_document('自行上傳','2330',str(p),'毛利率')
    assert '耗時' in status and not df.empty
