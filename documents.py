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

def query_document(mode,code,path,q):
    if not q.strip(): raise ValueError('請輸入問題')
    auto=mode=='官方公司資料（非完整財報）'; url=None
    if auto: path,url=official_document(code)
    elif not path: raise ValueError('請先上傳文字型 PDF，或選擇官方公司資料模式')
    try:
        evidence=a.pdf_search(path,q)
        if url:
            for item in evidence: item['source_url']=url
        return evidence
    finally:
        if auto: Path(path).unlink(missing_ok=True)
