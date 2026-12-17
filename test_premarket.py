from premarket import *
NOW=datetime(2026,12,17,8,55,tzinfo=TZ)
def test_night():
 r={'date':'2026-12-17','futures_id':'TX','contract_date':'202701','trading_session':'after_market','close':20000,'spread':100,'spread_per':.5,'volume':100}
 assert night_parse([dict(r,trading_session='position'),r],NOW.date())['points']==100

def test_breadth():
 r={'stock_id':'2330','date':'2026-12-17 08:54:00','TickType':0,'close':100,'change_price':2}
 v=breadth_parse([r,r,dict(r,stock_id='2317',change_price=-2),dict(r,stock_id='2454',date='2026-12-16 08:54:00')],NOW,{'2330','2317','2454'})
 assert (v['up'],v['down'],v['covered'])==(1,1,2)
def test_missing(): assert outlook({'night':{'pct':1}})[0]=='資料不足，不判斷方向'
def test_vix_not_vote(): assert outlook({'vix':{'value':40},'night':{'pct':1},'nasdaq':{'pct':1},'dow':{'pct':1}})[0]=='偏多'
def test_calendar(): assert str(last_us(NOW))=='2026-12-16'
