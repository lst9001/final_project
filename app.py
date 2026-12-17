import os, json, tempfile, secrets, math, html
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path
import gradio as gr
import pandas as pd
import matplotlib.pyplot as plt
import agent as a
from news_tools import render_news
from documents import query_document

CSS="""
#pdf_raw_text textarea {font-family:ui-monospace,Consolas,monospace !important;white-space:pre !important;overflow-x:auto !important;line-height:1.6 !important;font-size:13px !important;}

.gradio-container {background:#101827 !important;color:#e2e8f0 !important;color-scheme:dark;max-width:1450px !important;margin:auto;--body-background-fill:#101827;--block-background-fill:#172338;--body-text-color:#e2e8f0;--input-background-fill:#1e293b;--border-color-primary:#334155;--background-fill-primary:#172338;--background-fill-secondary:#1e293b;--table-text-color:#e2e8f0;--table-even-background-fill:#172338;--table-odd-background-fill:#202e42;--table-border-color:#334155;}
.gradio-container table th,.gradio-container [role=columnheader] {background:#26364d !important;color:#f8fafc !important;font-weight:700;}
.gradio-container table td,.gradio-container [role=gridcell] {color:#e2e8f0 !important;background:#172338 !important;border-color:#334155 !important;white-space:pre-wrap;}
.gradio-container table tr:nth-child(even) td {background:#202e42 !important;}
.gradio-container table td *, .gradio-container table th * {color:inherit !important;}
.gradio-container table tr:hover td {background:#30435b !important;}
#hero {background:#172338;border:1px solid #334155;border-radius:14px;padding:20px;}
.kpi-grid {display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:12px;margin:8px 0;}
.kpi-card {background:#172338;border:1px solid #334155;border-radius:12px;padding:16px;min-width:0;}
.kpi-label {color:#a8bbd1;font-size:13px;} .kpi-value {font-size:27px;font-weight:750;margin:8px 0;font-variant-numeric:tabular-nums;overflow-wrap:anywhere;}
.kpi-note {color:#a8bbd1;font-size:12px;} .alert-panel {background:#30291e;border:1px solid #8a682f;color:#fde68a;padding:14px;border-radius:10px;margin:10px 0;}
"""
THEME=gr.themes.Base(primary_hue='teal',neutral_hue='slate').set(**{k+suffix:v for k,v in {'body_background_fill':'#101827','body_text_color':'#e2e8f0','block_background_fill':'#172338','input_background_fill':'#1e293b','block_border_color':'#334155','table_text_color':'#e2e8f0','table_even_background_fill':'#172338','table_odd_background_fill':'#202e42','table_border_color':'#334155','table_row_focus':'#30435b','block_label_text_color':'#cbd5e1','block_title_text_color':'#f1f5f9'}.items() for suffix in ('','_dark')})

# Set both light and dark tokens: Gradio may follow the browser preference.
CONTROL_COLORS = {
    'background_fill_primary':'#172338', 'background_fill_secondary':'#202e42',
    'panel_background_fill':'#172338', 'body_text_color_subdued':'#a8bbd1',
    'block_label_background_fill':'#172338', 'block_title_background_fill':'#172338',
    'input_background_fill_hover':'#26364d', 'input_background_fill_focus':'#202e42',
    'input_border_color':'#52647c', 'input_border_color_focus':'#2dd4bf',
    'input_placeholder_color':'#a8bbd1', 'checkbox_background_color':'#101827',
    'checkbox_background_color_hover':'#26364d', 'checkbox_background_color_focus':'#26364d',
    'checkbox_background_color_selected':'#0f766e', 'checkbox_border_color':'#8294ab',
    'checkbox_border_color_selected':'#2dd4bf', 'checkbox_border_color_focus':'#2dd4bf',
    'checkbox_label_background_fill':'#202e42', 'checkbox_label_background_fill_hover':'#30435b',
    'checkbox_label_background_fill_selected':'#134e4a', 'checkbox_label_border_color':'#52647c',
    'checkbox_label_border_color_selected':'#2dd4bf', 'checkbox_label_border_color_hover':'#8294ab',
    'checkbox_label_text_color':'#f1f5f9', 'checkbox_label_text_color_selected':'#f0fdfa',
    'button_secondary_background_fill':'#26364d', 'button_secondary_background_fill_hover':'#30435b',
    'button_secondary_text_color':'#f1f5f9', 'button_secondary_text_color_hover':'#ffffff',
    'button_secondary_border_color':'#52647c', 'button_secondary_border_color_hover':'#8294ab',
    'button_primary_background_fill':'#0f766e', 'button_primary_background_fill_hover':'#115e59',
    'button_primary_text_color':'#ffffff', 'button_primary_text_color_hover':'#ffffff',
    'button_primary_border_color':'#2dd4bf', 'button_primary_border_color_hover':'#5eead4',
    'button_cancel_background_fill':'#542d38', 'button_cancel_background_fill_hover':'#703c48',
    'button_cancel_text_color':'#fff1f2', 'button_cancel_text_color_hover':'#ffffff',
    'code_background_fill':'#101827', 'link_text_color':'#5eead4',
}
THEME.set(**{k+suffix:v for k,v in CONTROL_COLORS.items() for suffix in ('','_dark')})
CSS += """
.gradio-container input:not([type=radio]):not([type=checkbox]):not([type=file]),
.gradio-container textarea, .gradio-container select {background:#1e293b !important;color:#f1f5f9 !important;border-color:#52647c !important;}
.gradio-container input::placeholder,.gradio-container textarea::placeholder {color:#a8bbd1 !important;opacity:1;}
.gradio-container label:has(input[type=radio]),.gradio-container label:has(input[type=checkbox]) {background:#202e42 !important;color:#f1f5f9 !important;border-color:#52647c !important;}
.gradio-container label:has(input[type=radio]:checked),.gradio-container label:has(input[type=checkbox]:checked) {background:#134e4a !important;color:#f0fdfa !important;border-color:#2dd4bf !important;}
.gradio-container input[type=radio],.gradio-container input[type=checkbox] {accent-color:#14b8a6;}
.gradio-container [role=tab] {background:#202e42 !important;color:#e2e8f0 !important;}
.gradio-container [role=tab][aria-selected=true] {background:#134e4a !important;color:#f0fdfa !important;border-bottom:2px solid #2dd4bf !important;}
.gradio-container :focus-visible {outline:2px solid #5eead4;outline-offset:2px;}
"""

PALETTE=['#2dd4bf','#fbbf24','#818cf8','#f472b6']
def style_plot(fig,height):
    fig.update_layout(template='plotly_dark',paper_bgcolor='#172338',plot_bgcolor='#101827',font=dict(color='#e2e8f0',family='Noto Sans TC, Microsoft JhengHei, Arial, sans-serif'),height=height,margin=dict(l=45,r=22,t=65,b=40),legend=dict(orientation='h',y=-.13),hovermode='x unified')
    fig.update_xaxes(gridcolor='#26364d'); fig.update_yaxes(gridcolor='#26364d'); return fig

def price_plot(r,p):
    fig=make_subplots(rows=2,cols=1,shared_xaxes=True,row_heights=[.75,.25],vertical_spacing=.05)
    for col,label,color in zip(['close','ma5','ma20','ma60'],['收盤價','MA5','MA20','MA60'],PALETTE):
        fig.add_trace(go.Scatter(x=p.date,y=p[col],name=label,line=dict(color=color,width=2)),row=1,col=1)
    if 'Trading_Volume' in p:
        fig.add_trace(go.Bar(x=p.date,y=p.Trading_Volume,name='成交量',marker_color=['#f87171' if v>=0 else '#4ade80' for v in p.close.diff().fillna(0)]),row=2,col=1)
    fig.update_layout(title=f"{r['symbol']}｜{r['mode'].upper()}｜股價與成交量"); return style_plot(fig,470)

def chip_plot(r,tables):
    fig=make_subplots(rows=1,cols=2,specs=[[{'type':'xy'},{'type':'domain'}]],subplot_titles=['法人累積淨買賣超（來源原始單位）','最新股權分布 (%)'])
    if 'institution' in tables:
        for key,color in zip(['foreign','trust','dealer'],PALETTE):
            t=tables['institution'];
            if key in t: fig.add_trace(go.Scatter(x=t.index,y=t[key].cumsum(),name={'foreign':'外資','trust':'投信','dealer':'自營商'}[key],line=dict(color=color,width=2)),row=1,col=1)
    else: fig.add_annotation(text='法人資料不足',xref='x domain',yref='y domain',x=.5,y=.5,showarrow=False)
    h=r['chip'].get('holders_pct') or {}; vals=[h.get(k) for k in ('large','middle','small')]
    if all(isinstance(v,(int,float)) and math.isfinite(v) and v>=0 for v in vals) and sum(vals)>0:
        fig.add_trace(go.Pie(labels=['大額','中額','小額'],values=vals,hole=.62,textinfo='label+percent',marker_colors=[PALETTE[0],PALETTE[2],PALETTE[1]],sort=False,showlegend=False),row=1,col=2)
    else: fig.add_annotation(text='股權資料不足',xref='paper',yref='paper',x=.81,y=.5,showarrow=False)
    return style_plot(fig,340)

def cards(r):
    t=r['technical']; c=r['chip']; f=r['fundamental']; change=t.get('daily_pct'); score=r.get('score'); alerts=r['alerts']
    def card(label,value,note='',color='#f1f5f9'):
        return f'<div class="kpi-card"><div class="kpi-label">{html.escape(label)}</div><div class="kpi-value" style="color:{color}">{html.escape(value)}</div><div class="kpi-note">{html.escape(note)}</div></div>'
    def pct(v): return '無資料' if v is None else show(v)+'%'
    items=[card('最新收盤價',show(t.get('close')),str(t.get('date',''))),card('單日漲跌',pct(change),'紅漲綠跌','#f87171' if change is not None and change>0 else '#4ade80' if change is not None and change<0 else '#f1f5f9'),card('籌碼評分','無資料' if score is None else show(score)+' / 100','覆蓋率 '+pct(r.get('score_coverage')),'#fbbf24'),card('異常警示',str(len(alerts))+' 項','規則式偵測','#fbbf24' if alerts else '#2dd4bf'),card('營收年增率',pct(f.get('revenue_yoy')),str(f.get('revenue_date','') or '')),card('毛利率',pct(f.get('gross_margin')),str(f.get('financial_date','') or '')),card('外資持股',pct(c.get('foreign_pct'))),card('五日融資變化',pct(c.get('margin_5d_pct')))]
    return '<div class="kpi-grid">'+''.join(items)+'</div><div class="alert-panel"><strong>監控結果</strong><br>'+('<br>'.join(html.escape(str(x)) for x in alerts) if alerts else '本次未觸發已可判斷的警示；不代表無風險。')+'</div>'

def freshness_html(r):
    labels={'price':'行情','institution':'法人','foreign':'外資持股','holders':'集保','margin':'融資券','short':'借券','broker':'分點','revenue':'營收','financial':'財報'}
    f=r['freshness']; rows=''.join('<tr><td>'+labels[k]+'</td><td>'+html.escape(str(v['date'] or '無資料'))+'</td><td>'+html.escape(v['status'])+'</td><td>'+html.escape(a.v26.reason(v.get('note',''))+' '+v.get('source',''))+'</td></tr>' for k,v in f['items'].items())
    return '<div class="kpi-card"><strong>資料時效檢查</strong><p>'+html.escape(f['checked_at'])+'</p><table><tr><th>資料</th><th>最新日期</th><th>狀態</th><th>原因／來源</th></tr>'+rows+'</table><p>'+html.escape(f['notice'])+'</p></div>'

def visual_overview(mode,code,broker):
    s=symbols(code)[0]; src=a.Source(mode,broker); r,p,t=a.analyze(s,src)
    base=overview(mode,code,broker,_prepared=(r,p,t))
    return (base[0],cards(r)+freshness_html(r),price_plot(r,p),chip_plot(r,t),*base[6:10],render_news(base[10]),base[11])

def symbols(text):
    ss=list(dict.fromkeys(x.strip().upper() for x in text.replace('，',',').split(',') if x.strip()))
    if not 1<=len(ss)<=10: raise ValueError('請輸入 1–10 檔股票，以逗號分隔')
    return [a.validate_symbol(s) for s in ss]

def show(v):
    if v is None or (isinstance(v,float) and not math.isfinite(v)): return '無資料'
    if isinstance(v,bool): return '是' if v else '否'
    if isinstance(v,dict): return '；'.join(f'{ {"large":"大額","middle":"中額","small":"小額"}.get(k,k)}：{show(x)}' for k,x in v.items())
    if isinstance(v,list): return '；'.join(show(x) for x in v) or '無資料'
    return f'{v:,.2f}' if isinstance(v,(int,float)) else str(v)
def table(d,labels): return pd.DataFrame([(label,show(d.get(key))) for key,label in labels.items()],columns=['指標','數值'])
def guard(fn):
    def wrapped(*args):
        try: return fn(*args)
        except ValueError as e: raise gr.Error(str(e) if 'http' not in str(e) and len(str(e))<150 else '輸入或資料格式錯誤') from None
        except Exception as e: raise gr.Error('操作失敗：'+type(e).__name__+'。請檢查金鑰及資料權限。') from None
    return wrapped

def overview(mode,code,broker,_prepared=None):
    s=symbols(code)[0]; src=a.Source(mode,broker); r,p,t=_prepared or a.analyze(s,src); c=r['chip']; tech=r['technical']; f=r['fundamental'];
    fig=None
    if _prepared is None:
        with plt.style.context('dark_background'):
            fig=a.dashboard(r,p,t); fig.patch.set_facecolor('#101827')
    inst=pd.DataFrame.from_dict(c.get('institution',{}),orient='index').rename(index={'foreign':'外資','trust':'投信','dealer':'自營商'}).rename_axis('法人').reset_index()
    inst=inst.rename(columns={'streak':'連續天數（負為賣超）',**{f'net{n}':f'{n}日淨額' for n in (5,10,20,60)}})
    try: ns=a.news(s,mode)
    except Exception: ns=[{'error':'新聞來源無法取得'}]
    return (f"{mode.upper()}｜{s}｜{tech['date']}｜{r['source']}",show(tech['close']),show(tech['daily_pct'])+' %',show(r['score'])+' / 100',str(len(r['alerts'])),fig,table(f,{'revenue':'月營收','revenue_yoy':'營收年增率 %','gross_margin':'毛利率 %','operating_margin':'營業利益率 %','net_margin':'稅後淨利率 %','revenue_date':'營收日期','financial_date':'財報日期'}),table(tech,{'ma5':'五日線','ma20':'月線','ma60':'季線','volume_ratio':'量比','high20':'前20日收盤高點'}),inst,table(c,{'foreign_pct':'外資持股 %','holders_pct':'股權分布 %','large_delta_pp':'大戶變化（百分點）','margin_balance':'融資餘額','short_margin_balance':'融券餘額','short_margin_ratio':'券資比 %','margin_5d_pct':'五日融資變化 %','sbl_balance':'借券賣出餘額','divergence':'籌碼背離','broker_top5':'分點買超前五','broker_bottom5':'分點賣超前五','broker_top5_share':'分點集中度 %'}),ns,{'警示':r['alerts'],'評分覆蓋率 %':r['score_coverage'],'評分細項':r['score_factors'],'缺失資料':r['errors'],'完整數據':r})

def research(mode,codes,broker,question,pdf):
    if not question.strip(): raise ValueError('問題空白')
    if pdf: check_pdf(pdf)
    r=a.ai_agent(question[:4000],a.Source(mode,broker),symbols(codes),pdf)
    return ('【'+mode.upper()+'】\n'+(r['answer'] or '模型未返回文字'),r['trace'])
def check_pdf(path):
    if not path: raise ValueError('請先上傳文字型 PDF')
    if not path or Path(path).suffix.lower()!='.pdf' or Path(path).stat().st_size>15*1024*1024: raise ValueError('僅接受 15MB 以下 PDF')
def retrieve(path,q):
    check_pdf(path); return pd.DataFrame(a.pdf_search(path,q))
def simulate(mode,code,fast,slow,fee,tax,slip):
    s=symbols(code)[0]; data,_=a.Source(mode).price_only(s); p=a.prices(data['price']); m,e=a.backtest(p,int(fast),int(slow),fee/100,tax/100,slip/100)
    with plt.style.context('dark_background'):
        fig,ax=plt.subplots(figsize=(10,4)); fig.patch.set_facecolor('#172338'); ax.set_facecolor('#101827'); ax.plot(e.index,e.values,label='Strategy equity',color='#2dd4bf',linewidth=2); ax.grid(alpha=.2); ax.legend(); ax.set_title(mode.upper()+' | '+s); fig.tight_layout()
    return table(m,{'total_return_pct':'總報酬率 %','mdd_pct':'最大回撤 %','sharpe':'夏普比率','win_rate_pct':'勝率 %','orders':'買賣操作次數','benchmark_pct':'買入持有 %（未扣費）'}),fig

def compare_ui(mode,code,start,end,fast,slow,fast2,slow2,fast3,slow3,fee,tax,slip,capital,marker):
    import time
    from backtest_compare import compare,explain
    tick=time.perf_counter()
    s=symbols(code)[0]
    data,_=a.Source(mode).price_only(s)
    p=a.prices(data['price'])
    vals=(fast,slow,fast2,slow2,fast3,slow3)
    if any(v is None or not math.isfinite(v) or int(v)!=v for v in vals): raise ValueError('均線必須為整數')
    pairs=[(int(fast),int(slow)),(int(fast2),int(slow2)),(int(fast3),int(slow3))]
    m,curves,dds,trades,period=compare(p,start,end,pairs,fee/100,tax/100,slip/100,capital)
    colors=['#2dd4bf','#818cf8','#f472b6','#fbbf24']
    def style(fig,title,y):
        fig.update_layout(template='plotly_dark',paper_bgcolor='#172338',plot_bgcolor='#101827',title=title,yaxis_title=y,hovermode='x unified',legend=dict(orientation='h'),margin=dict(l=45,r=20,t=65,b=40))
        return fig
    eq=go.Figure(); dd=go.Figure()
    for j,(name,e) in enumerate(curves.items()):
        c=colors[j%len(colors)]
        eq.add_trace(go.Scatter(x=e.index,y=e.values,name=name,line=dict(color=c)))
        dd.add_trace(go.Scatter(x=dds[name].index,y=dds[name].values,name=name,line=dict(color=c)))
    eq=style(eq,'累積資產（同期間、同成本）','資產（元）')
    dd=style(dd,'歷史最大回撤比較','回撤 %')
    sig=go.Figure(go.Scatter(x=period.date,y=period.close,name='收盤價',line=dict(color='#94a3b8')))
    selected=list(curves)[0] if marker=='策略 A' else list(curves)[min(1 if marker=='策略 B' else 2,len(curves)-2)]
    if marker=='買入持有': selected='買入持有'
    for action,color,shape in [('買入','#f87171','triangle-up'),('賣出','#4ade80','triangle-down')]:
        t=trades[(trades['策略']==selected)&(trades['動作']==action)]
        sig.add_trace(go.Scatter(x=t['日期'],y=t['模擬成交價'],mode='markers',name=action,marker=dict(color=color,symbol=shape,size=11)))
    sig=style(sig,selected+' 模擬買賣訊號','價格')
    stat=f'{mode.upper()}｜{s}｜{period.date.min():%Y-%m-%d} ～ {period.date.max():%Y-%m-%d}｜{len(period)} 個交易日｜耗時 {time.perf_counter()-tick:.2f} 秒'
    return stat,m.round(2),eq,dd,sig,trades.round(4),explain(m)

def scan_ui(mode,codes,broker,include_prepared=False):
    src=a.Source(mode,broker); rows=[]; prepared={}
    for s in symbols(codes):
        try:
            r,p,t=a.analyze(s,src)
            if r.get('score') is not None: r['score']=round(r['score'],2)
            rows.append(r)
            if include_prepared and mode=='live':
                try: ns=a.news(s,mode)[:3]
                except Exception: ns=[]
                try: photo=a.v26.chart_png(r,p,t)
                except Exception: photo=None
                prepared[s]={'news':ns,'photo':photo}
        except Exception as e: rows.append({'symbol':s,'mode':mode,'errors':{'fatal':type(e).__name__},'alerts':[]})
    df=pd.DataFrame([{'股票':r['symbol'],'模式':mode,'資料日期':r.get('technical',{}).get('date'),'籌碼分數':show(r.get('score')),'警示':'；'.join(r['alerts']),'缺失資料':'；'.join(a.v26.LABELS.get(k,k) for k in r['errors'])} for r in rows])
    with tempfile.NamedTemporaryFile(mode='w',suffix='.json',prefix='stock_report_',delete=False,encoding='utf8') as f: json.dump(rows,f,ensure_ascii=False,indent=2,default=str); path=f.name
    if include_prepared: return df,path,rows,{'mode':mode,'codes':symbols(codes),'broker':broker,'rows':rows,'prepared':prepared}
    return df,path,rows

def notify(mode,codes,broker,confirm,force=False,saved=None,detailed=False):
    def output(msg,details=None):
        return (msg,pd.DataFrame(details or [],columns=['股票','項目','狀態','說明'])) if detailed else msg
    if mode!='live' or not confirm: return output('未發送：須使用 live 並勾選確認。')
    if not saved or saved.get('mode')!=mode or saved.get('codes')!=symbols(codes) or saved.get('broker')!=broker:
        return output('未發送：請先掃描目前觀察清單；設定變更後須重新掃描。')
    from v26 import deliver_postmarket
    result=deliver_postmarket(symbols(codes),a.Source(mode,broker),rows=saved['rows'],prepared=saved['prepared'],force=force,strict=False)
    return output(f"成功 {result['sent']} 項；重複略過 {result['skipped']} 項；失敗 {result['failed']} 項｜{result['note']}｜重用巡檢結果",result['details'])

def financial_answer(mode,code,path,q):
    from documents import answer_document
    if mode=='自行上傳': check_pdf(path)
    answer,evidence=answer_document(mode,symbols(code)[0],path,q)
    return answer,pd.DataFrame(evidence)

RAG_HEADERS=['證據 ID','PDF 頁碼','類型','原文','混合分數','文字分數','語意分數','文件','來源連結']

def hybrid_ui(mode,code,path,q,semantic=False,ocr=False,generate=True):
    from documents import hybrid_document,answer_document
    if mode=='自行上傳': check_pdf(path)
    symbol=symbols(code)[0]
    rows,info=hybrid_document(mode,symbol,path,q,semantic,ocr)
    status=f"文件：{info['filename']}｜{info['pages']}頁｜{info['chars']}字元｜表格 {info['tables']} 個｜OCR {info['ocr_pages']} 頁"
    status+='\n檢索：'+info['method']+'\n擴展查詢：'+info['expanded_query']+'\n證據：'+str(len(rows))
    if info.get('warnings'): status+='\n'+'；'.join(info['warnings'][:12])
    if not rows: status+='\n未找到足夠相關原文。'
    df=pd.DataFrame([[x.get(k) for k in ('id','page','kind','text','similarity','lexical','semantic','file','source_url')] for x in rows],columns=RAG_HEADERS)
    answer=answer_document(mode,symbol,path,q,evidence=rows)[0] if generate else '尚未執行 AI 分析。'
    return status,info['preview'],df,answer

def quick_research(mode,code,broker):
    from v26 import format_report
    reports=a.scan(symbols(code),a.Source(mode,broker))
    parts=[]; trace=[]
    for r in reports:
        s=r['symbol']
        try: ns=a.news(s,mode)[:3]
        except Exception: ns=[]
        parts.append(format_report(r)+'\n近期新聞（僅標題）\n'+('\n'.join(str(x.get('title',''))+'｜'+str(x.get('date',''))+'\n'+str(x.get('url','')) for x in ns) or '無資料'))
        trace.append({'股票':s,'模式':mode,'資料時效':r.get('freshness',{}),'新聞':ns,'方法':'Python 規則式分析，未呼叫 LLM'})
    return '\n\n'.join(parts),trace

def quick_document(mode,code,path,q,tables_enabled=False,ocr=False):
    import time
    from documents import hybrid_document
    if mode=='自行上傳': check_pdf(path)
    start=time.perf_counter()
    rows,info=hybrid_document(mode,symbols(code)[0],path,q,False,ocr,tables_enabled)
    status=f"文件：{info['filename']}｜{info['pages']}頁｜{info['chars']}字元｜表格 {info['tables']} 個｜OCR {info['ocr_pages']} 頁\n檢索耗時：{time.perf_counter()-start:.2f} 秒（含解析／下載）\n{info['method']}｜證據 {len(rows)} 筆\n擴展：{info['expanded_query']}"
    if info.get('warnings'): status+='\n'+'；'.join(info['warnings'][:12])
    if not rows: status+='\n未找到足夠相關原文。'
    df=pd.DataFrame([[x.get(k) for k in ('id','page','kind','text','similarity','lexical','semantic','file','source_url')] for x in rows],columns=RAG_HEADERS)
    return status,info['preview'],df

def readable_document(mode,code,path,q,tables_enabled=False,ocr=False):
    from documents import official_document,preview_pages
    auto=mode=='官方公司資料（非完整財報）'
    url=None
    if auto: path,url=official_document(symbols(code)[0])
    try:
        status,preview,df=quick_document('自行上傳',code,path,q,tables_enabled,ocr)
        if auto:
            status+='\n官方來源：'+url
            if '來源連結' in df.columns: df['來源連結']=url
        try: images=preview_pages(path)
        except Exception:
            images=[]
            status+='\n原始頁面預覽未能產生；仍可查看檢索文字。'
        return status,preview,df,images
    finally:
        if auto: Path(path).unlink(missing_ok=True)

def capture_ui(code,broker):
    from speed import save_snapshot
    s=symbols(code)[0]
    path,stamp=save_snapshot(s,a.Source('live',broker))
    return '已保存 '+s+'｜'+stamp+'（可能重用有效 API 快取）',path

def staged_overview(mode,code,broker):
    import time
    start=time.perf_counter()
    s=symbols(code)[0]; src=a.Source(mode,broker)
    try:
        data,errors=src.price_only(s)
        class Partial:
            def __init__(self): self.mode=mode; self.captured_at=src.captured_at
            def fetch(self,symbol): return {'price':data['price']},{}
        r,p,_=a.analyze(s,Partial())
        yield (f'{mode.upper()}｜{s}｜行情完成 {time.perf_counter()-start:.2f} 秒；其餘資料查詢中',cards(r),price_plot(r,p),None,None,None,None,None,'',{'階段':'行情完成；其餘欄位尚未查詢'})
        r,p,t=a.analyze(s,src)
        base=overview(mode,code,broker,_prepared=(r,p,t))
        meta=base[11]; meta['API 各項耗時']=src.timings
        yield (base[0]+f'｜總耗時 {time.perf_counter()-start:.2f} 秒',cards(r)+freshness_html(r),price_plot(r,p),chip_plot(r,t),*base[6:10],render_news(base[10]),meta)
    except Exception as e:
        yield (f'分析未完成：{type(e).__name__}；請檢查行情或快照',gr.skip(),gr.skip(),gr.skip(),gr.skip(),gr.skip(),gr.skip(),gr.skip(),gr.skip(),{'錯誤':type(e).__name__})

def extract_ui(mode,code,path,tables_enabled,ocr):
    from rag import extract_metrics
    from documents import official_document
    auto=mode=='官方公司資料（非完整財報）'
    if auto: path,_=official_document(symbols(code)[0])
    try:
        check_pdf(path)
        return pd.DataFrame(extract_metrics(path,ocr,tables_enabled),columns=['項目','候選數值','PDF 頁碼','原文','注意事項'])
    finally:
        if auto: Path(path).unlink(missing_ok=True)

def build():
    with gr.Blocks(title='Stock Watch Agent v2.7.5 Demo',analytics_enabled=False) as app:
        gr.Markdown('# STOCK WATCH  /  AI 股票研究與監控助手\n**v2.7.5 · 快速 Demo · 規則分析與原文檢索**  |  研究工具，不提供真實下單。',elem_id='hero')
        with gr.Row():
            mode=gr.Radio(['demo','snapshot','live'],value='demo',label='資料模式（demo 合成；snapshot 歷史真實快照；live 外部查詢）'); code=gr.Textbox(value='2330,2317',label='觀察清單（逗號分隔；單股分析使用第一檔）'); broker=gr.Checkbox(label='啟用付費券商分點',value=False)
        with gr.Tab('01 綜合儀表板'):
            go=gr.Button('取得四面向分析',variant='primary'); status=gr.Textbox(label='來源與資料日期',interactive=False)
            k=gr.HTML(label='重點摘要')
            fig=gr.Plot(label='股價與成交量')
            chips=gr.Plot(label='法人資金與股權分布')
            with gr.Row(): f=gr.Dataframe(label='基本面',interactive=False); t=gr.Dataframe(label='技術面',interactive=False)
            i=gr.Dataframe(label='法人流向（來源原始數量單位）',interactive=False); c=gr.Dataframe(label='籌碼細項',interactive=False); n=gr.HTML(label='近期新聞與來源（未讀全文）'); raw=gr.JSON(label='警示、評分與完整數據')
            go.click(staged_overview,[mode,code,broker],[status,k,fig,chips,f,t,i,c,n,raw])
            capture=gr.Button('預先建立第一檔股票真實快照（live API）'); capstatus=gr.Textbox(label='快照時間'); capfile=gr.File(label='下載快照 JSON'); capture.click(guard(capture_ui),[code,broker],[capstatus,capfile])
        with gr.Tab('02 快速研究'):
            gr.Markdown('以規則式分析整理股票數據與新聞標題，不呼叫 LLM。')
            quick=gr.Button('產生快速研究報告',variant='primary')
            answer=gr.Textbox(label='規則式研究報告',lines=16,interactive=False)
            trace=gr.JSON(label='資料來源與分析紀錄')
            quick.click(guard(quick_research),[mode,code,broker],[answer,trace])
        with gr.Tab('03 財報原文檢索'):
            gr.Markdown('中英文金融詞彙擴展＋TF-IDF；不下載模型、不生成 AI 答案。證據是原文，不是財務結論。')
            dm=gr.Radio(['自行上傳','官方公司資料（非完整財報）'],value='自行上傳',label='文件來源')
            pdf=gr.File(label='上傳 PDF（15MB／100頁內）',file_types=['.pdf'],type='filepath')
            with gr.Row():
                tables_opt=gr.Checkbox(label='選用表格解析（較慢）',value=False)
                ocr=gr.Checkbox(label='選用 OCR（較慢，需語言包）',value=False)
            pq=gr.Textbox(label='問題或關鍵字',value='營收與毛利率')
            with gr.Row():
                term_buttons=[(term,gr.Button(term)) for term in ['營收','毛利率','每股盈餘 EPS','營運展望']]
            pb=gr.Button('快速檢索原文與頁碼',variant='primary')
            status_r=gr.Textbox(label='PDF 解析狀態與耗時',lines=5,interactive=False)
            po=gr.Dataframe(headers=RAG_HEADERS,interactive=False,label='中文檢索證據')
            with gr.Accordion('原始財報頁面預覽（前3頁，點擊放大）',open=True):
                gr.Markdown('保留 PDF 原始表格、日期、幣別與欄位排列；可點選頁面放大核對。')
                page_gallery=gr.Gallery(label='原始 PDF 頁面',columns=1,rows=1,height=520,object_fit='contain',allow_preview=True)
            with gr.Accordion('文字擷取預覽（除錯用途）',open=False):
                preview_r=gr.Textbox(label='擷取文字（前3頁，可能不保留表格結構）',lines=8,interactive=False,elem_id='pdf_raw_text')
            pb.click(guard(readable_document),[dm,code,pdf,pq,tables_opt,ocr],[status_r,preview_r,po,page_gallery])
            for term,button in term_buttons:
                button.click(lambda t=term:t,[],pq,queue=False).then(guard(readable_document),[dm,code,pdf,pq,tables_opt,ocr],[status_r,preview_r,po,page_gallery])
            ex=gr.Button('一鍵擷取四項財報重點'); exout=gr.Dataframe(headers=['項目','候選數值','PDF 頁碼','原文','注意事項'],interactive=False); ex.click(guard(extract_ui),[dm,code,pdf,tables_opt,ocr],exout)
            gr.Markdown('官方模式為公司資料，非完整財報。候選數字不是已驗證財務指標，期間與單位須核對。')
        with gr.Tab('04 策略回測'):
            with gr.Row(): fast=gr.Number(value=5,label='短均線'); slow=gr.Number(value=20,label='長均線')
            with gr.Row(): fee=gr.Number(value=.1425,label='手續費 %'); tax=gr.Number(value=.3,label='賣出稅 %'); slip=gr.Number(value=.1,label='滑價 %')
            bb=gr.Button('執行歷史回測'); bm=gr.Dataframe(interactive=False,label='績效'); bp=gr.Plot(label='資產曲線'); bb.click(guard(simulate),[mode,code,fast,slow,fee,tax,slip],[bm,bp])
            gr.Markdown('## 一鍵多策略比較\n三組均線與買入持有使用相同資料期間及交易成本。空白日期使用可取得資料全期間；不會額外下載更早行情。訊號依前一交易日收盤，下一交易日開盤執行；期末收盤平倉。')
            with gr.Row():
                bs=gr.Textbox(label='開始日期 YYYY-MM-DD（選填）'); be=gr.Textbox(label='結束日期 YYYY-MM-DD（選填）'); bc=gr.Number(value=100000,label='模擬本金（元）')
            with gr.Row():
                f2=gr.Number(value=10,label='策略 B 短均線'); s2=gr.Number(value=30,label='策略 B 長均線')
                f3=gr.Number(value=20,label='策略 C 短均線'); s3=gr.Number(value=60,label='策略 C 長均線')
            mk=gr.Radio(['策略 A','策略 B','策略 C','買入持有'],value='策略 A',label='買賣訊號展示策略')
            cb=gr.Button('一鍵執行多策略回測',variant='primary')
            cs=gr.Textbox(label='回測期間與耗時',interactive=False)
            cm=gr.Dataframe(interactive=False,label='多策略績效及交易成本比較')
            ce=gr.Plot(label='累積資產曲線比較'); cd=gr.Plot(label='最大回撤曲線'); cg=gr.Plot(label='股價買賣訊號')
            cl=gr.Dataframe(interactive=False,label='模擬交易明細'); cr=gr.Textbox(label='規則式績效解讀',lines=6,interactive=False)
            cb.click(guard(compare_ui),[mode,code,bs,be,fast,slow,f2,s2,f3,s3,fee,tax,slip,bc,mk],[cs,cm,ce,cd,cg,cl,cr])
            gr.Markdown('限制：未完整模擬除權息、最低手續費、整股限制及流動性；夏普以零無風險利率近似。此為歷史研究，非下單或未來預測。')

        with gr.Tab('05 盤前市場'):
            from v26 import premarket_ui
            gr.Markdown('美股、VIX、試撮及夜盤；免費試撮權限不足時明確標示，不使用昨日替代。')
            pm=gr.Button('取得盤前市場快照',variant='primary'); ph=gr.Markdown(); pp=gr.Plot(); pt=gr.Dataframe(interactive=False); pr=gr.Textbox(label='盤前完整報告',lines=16,interactive=False)
            pm.click(guard(premarket_ui),[mode],[ph,pp,pt,pr])
        with gr.Tab('06 盤後巡檢與通知'):
            gr.Markdown('先掃描再發送；重用本次巡檢資料及預先產生的圖表，不再次查詢金融 API。')
            saved_scan=gr.State(None)
            sb=gr.Button('掃描觀察清單'); st=gr.Dataframe(interactive=False); sf=gr.File(label='下載 JSON 報告'); sr=gr.JSON(label='完整巡檢結果')
            sb.click(guard(lambda *args:scan_ui(*args,include_prepared=True)),[mode,code,broker],[st,sf,sr,saved_scan])
            force=gr.Checkbox(label='強制重新發送（Demo 測試，略過此次去重）',value=False)
            confirm=gr.Checkbox(label='確認向已設定的 Telegram 聊天室實際發送')
            with gr.Row():
                check=gr.Button('測試 Telegram 連線')
                nb=gr.Button('發送 Telegram',variant='primary')
            no=gr.Textbox(interactive=False,label='通知狀態',lines=3)
            nd=gr.Dataframe(headers=['股票','項目','狀態','說明'],interactive=False,label='個別文字與圖片發送狀態')
            check.click(a.v26.telegram_check,[],no)
            nb.click(guard(lambda *args:notify(*args,detailed=True)),[mode,code,broker,confirm,force,saved_scan],[no,nd])
        with gr.Tab('07 排程與限制'):
            gr.Markdown('GitHub Actions 排程保留於完整 ZIP 的 `.github/workflows/monitor.yml`；台灣時間平日 15:30。需自行部署與驗證，Colab 關閉即停止網頁。美股僅日線與新聞；分點需權限；新聞僅標題；籌碼權重未校準。')
    return app

def launch(share=False):
    app=build(); password=os.getenv('GRADIO_PASSWORD') or secrets.token_urlsafe(16)
    if share: print('登入帳號：student；本次密碼：'+password+'（勿公開截圖）')
    return app.queue(default_concurrency_limit=1).launch(share=share,auth=('student',password) if share else None,theme=THEME,css=CSS,show_error=False,prevent_thread_lock=True)
if __name__=='__main__': launch()
