import fitz
from documents import preview_pages

def test_original_page_preview(tmp_path):
    p=tmp_path/'sample.pdf'
    with fitz.open() as d:
        for _ in range(4):
            page=d.new_page()
            page.insert_text((40,50),'Revenue  123  456')
        d.save(p)
    pages=preview_pages(p)
    assert len(pages)==3
    assert pages[0][1]=='PDF 第 1 頁'
    assert pages[0][0].mode=='RGB'
    assert max(pages[0][0].size)<=1601
