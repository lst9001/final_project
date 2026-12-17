"""Owner-only long polling. No order execution; no public commands."""
import os, time, threading, re
from pathlib import Path
import json
import requests
import agent as a
from news_tools import NAMES
HELP='/stock 2344 綜合分析\n/price 2344 股價\n/chip 2344 籌碼\n/news 2344 新聞\n/compare 2344 2408 比較\n/watchlist 觀察清單\n/add 2344 新增\n/remove 2344 移除\n/report 盤後摘要\n/alerts 異常\n/ai 問題\n/status 狀態'
class Bot:
    def __init__(self,mode='live',path='bot_watchlist.json'):
        self.mode=mode; self.path=Path(path); self.watch=['2330','2317']; self.last=None; self.stop=threading.Event(); self.thread=None
        if self.path.exists(): self.watch=json.loads(self.path.read_text())
    def report(self,r):
        t=r.get('technical',{}); c=r.get('chip',{}); f=r.get('fundamental',{}); inst=c.get('institution',{}); freshness=r.get('freshness',{}).get('items',{})
        return f"{r['symbol']} | {self.mode}\n收盤 {t.get('close')}；漲跌 {t.get('daily_pct')}%\n營收年增 {f.get('revenue_yoy')}%；毛利率 {f.get('gross_margin')}%\n籌碼 {r.get('score')}；外資近5日 {inst.get('foreign',{}).get('net5')}；融資變化 {c.get('margin_5d_pct')}%\n警示：{r.get('alerts')}\n資料日期/狀態："+'；'.join(f"{k} {v['date']} {v['status']}" for k,v in freshness.items())+f"\n缺項：{list(r.get('errors',{}))}"
    def handle(self,text):
        text=text.strip()[:1500]; parts=text.split(); cmd=parts[0].split('@')[0] if parts else ''; args=parts[1:]; src=a.Source(self.mode)
        if cmd in ('/start','/help'): return 'Stock Watch Agent v2.5\n'+HELP
        if cmd=='/status': return '監聽中；模式 '+self.mode+'；日線非即時'
        if cmd=='/watchlist': return ', '.join(self.watch)
        if cmd in ('/add','/remove'):
            s=a.validate_symbol(args[0].upper()) if args else None
            if not s: return '請輸入股票代號'
            if cmd=='/add' and s not in self.watch:
                if len(self.watch)>=10: return '最多10檔'
                self.watch.append(s)
            elif cmd=='/remove' and s in self.watch: self.watch.remove(s)
            self.path.write_text(json.dumps(self.watch)); return ', '.join(self.watch) or '清單空白'
        if cmd in ('/report','/alerts'):
            rows=a.scan(self.watch,src); return '\n\n'.join(self.report(r) for r in rows if cmd=='/report' or r['alerts']) or '沒有可判定的異常'
        if cmd in ('/stock','/price','/chip','/news','/compare'):
            if not args: return '請輸入股票代號，例如 /stock 2344'
            ss=[a.validate_symbol(s.upper()) for s in args[:2 if cmd=='/compare' else 1]]; self.last=ss[0]
            if cmd=='/news': return '\n\n'.join(f"{x['title']}\n{x.get('date')}\n{x.get('url')}" for x in a.news(ss[0],self.mode)) or '沒有符合條件的新聞'
            return '\n\n'.join(self.report(r) for r in a.scan(ss,src))
        if cmd.startswith('/') and cmd!='/ai': return HELP
        ss=list(dict.fromkeys([s for s,n in NAMES.items() if n.casefold() in text.casefold() or re.search(r'(?<![A-Za-z0-9])'+s+r'(?![A-Za-z0-9])',text,re.I)] + ([self.last] if self.last else [])+self.watch))[:10]
        if ss: self.last=ss[0]
        if not ss: return '請先 /add 股票代號'
        return a.ai_agent(text,src,ss)['answer'] or 'AI 未回覆'
    def api(self,method,body):
        try:
            r=requests.post('https://api.telegram.org/bot'+os.environ['TELEGRAM_BOT_TOKEN']+'/'+method,json=body,timeout=40); j=r.json()
            if not j.get('ok'): raise RuntimeError('Telegram API '+str(j.get('error_code','unknown')))
            return j['result']
        except Exception: raise RuntimeError('Telegram 連線失敗；檢查金鑰、Webhook 或其他 polling') from None
    def loop(self):
        offset=None; owner=int(os.environ['TELEGRAM_CHAT_ID'])
        while not self.stop.is_set():
            try:
                updates=self.api('getUpdates',{'offset':offset,'timeout':20,'allowed_updates':['message']})
                for u in updates:
                    offset=u['update_id']+1; m=u.get('message',{}); chat=m.get('chat',{})
                    if chat.get('type')!='private' or chat.get('id')!=owner or not m.get('text'): continue
                    try: answer=self.handle(m['text'])
                    except Exception: answer='查詢失敗，請檢查代號、資料權限或 Groq 額度。'
                    for i in range(0,len(answer),3500): self.api('sendMessage',{'chat_id':owner,'text':answer[i:i+3500]})
            except Exception: self.stop.wait(8)
    def start(self):
        if self.thread and self.thread.is_alive(): return '已啟動'
        if not os.getenv('TELEGRAM_BOT_TOKEN') or not os.getenv('TELEGRAM_CHAT_ID'): raise ValueError('缺少 Telegram Secrets')
        if self.api('getWebhookInfo',{}).get('url'): raise ValueError('請先移除既有 Webhook')
        self.thread=threading.Thread(target=self.loop,daemon=True); self.thread.start(); return '已啟動 Telegram 監聽'
