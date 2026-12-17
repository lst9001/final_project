from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import pandas as pd

def now_tw(): return datetime.now(ZoneInfo('Asia/Taipei'))
def expected_day(now):
    d=now.date() if now.hour>=18 else now.date()-timedelta(days=1)
    try:
        import exchange_calendars as xc
        return xc.get_calendar('XTAI').date_to_session(pd.Timestamp(d),direction='previous').date()
    except Exception:
        while d.weekday()>=5: d-=timedelta(days=1)
        return d

def audit(data,errors,mode,symbol,now=None):
    now=now or now_tw(); today=now.date(); expected=expected_day(now)
    rows={}
    for k in ('price','institution','foreign','holders','margin','short','broker','revenue','financial'):
        df=data.get(k); latest=None
        if df is not None and not df.empty and 'date' in df:
            dates=pd.to_datetime(df.date,errors='coerce').dropna()
            if len(dates): latest=dates.max().date()
        lag=(today-latest).days if latest else None
        status='無資料'; target=None
        if latest:
            if mode=='demo': status='合成資料'
            elif mode=='snapshot': status='歷史快照，非即時'
            elif latest>today: status='未來日期異常'
            elif k=='holders': status='週資料日期合理（未核對官方）' if lag<=10 else '可能過期'
            elif k=='revenue':
                target=(pd.Timestamp(today).replace(day=1)-pd.DateOffset(months=1 if today.day>=11 else 2)).strftime('%Y-%m')
                period=latest.strftime('%Y-%m')
                if {'revenue_year','revenue_month'}<=set(df):
                    periods=pd.to_datetime(dict(year=pd.to_numeric(df.revenue_year,errors='coerce'),month=pd.to_numeric(df.revenue_month,errors='coerce'),day=1),errors='coerce').dropna()
                    if len(periods): period=periods.max().strftime('%Y-%m')
                status='期間合理（未核對公告）' if period>=target else '可能過期'
            elif k=='financial': status='季度日期合理（未核對公告）' if lag<=150 else '可能過期'
            elif not symbol[0].isdigit(): status='美股日線，需核對交易所時區與收盤' if lag<=4 else '可能過期'
            else:
                target_day=expected_day(now.replace(hour=18)) if k=='price' and (now.hour,now.minute)>=(13,30) else expected
                target=str(target_day); status='日期達估計交易日（未核對官方公布）' if latest>=target_day else '可能過期／休市或未公布'
        rows[k]={'date':str(latest) if latest else None,'age_days':lag,'expected':target,'status':status,'note':errors.get(k,''),'source':(df.attrs.get('provider','FinMind' if symbol[0].isdigit() else 'Yahoo Finance') if latest and mode in ('live','snapshot') else '合成資料' if latest else '')}
    return {'checked_at':now.isoformat(),'items':rows,'notice':'行情以13:30、其餘日頻以18:00為保守基準；採交易日曆（失敗則平日估計）。月營收、財報為資料期間；未核對個股停牌及官方公布，非即時行情。'}
