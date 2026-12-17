from pathlib import Path
import tempfile
import requests
import agent as a

def official_document(symbol):
    a.validate_symbol(symbol)
    if not symbol.isdigit(): raise ValueError('美股請自行上傳官方文件')
    url=f'https://www.twse.com.tw/pdf/{symbol}_zh.pdf'
    r=requests.get(url,timeout=25,stream=True,allow_redirects=False)
    if r.status_code!=200: raise ValueError('未取得證交所公司資料 PDF，請至公開資訊觀測站下載後上傳')
    content=bytearray()
    for chunk in r.iter_content(65536):
        content.extend(chunk)
        if len(content)>15*1024*1024: raise ValueError('PDF 超過15MB')
    if not content.startswith(b'%PDF'): raise ValueError('來源未回傳 PDF，請自行上傳')
    with tempfile.NamedTemporaryFile(suffix='.pdf',delete=False) as f:
        f.write(content); return f.name,url

def search_document(mode,code,path,q,ocr=False,tables_enabled=False):
    from rag import search
    auto=mode=='官方公司資料（非完整財報）'
    url=None
    if auto: path,url=official_document(code)
    elif not path: raise ValueError('請先上傳 PDF')
    try:
        rows,info=search(path,q,ocr=ocr,tables_enabled=tables_enabled)
        if url:
            info['source_url']=url
            for row in rows: row['source_url']=url
        return rows,info
    finally:
        if auto: Path(path).unlink(missing_ok=True)


def preview_pages(path,limit=3):
    """Render bounded original page previews locally, keeping the PDF layout."""
    import fitz
    from rag import read_pdf
    from PIL import Image
    raw=read_pdf(path)
    images=[]
    with fitz.open(stream=raw,filetype='pdf') as doc:
        if doc.needs_pass or len(doc)>100: raise ValueError('PDF 加密或超過100頁')
        for i,page in enumerate(doc):
            if i>=limit: break
            rect=page.rect
            scale=min(2.0,1600/max(rect.width,rect.height,1))
            pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),colorspace=fitz.csRGB,alpha=False)
            images.append((Image.frombytes('RGB',(pix.width,pix.height),pix.samples),f'PDF 第 {i+1} 頁'))
    return images
