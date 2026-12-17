"""Local multilingual hybrid retrieval. No PDF text is sent to an embedding API."""
import hashlib
import re
import threading
from functools import lru_cache
from pathlib import Path
import numpy as np

MODEL = 'BAAI/bge-m3'
TERMS = [
    ('毛利率','gross margin','gross profit margin'),
    ('毛利','gross profit'),
    ('營收','營業收入','收入','revenue','net sales'),
    ('展望','財測','預測','outlook','guidance','forecast','expected'),
    ('下一季','下季','下一季度','next quarter','fourth quarter'),
    ('淨利','稅後淨利','net income','net profit'),
    ('每股盈餘','每股 earnings','earnings per share','EPS'),
    ('資產','assets'), ('負債','liabilities'),
    ('營業利益','operating income','operating profit'),
    ('現金流','cash flow'), ('資本支出','capital expenditure','capex'),
    ('存貨','inventory','inventories'), ('股利','dividend'),
    ('營業利益率','operating margin'), ('需求','demand'),
]

def expand_query(q):
    q=q.strip()
    if not q: raise ValueError('請輸入問題')
    q=q[:2000]
    extra=[]
    for group in TERMS:
        if any(t.casefold() in q.casefold() for t in group):
            extra.extend(group)
    return q+' '+ ' '.join(dict.fromkeys(extra)) if extra else q

def read_pdf(path):
    with open(path,'rb') as f:
        raw=f.read(15*1024*1024+1)
    if len(raw)>15*1024*1024: raise ValueError('PDF 超過15MB')
    if not raw.startswith(b'%PDF'): raise ValueError('不是有效 PDF')
    return raw

_LOCK=threading.RLock()

@lru_cache(maxsize=4)
def _parse(raw,ocr=False,tables_enabled=False):
    import fitz
    chunks=[]; preview=[]; warnings=[]; chars=0; tables=0; ocr_pages=0
    with fitz.open(stream=raw,filetype='pdf') as doc:
        if doc.needs_pass: raise ValueError('PDF 已加密，請先解除密碼')
        if len(doc)>100: raise ValueError('目前最多支援100頁，請分割文件')
        pages=len(doc)
        for i,page in enumerate(doc,1):
            text=page.get_text(sort=True)
            kind='文字'
            if len(text.strip())<30 and ocr:
                try:
                    tp=page.get_textpage_ocr(language='eng+chi_tra',dpi=150,full=True)
                    text=page.get_text(textpage=tp,sort=True)
                    kind='OCR'; ocr_pages+=1
                except Exception:
                    warnings.append(f'第{i}頁 OCR 無法執行，請確認 Tesseract 及語言包')
            if not text.strip(): warnings.append(f'第{i}頁沒有可擷取文字')
            chars+=len(text.strip())
            if len(preview)<3: preview.append(f'--- PDF 第{i}頁 ---\n'+text[:1500])
            for start in range(0,len(text),650):
                part=text[max(0,start-100):start+650].strip()
                if part: chunks.append(dict(id=f'P{i}-{start}',page=i,text=part,kind=kind))
            if tables_enabled and kind=='文字' and hasattr(page,'find_tables'):
                try:
                    for j,table in enumerate(page.find_tables().tables,1):
                        rows=table.extract()
                        if not rows: continue
                        tables+=1
                        header=' | '.join(str(x or '') for x in rows[0])
                        for n in range(1,max(2,len(rows)),6):
                            body='\n'.join(' | '.join(str(x or '') for x in row) for row in rows[n:n+6])
                            content=(header+'\n'+body).strip()
                            if content: chunks.append(dict(id=f'P{i}-T{j}-{n}',page=i,text=content[:1800],kind='表格'))
                except Exception:
                    warnings.append(f'第{i}頁表格未能完整解析')
    if len(chunks)>2500: raise ValueError('文件段落過多，請分割 PDF')
    return chunks,dict(pages=pages,chars=chars,tables=tables,ocr_pages=ocr_pages,warnings=warnings,preview='\n\n'.join(preview))

def inspect_pdf(path,ocr=False):
    raw=read_pdf(path)
    with _LOCK: _,info=_parse(raw,bool(ocr))
    return dict(info,filename=Path(path).name)

@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer
    # No remote code execution; model weights are downloaded locally on first use.
    return SentenceTransformer(MODEL,device='cpu',trust_remote_code=False)

@lru_cache(maxsize=4)
def _vectors(raw,ocr,tables_enabled=False):
    chunks,_=_parse(raw,ocr,tables_enabled)
    return np.asarray(_model().encode([x['text'] for x in chunks],batch_size=8,normalize_embeddings=True,show_progress_bar=False))

@lru_cache(maxsize=4)
def _lexical_index(raw,ocr,tables_enabled):
    from sklearn.feature_extraction.text import TfidfVectorizer
    chunks,_=_parse(raw,ocr,tables_enabled)
    v=TfidfVectorizer(analyzer='char',ngram_range=(2,4))
    return v,v.fit_transform([x['text'] for x in chunks])

def search(path,question,k=4,semantic=False,ocr=False,embedder=None,tables_enabled=False):
    from sklearn.feature_extraction.text import TfidfVectorizer
    q=expand_query(question)
    raw=read_pdf(path)
    with _LOCK:
        chunks,info=_parse(raw,bool(ocr),bool(tables_enabled))
        info=dict(info,filename=Path(path).name,expanded_query=q,method='中英關鍵字＋TF-IDF')
        if not chunks:
            info['warnings']=info['warnings']+['無可擷取文字；請啟用 OCR 或更換文件']
            return [],info
        v=TfidfVectorizer(analyzer='char',ngram_range=(2,4))
        try:
            v,m=_lexical_index(raw,bool(ocr),bool(tables_enabled))
            lexical=(m@v.transform([q]).T).toarray().ravel()
        except ValueError:
            lexical=np.zeros(len(chunks))
        sem=None
        if semantic:
            try:
                if embedder is None:
                    vec=_vectors(raw,bool(ocr),bool(tables_enabled))
                    query=np.asarray(_model().encode([question],normalize_embeddings=True,show_progress_bar=False))[0]
                else:
                    vec=np.asarray(embedder.encode([x['text'] for x in chunks],normalize_embeddings=True))
                    query=np.asarray(embedder.encode([question],normalize_embeddings=True))[0]
                sem=np.clip(vec@query,0,1)
                if not np.isfinite(sem).all(): raise ValueError('invalid embedding')
                info['method']='Hybrid：中英關鍵字＋TF-IDF＋BGE-M3'
            except Exception:
                sem=None
                info['warnings']=info['warnings']+['語意模型未能載入或執行，已回退 TF-IDF']
        score=lexical if sem is None else .55*lexical+.45*sem
        valid=(lexical>=.035) if sem is None else ((lexical>=.035)|(sem>=.55))
        metric=metric_for(question)
        if metric and not semantic:
            hits=metric_evidence(chunks,metric)
            return [dict(c,file=Path(path).name,similarity=None,lexical=None,semantic=None) for c in hits[:max(1,min(int(k),8))]],info
        out=[]
        for i in np.argsort(score)[::-1]:
            if not valid[i]: continue
            c=dict(chunks[i],file=Path(path).name,similarity=float(score[i]),lexical=float(lexical[i]),semantic=None if sem is None else float(sem[i]))
            if any(c['text']==x['text'] for x in out): continue
            out.append(c)
            if len(out)>=max(1,min(int(k),8)): break
        return out,info

def clear_cache():
    with _LOCK:
        _vectors.cache_clear()
        _parse.cache_clear()
        _lexical_index.cache_clear()

# Specific financial line evidence; never guess a period or a currency.
METRICS={
 '營收':r'(?<![A-Za-z])(?:net\s+(?:revenue|sales)|(?:total\s+)?revenue|net sales)(?![A-Za-z])|營業收入|營收',
 '毛利率':r'(?<![A-Za-z])gross\s+(?:profit\s+)?margin(?![A-Za-z])|毛利率',
 '每股盈餘 EPS':r'(?<![A-Za-z])(?:earnings\s+per\s+share|EPS)(?![A-Za-z])|每股盈餘',
 '營運展望':r'\b(?:outlook|guidance|forecast|expect(?:s|ed)?|projected)\b|展望|預期|財測',
}
def metric_for(q):
    return next((k for k in METRICS if q.strip().casefold()==k.casefold()),None)

def metric_evidence(chunks,metric):
    pattern=re.compile(METRICS[metric],re.I)
    found=[]; seen=set()
    for c in chunks:
        lines=c['text'].splitlines()
        for i,line in enumerate(lines):
            if not pattern.search(line): continue
            # Include adjacent numeric rows only, never unrelated paragraph.
            text=line.strip()
            if not re.search(r'\d',text) and i+1<len(lines) and re.fullmatch(r'[\d\s,.$%()−–+\-|]+',lines[i+1]):
                text+=' | '+lines[i+1].strip()
            if metric=='營運展望' and not re.search(r'quarter|year|revenue|margin|demand|growth|季度|營收|毛利率|需求|成長',text,re.I): continue
            if (c['page'],text) in seen: continue
            seen.add((c['page'],text))
            found.append(dict(c,id=c['id']+'-L'+str(i),text=text))
    return found

def extract_metrics(path,ocr=False,tables_enabled=False):
    raw=read_pdf(path)
    with _LOCK: chunks,info=_parse(raw,bool(ocr),bool(tables_enabled))
    result=[]
    for metric in METRICS:
        rows=metric_evidence(chunks,metric)
        # Values are deliberately candidates, not final interpreted financial figures.
        for row in rows[:3]:
            text=row['text']
            if metric=='毛利率': vals=re.findall(r'\d+(?:\.\d+)?\s*(?:%|percent)',text,re.I)
            elif metric=='營運展望': vals=[]
            else:
                match=re.search(METRICS[metric],text,re.I)
                tail=text[match.end():] if match else ''
                vals=re.findall(r'(?<![A-Za-z])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:\s*(?:billion|million|thousand|元|億|萬))?',tail,re.I)
            result.append([metric,' / '.join(vals) if vals else '請核對原文',row['page'],text,'候選值；期間與單位須核對'])
        if not rows: result.append([metric,'未找到明確證據',None,'','不代表全文沒有'])
    return result
