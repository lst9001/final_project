import pytest
import fitz
import numpy as np
import rag

@pytest.fixture
def pdf(tmp_path):
    p=tmp_path/'finance.pdf'
    with fitz.open() as d:
        d.new_page().insert_text((50,50),'Gross margin outlook is 55 percent. Revenue guidance is 20 billion.')
        d.new_page().insert_text((50,50),'Unrelated equipment maintenance.')
        d.save(p)
    return p

def test_chinese_query(pdf):
    rows,info=rag.search(pdf,'毛利率展望')
    assert rows and rows[0]['page']==1 and 'gross margin' in info['expanded_query']
    assert info['pages']==2 and info['chars']>0 and '55 percent' in info['preview']

def test_cache(pdf):
    rag.clear_cache()
    rag.search(pdf,'營收')
    before=rag._parse.cache_info().hits
    rag.search(pdf,'毛利率')
    assert rag._parse.cache_info().hits>before

def test_blank_pdf(tmp_path):
    p=tmp_path/'empty.pdf'
    with fitz.open() as d:
        d.new_page(); d.save(p)
    rows,info=rag.search(p,'毛利率')
    assert not rows and info['chars']==0

def test_bad_pdf(tmp_path):
    p=tmp_path/'bad.pdf'; p.write_text('not pdf')
    with pytest.raises(ValueError): rag.search(p,'Revenue')

def test_ui_headers(pdf,monkeypatch):
    import app
    monkeypatch.setattr('documents.search_document',lambda *a: ([],dict(filename='a.pdf',pages=1,chars=0,tables=0,ocr_pages=0,method='TF-IDF',expanded_query='Revenue',warnings=[],preview='')))
    status,preview,df=app.quick_document('自行上傳','2330',str(pdf),'Revenue')
    assert list(df.columns)==app.RAG_HEADERS and df.empty and '未找到' in status
