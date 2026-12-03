#!/usr/bin/env python3
"""시장 상황판 — desk.json 생성 (옐로우닷 v3.1)

2026-11-24 중심을 시장으로 (사용자: 스크리너는 옐로우닷만을 위한 게 아니다 — 시장 전반 상황을 보고 싶다.
  옐로우닷 · 스위치법은 주가가 많이 빠져 진입 기회가 될 수 있는지 보는 신호일 뿐). 판정 규칙은 그대로.
  - 결론 문장(headline)은 시장만: 주가(S&P500 흐름, 다른 지수가 두 단계 넘게 깊으면 괄호) + 분위기(불안 VIX · 회사 부도 걱정 — 예전 이름 '돈줄', 2026-11-24 사용자: 무슨 말인지 모르겠다).
  - 지수마다 mkt: 최고가 대비 단계(−5% · −10% · −20% 경계: 최고가 근처 · 가벼운 하락 · 조정 · 하락장 — 흔히 쓰는
    눌림 · 조정 · 약세장 기준), 200일 평균, 최근 한 달 흐름(빠지는 중 · 되오르는 중), 3개월 그래프, 종목별 탭 해석 글.
  - 옐로우닷은 화면의 '진입 신호' 칸과 종목별 탭 해석 아래 한 묶음으로 보인다.

v3.1 (2026-11-24 사용자: CCI가 기능을 안 하면 빼도 좋다 · 시장 참고에 월봉 과열 꺾임을 넣어 달라)
  - 옐로우닷 = 두 지표(빠르기 %K ≤ 20 · 힘 RSI ≤ 30)가 모두 바닥권인 날. CCI(≤ −100)를 뺐다.
    근거: 스크리너 62종목 전체 기록에서 CCI만 걸러 낸 날은 옐로우닷 날 5,664일 가운데 158일, 첫날이 달라진 건 3,058번 가운데 139번(4.5%).
    9종목 옐로우업다운(3종목까지 동시에 · 고르는 차례 100가지 가운데값) 2011~ 연 +12.9% · 낙폭 −35%, 1999~ 가상의 3배 +6.5% · −69%로
    세 지표와 소수점까지 같았다. 개별주·업종 ETF에서도 CCI가 막은 신호가 더 나쁘지 않았다.
    세 번째 확인 지표 후보(거래량 1.5배 · 볼린저밴드 하단 · VIX 급등 · MFI · 50일선·1년 고점 대비 깊이)도 시험했지만 꾸준히 나은 것이 없었다.
  - 시장 참고에 '하이일드 스프레드'(FRED BAMLH0A0HYM2)를 더했다 — 판정에 쓰지 않는다. 근거는 CLAUDE.md '방법론 검토'.
  - 시장 참고에 '부도 걱정 급증'(빨간 점 · 예전 이름 '돈줄 경고')을 더했다: 회사채 BAA 스프레드(FRED BAA10Y)가 10거래일 사이 +0.2%p 넘게 벌어진 날.
    사용자 결정(같은 날): 시작 금액을 절반으로 줄이는 규칙 대신 경고만 띄우고 판단은 직접 한다. 판정·옐로우업다운 계산은 그대로.
  - 2026-11-26 검토(사용자: 검토해 주고 개선점 찾아 줘): FRED는 BAA를 하루 이틀 늦게 올려 옐로우닷 날 아침 상황판에는 이틀 전 값이 보인다.
    그 늦음대로 늦춰 다시 시험하면 '켜지면 시작 금액 절반' 효과가 사라졌다(1999~ 가상의 3배 최대 낙폭 −69% → 2일 늦음 −69% · 1일 늦음 −55%,
    고르는 차례 60가지 가운데 나아진 차례 0 · 31). 그날 종가로 아는 회사채 ETF(LQD)와 국채 ETF(IEF)의 10거래일 수익 차이로 재면
    −69% → −48%(60가지 모두 나아짐) · 2011~ 그대로. 사용자 결정으로 빨간 점을 이것으로 켠다(credit_etf · 1.7%p 넘게 뒤처지면).
    하이일드 · BAA 값은 보여 주기만 한다. FRED를 못 받으면 지난 상황판 값을 10일 동안 '새 값 없음'으로 이어 쓴다(keep_old).
  - 시장 참고에 '월봉 과열 꺾임'(SPY·QQQ·SOXX 월봉 %K·CCI·RSI가 모두 과열권에 들어갔다가 모두 내려온 달)을 더했다.
    판정에는 쓰지 않는다. 월봉에서는 CCI(20개월)가 하는 일이 있어 세 지표 그대로 둔다(빼면 신호가 잦아지고 경고 효과가 약해짐).
    근거(1993~, 그 지수 수정종가): 다음 1년이 평소보다 덜 오르고 더 깊게 빠졌다 — SPY 12개월 뒤 +4.2%(평소 +12.2%) · 1년 안 최저 −15.7%(−10.6%),
    QQQ +11.6%(+14.6%) · −17.5%(−12.8%), SOXX +17.3%(+20.7%) · −22.3%(−17.4%). 3·6개월 뒤는 평소만큼 올라 '곧 하락' 신호는 아니다.
    옐로우업다운에 붙이면(꺾임 뒤 6·12개월 조심) 수익만 줄어 쓰지 않는다.

v3.0

v3.0 (2026-11-23 사용자: 블로그 원문은 이제 중요하지 않다 — 원문 내용은 지우고 '옐로우닷'과 '옐로우업다운'으로 우리 방법을 찾자)
  남긴 것은 우리 방법 둘뿐이다.
  - 옐로우닷: 기준자산(SPY·QQQ·SOXX)의 지표가 모두 바닥권인 날(v3.0은 세 지표 %K ≤ 20 · CCI ≤ −100 · RSI ≤ 30, v3.1부터 %K · RSI 둘)
    (짧은 사이에 너무 많이 빠졌다는 뜻 · 예전 이름 '노란 점'). 계산은 종가 수집과 같은 market.is_dip.
  - 옐로우업다운: 옐로우닷 다음 거래일 장 마감에 1포트로 시작하는 예비 자금 운용(market.updown_past) — 종목 탭에서만 보인다.
    상황판은 2026-11-23 사용자 말대로 옐로우업다운을 쓰지 않는다('그날의 상황만 알고 싶다, 옐로우업다운 매수·매도는 빼고 옐로우닷이 떴다 정도만').
    과거 +10%·+20% 도달률은 SPY→UPRO · QQQ→TQQQ · SOXX→SOXL 3배 상품으로 센다(2026-11-23 사용자: SPY 3배는 주가가 낮은 UPRO로 — 그전에는 SPXL,
    도달률은 SPY 1배로 세어 세 줄의 숫자를 견줄 수 없었다).
  뺀 것: 원문(블로그) 🟢🟡 판정, 반등 신호·취소선, VIX 완화 단계, 주·월 단위 흐름, UVIX 새 최저가 사이클,
         반등 신호 성적표·기록, 지난 판정 기록.
  근거(2026-11-23 백테스트 — 9종목 · 옐로우업다운 −5%·+10% · 비용 0.1% · 3종목까지 동시에 · 2011~2026, 연 수익/최대 낙폭):
    옐로우닷 그대로 +9.7%/−29% (2011~18 +5.2% · 2019~26 +12.2%)
    원문 'VIX 악화인 날 거르기' +6.5%/−19% — 두 기간 모두 수익이 줄었다(사이클 127 → 50번)
    원문 '반등 신호까지 기다리기' +10.6%/−37% — 앞 기간만 나았고(+7.1%) 뒤 기간은 못했으며(+9.8%) 낙폭이 컸다
    200일 평균 위에서만 +3.8%/−22% · 아래에서만 +9.2%/−37% — 나아지지 않았다
    RSI 35로 넓히기 +13.5%/−37% — 더 자주 사서 수익과 낙폭이 함께 커졌다. 사용자가 정하기 전까지 30 그대로
  VIX·UVIX는 판정에 쓰지 않고 참고로만 보여 준다.
  desk_log.json은 v2.x 원문 판정을 화면에 보인 그대로 남긴 기록(2026-11-23까지)이다. 더 쓰지 않고 고치지도 않는다.
"""
import urllib.request, csv, io, json, time, datetime, sys
from market import (UA, fetch, drop_glitch, sma, indicators, is_dip, dip_past, any_past, dip_targets, TARGET, TARGET2, DIP_DAYS, DIP_FAST)

RULE = '옐로우닷 v3.1'
PAIRS = [('UPRO', 'SPY'), ('TQQQ', 'QQQ'), ('SOXL', 'SOXX')]   # (과거 결과를 셀 3배 상품, 기준자산) — 화면 순서
SYMS = ['SPY', 'QQQ', 'SOXX', 'TQQQ', 'SOXL', 'UPRO', 'UVIX', '^VIX']
NAMES = {'SPY': 'S&P500', 'QQQ': '나스닥', 'SOXX': '반도체'}   # 결론 문장에 쓰는 우리말 이름
EUN = {'SPY': '은', 'QQQ': '은', 'SOXX': '는'}                    # 그 이름 뒤 조사
GA = {'SPY': '이', 'QQQ': '이', 'SOXX': '가'}
PHASE = ['최고가 근처', '가벼운 하락', '조정', '하락장']           # 최고가 대비 −5% · −10% · −20% 경계 (phase_of)
SPARK = 63        # 요약 '주가' 줄 그래프 — 3개월
RECENT = 20       # 옐로우닷이 꺼진 지 이 거래일 안이면 결론 문장에 마지막 옐로우닷을 적는다


# ───────────── 자료 받기 ─────────────
def fetch_vx(date):
    """Cboe 일일 정산가에서 VIX 선물 근월·차근월 (만기가 date 뒤인 월물 순). 실패하면 None"""
    try:
        url = f'https://www.cboe.com/us/futures/market_statistics/settlement/csv?dt={date}'
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=25) as r:
            txt = r.read().decode('utf-8', 'replace')
        seen = {}
        for row in csv.DictReader(io.StringIO(txt)):
            if row.get('Product') == 'VX' and (row.get('Symbol') or '').startswith('VX/'):
                exp = row['Expiration Date']
                if exp > date:
                    seen[exp] = float(row['Price'])
        exps = sorted(seen)
        if len(exps) >= 2 and seen[exps[0]] > 0 and seen[exps[1]] > 0:
            return {'vx1': seen[exps[0]], 'vx1exp': exps[0], 'vx2': seen[exps[1]], 'vx2exp': exps[1]}
    except Exception as e:
        print(f'  VIX 선물 실패: {e}')
    return None


def pct(a, b):
    return round((a / b - 1) * 100, 1)


def md(d):
    return f"{int(d[5:7])}/{int(d[8:10])}"


def bad_data(B):
    """분할·병합 직후 보정이 덜 된 자료 — 하루 25% 넘게 달라졌거나 종가가 고가·저가 밖"""
    return abs(B[-1]['c'] / B[-2]['c'] - 1) > 0.25 or any(not (b['l'] <= b['c'] <= b['h']) for b in B[-5:])


# ───────────── 옐로우닷 · 오늘의 해석 ─────────────
def dip_card(base, prod, bars, I):
    """옐로우닷 상태 · 과거 결과 · 진입 신호 글(쉬운 말 한 문장과 불렛) — 그날의 상황만, 매수·매도 안내는 쓰지 않는다.
       종목별 탭에서 시장 해석(mkt_state) 아래 '진입 신호 · 옐로우닷' 묶음으로 보인다"""
    B = bars[base]; last = len(B) - 1
    P = [b for b in bars[prod] if b['d'] <= B[-1]['d']]
    S = {b['d']: b['c'] for b in bars['SPY']}
    pc = {b['d']: b['c'] for b in P}
    on = is_dip(I, last)
    run = 0
    while on and run <= last and is_dip(I, last - run):
        run += 1
    li = next((i for i in range(last, max(last - 250, 0), -1) if is_dip(I, i)), None)
    r = {'on': on, 'run': run, 'past': dip_past(B, I, P),
         'k': round(I['k'][-1], 1), 'rsi': round(I['rsi'][-1], 1)}
    if r['past']:
        r['past'].update(any_past(B, P))                # 평소(아무 날) 비율 · 1년 뒤 — 옐로우닷 과거 결과 옆에 견줄 값
    if li is not None:
        d = B[li]['d']
        r['last'] = {'date': d, 'age': last - li, 'close': round(B[li]['c'], 2), 'mv': pct(B[-1]['c'], B[li]['c']),
                     'pmv': pct(P[-1]['c'], pc[d]) if d in pc and P and P[-1]['d'] == B[-1]['d'] else None}   # 상품 가격이 늦으면 비움
    # 최근 한 달 고점에서 얼마나, 며칠 만에 빠졌나. 같은 기간 시장 전체(SPY)는 어땠나
    w = B[-21:]
    hi = max(range(len(w)), key=lambda i: w[i]['c'])
    lo = min(range(hi, len(w)), key=lambda i: w[i]['c'])
    drop = pct(w[lo]['c'], w[hi]['c']); days = lo - hi
    spy = (pct(S[w[lo]['d']], S[w[hi]['d']]) if w[lo]['d'] in S and w[hi]['d'] in S and base != 'SPY' else None)
    back = pct(B[-1]['c'], w[lo]['c']) if lo < len(w) - 1 else None
    r['drop'] = {'pct': drop, 'days': days, 'from': w[hi]['d'], 'to': w[lo]['d'], 'spy': spy, 'back': back}
    if days and drop <= -3 and spy is not None:
        r['drop']['note'] = '시장 전체가 함께 빠진 하락입니다' if spy <= drop / 3 else '시장보다 이 종목군이 유독 많이 빠졌습니다'

    lastd = r.get('last')
    ok = lambda v: ' ✓' if v else ''
    cond = f"옐로우닷 조건: 빠르기 {r['k']} (20 이하{ok(r['k'] <= 20)}) · 힘 {r['rsi']} (30 이하{ok(r['rsi'] <= 30)})"
    if on:
        # 켜진 날수는 결론 문장에만 — 불렛에서 다시 말하지 않는다
        head = (f'오늘 옐로우닷이 켜졌습니다. {base}가 급하게 내려 두 지표가 모두 바닥권에 들어갔습니다.' if run <= 1 else
                f'옐로우닷이 {run}일째 켜져 있습니다. {base}의 두 지표가 모두 바닥권에 머물러 있습니다.')
        why = ['바닥권: 빠르기·힘 두 지표가 모두 기준선 아래 — 짧은 사이에 너무 많이 빠졌다는 뜻입니다',
               '바닥이 확인된 것은 아닙니다. 내려오는 중이라 더 빠질 수도 있습니다']
    elif lastd and lastd['age'] <= RECENT:
        head = f"마지막 옐로우닷은 {lastd['age']}거래일 전({md(lastd['date'])})입니다. 그 뒤 {base} {lastd['mv']:+.1f}%입니다."
        why = [cond]
    else:
        head = '옐로우닷이 꺼져 있습니다. 두 지표가 모두 바닥권에 들어가야 켜집니다.'
        why = [cond, f"마지막 옐로우닷은 {md(lastd['date'])} ({lastd['age']}거래일 전), 그 뒤 {base} {lastd['mv']:+.1f}%"
               if lastd else None]
    r['head'] = head; r['why'] = [x for x in why if x]
    return r


def phase_of(dd):
    """최고가 대비(%) → 단계 0 최고가 근처 · 1 가벼운 하락(−5% 아래) · 2 조정(−10% 아래) · 3 하락장(−20% 아래)"""
    return 0 if dd > -5 else 1 if dd > -10 else 2 if dd > -20 else 3


def mkt_state(base, B, I, drop):
    """시장 쪽 값 — 최고가 대비 단계 · 200일 평균 · 최근 한 달 흐름(dip_card의 drop) · 3개월 그래프 · 종목별 탭 '오늘의 해석' 글.
       2026-11-24 사용자: 스크리너는 시장 전반 상황을 보는 곳이고 옐로우닷은 그 안의 진입 기회 신호일 뿐.
       장중에는 화면이 지금 가격으로 최고가 대비 · 200일 평균을 다시 센다(o200 = 평균에서 빠질 가장 오래된 종가)"""
    c = [b['c'] for b in B]; n = len(c)
    ai = max(range(n), key=lambda i: c[i]); yi = max(range(max(0, n - 252), n), key=lambda i: c[i])
    dd = pct(c[-1], c[ai]); ph = phase_of(dd)
    r = {'ath': round(c[ai], 2), 'athD': B[ai]['d'], 'dd': dd, 'phase': ph}
    if yi != ai:                                   # 1년 고점이 역대 고점과 다를 때만 따로
        r['hi1y'] = round(c[yi], 2); r['hi1yD'] = B[yi]['d']; r['dd1y'] = pct(c[-1], c[yi])
    m200 = sma(c, 200)
    if m200[-1]:
        r['m200'] = round(m200[-1], 2); r['d200'] = pct(c[-1], m200[-1]); r['o200'] = round(c[-200], 4)
    mv = None                                      # 최근 한 달 고점에서 5% 넘게 빠졌으면 — 저점 뒤 2% 넘게 올랐나
    if drop and drop.get('days') and drop['pct'] <= -5:
        mv = 'rebound' if (drop.get('back') or 0) >= 2 else 'fall'
    r['move'] = mv; r['lo'] = drop['to'] if mv else None
    k = min(SPARK, n)
    r['spark'] = {'c': [round(x, 2) for x in c[-k:]],
                  'm200': [None if v is None else round(v, 2) for v in m200[-k:]],
                  'dots': [i for i in range(k) if is_dip(I, n - k + i)]}
    nm = NAMES.get(base, base) + EUN.get(base, '은')
    st = ['최고가 근처', '가벼운 하락 구간', '조정 구간', '하락장'][ph]
    ms = f"{md(drop['to'])} 저점에서 되오르는 중입니다" if mv == 'rebound' else '빠지는 중입니다' if mv == 'fall' else None
    r['head'] = f"{nm} {st}이고, {ms}." if ms else f"{nm} {st}입니다."
    ymd = lambda d: f"{d[:4]}.{int(d[5:7])}.{int(d[8:10])}"
    why = [f"{'역대' if 'hi1y' in r else '1년 · 역대'} 최고(${r['ath']:,.2f} · {ymd(r['athD'])})보다 {dd:+.1f}%"]
    if 'hi1y' in r:
        why.append(f"1년 고점(${r['hi1y']:,.2f} · {ymd(r['hi1yD'])})보다 {r['dd1y']:+.1f}%")
    if 'm200' in r:
        why.append(f"200일 평균(${r['m200']:,.2f})보다 {r['d200']:+.1f}% — 긴 흐름 {'위' if r['d200'] >= 0 else '아래'}")
    r['why'] = why
    return r


def history(base, prod, bars, I, n=21):
    """최근 n거래일의 봉·지표·옐로우닷·+10% 닿은 날(옐로우닷 다음 날 상품을 샀다면)"""
    B = bars[base]; P = bars.get(prod) or []          # 상품을 못 받았으면 +10% 닿은 날 표시만 없다
    hits = {t['hit'] for t in dip_targets(B, I, P, B[max(0, len(B) - n)]['d']) if t['hit']}
    r2 = lambda v: None if v is None else round(v, 2)
    out = []
    for i in range(max(0, len(B) - n), len(B)):
        b = B[i]; dot = is_dip(I, i)
        out.append({'d': b['d'], 'o': r2(b['o']), 'h': r2(b['h']), 'l': r2(b['l']), 'c': r2(b['c']),
                    'bu': r2(I['bu'][i]), 'bl': r2(I['bl'][i]), 'm50': r2(I['m50'][i]),
                    'k': round(I['k'][i], 1), 'rsi': round(I['rsi'][i], 1),
                    'disp': round(I['disp'][i], 1), 'dot': dot,
                    'marks': (['ro'] if dot else []) + (['tg'] if b['d'] in hits else [])})
    return out


def stage_of(c):
    """옐로우닷 상태(켜짐·꺼짐) · 짧은 숫자(stats) — 종목별 탭 머리가 쓴다. 요약은 2026-11-24부터 진입 신호 칸이 dip을 바로 읽는다"""
    if c['state'] == 'wait':
        return {'on': False, 'cls': 'wait', 'text': '자료 확인 중', 'stats': []}
    d = c['dip']; last = d.get('last')
    if d['on']:
        text, cls = (f"옐로우닷 {d['run']}일째" if d['run'] > 1 else '옐로우닷 오늘'), 'on'
    else:
        text, cls = '옐로우닷 꺼짐', 'off'                # 마지막 날짜는 stats('옐로우닷(10/14) 뒤')가 말한다
    stats = []
    past = d.get('past')
    if d['on'] and past:                               # 켜진 날: 과거에 다음 날 샀다면 +10%에 15·30거래일 안(DIP_FAST·DIP_DAYS) — 화면이 색 칸으로
        stats.append(('과거', [past.get('hitF'), past['hit']], 'past'))
    elif last and last.get('pmv') is not None:
        stats.append((f"{md(last['date'])} 뒤 {c['prod']}", f"{last['pmv']:+.1f}%", ''))   # 마지막 옐로우닷 날 뒤 3배 상품 등락 · 노란 점은 '켜짐'으로 읽혀서 뺌
    return {'on': d['on'], 'cls': cls, 'text': text, 'stats': stats}


def headline(cards, vix=None, hy=None, credit=None, etf=None):
    """요약 결론 — 시장 전체 (2026-11-24 사용자: 스크리너는 시장 전반 상황을 보는 곳, 옐로우닷은 진입 기회 신호일 뿐).
       주가: S&P500의 최근 한 달 흐름(빠지는 중 · 되오르는 중), 없으면 최고가 대비 단계. 다른 지수가 두 단계 넘게 깊으면 괄호로.
       분위기: 불안(VIX 20 · 30 경계)과 회사 부도 걱정(부도 걱정 급증 = etf.warn · 하이일드 스프레드가 2주 +0.2%p 넘게 벌어짐 또는 1년 중 가장 넓음,
       하이일드가 없으면 회사채(BAA) 2주 +0.1%p 넘게).
       옐로우닷은 화면의 '진입 신호' 칸이 보여 준다 — 여기서는 말하지 않는다. 매수·매도 안내도 쓰지 않는다"""
    live = [c for c in cards if c['state'] != 'wait' and c.get('mkt')]
    if not live:
        return '자료를 확인하는 중입니다.'
    S = next((c for c in live if c['base'] == 'SPY'), live[0]); m = S['mkt']
    # 주어는 S&P500이면 '주가' — S&P500 칸이 없는 날(분할 보정 확인 중)은 그 지수 이름을 그대로 쓴다
    sb = S['base']; nm = '주가' if sb == 'SPY' else NAMES.get(sb, sb)
    eun = '는' if sb == 'SPY' else EUN.get(sb, '은'); ga = '가' if sb == 'SPY' else GA.get(sb, '이')
    st = ['', '', '조정 구간이고, ', '하락장이고, '][m['phase']]    # 조정 · 하락장이면 단계도 함께
    if m['move'] == 'fall':
        a = f"{nm}{eun} {st}아직 빠지는 중입니다" if st else f"{nm}{ga} 빠지는 중입니다"
    elif m['move'] == 'rebound':
        a = f"{nm}{eun} {st}{md(m['lo'])} 저점에서 되오르는 중입니다"
    else:
        a = f"{nm}{eun} " + ['최고가 근처입니다', '최고가에서 조금 내려와 있습니다', '조정 구간입니다', '하락장입니다'][m['phase']]
    g = {}
    for c in live:                                     # S&P500보다 두 단계 넘게 깊은 지수
        p = c['mkt']['phase']
        if c is not S and p >= 2 and p - m['phase'] >= 2:
            g.setdefault(p, []).append(c)
    if g:
        a += '(' + ', '.join('·'.join(NAMES.get(c['base'], c['base']) for c in g[p]) + EUN.get(g[p][-1]['base'], '은') + ' ' + PHASE[p]
                             for p in sorted(g)) + ')'
    b = None
    v = vix.get('c') if vix else None
    if v is not None:
        lv = 3 if v >= 30 else 2 if v >= 20 else 1 if v >= 15 else 0
        cw = bool(etf and etf.get('warn'))
        wide = (bool(hy and (hy['chg2w'] >= UP_HY or hy['hi1y'] - hy['v'] <= 0.05))
                or bool(not hy and credit and credit['chg2w'] >= UP_BAA))
        if lv >= 2:
            j = '은 아직 ' if m['move'] == 'rebound' else '이 '
            hi = '아주 높' if lv == 3 else '높'
            b = (f"불안(VIX){j}{hi}고 회사 부도 걱정이 급하게 커지고 있습니다" if cw else
                 f"불안(VIX){j}{hi}고 회사 부도 걱정도 커졌습니다" if wide else
                 f"불안(VIX){j}{'아주 높습니다' if lv == 3 else '높은 편입니다'}")
        else:
            lo = '보통이' if lv == 1 else '낮'
            b = (f"불안(VIX)은 {lo}지만 회사 부도 걱정이 급하게 커지고 있습니다" if cw else
                 f"불안(VIX)은 {lo}지만 회사 부도 걱정이 커졌습니다" if wide else
                 f"불안(VIX)은 {lo}고 회사 부도 걱정도 크지 않습니다" if (hy or credit or etf) else
                 f"불안(VIX)은 {'보통입니다' if lv == 1 else '낮은 편입니다'}")
    return a + '.' + (f' {b}.' if b else '')


def live_state(B, n=14):
    """장중 '지금 가격으로 보기'용 — 마지막 확정 종가까지의 지표 상태(2026-11-23 사용자: 장중에 급변하는 날 버튼 하나로 지금 상황을).
       화면이 오늘 봉(지금까지 고가·저가·현재가)만 더해 %K(5)·RSI(14)를 market.indicators와 같은 셈으로 다시 센다"""
    c = [b['c'] for b in B]
    d = [c[i] - c[i-1] for i in range(1, len(c))]
    g = sum(x for x in d[:n] if x > 0) / n; l = sum(-x for x in d[:n] if x < 0) / n
    for i in range(n, len(d)):
        g = (g * (n-1) + max(d[i], 0)) / n; l = (l * (n-1) + max(-d[i], 0)) / n
    r6 = lambda v: round(v, 6)
    return {'d': B[-1]['d'], 'pc': r6(c[-1]), 'g': r6(g), 'l': r6(l),
            'h4': [r6(b['h']) for b in B[-4:]], 'l4': [r6(b['l']) for b in B[-4:]]}


def card(prod, base, bars):
    """지수 하나 — 시장 쪽(mkt)과 진입 신호(dip). 3배 상품(prod) 가격이 빠지거나 하루 늦어도 시장 쪽은 그대로 센다
       (2026-11-24 점검: 전에는 UPRO만 못 받아도 SPY 칸 전체가 '확인 중'이 되고 결론 문장이 나스닥을 '주가'로 말했다).
       그때는 과거 결과를 받은 데까지로 세고 상품 등락(pclose · pchg · 마지막 옐로우닷 뒤 pmv)은 비운다(pstale)"""
    B = bars[base]
    c0 = {'prod': prod, 'base': base}
    if len(B) < 60:
        return {**c0, 'state': 'wait', 'line': '최신 확정 거래일 데이터를 확인 중입니다.'}
    if bad_data(B):
        return {**c0, 'state': 'wait', 'line': '기준자산 가격이 하루 만에 크게 달라졌습니다. 분할·병합 보정이 끝났는지 확인 중입니다.'}
    asof = B[-1]['d']
    P = [b for b in bars.get(prod) or [] if b['d'] <= asof]
    pok = len(P) >= 2 and P[-1]['d'] == asof
    if not pok:
        print(f"{prod}: {asof} 가격이 없음 — 시장 쪽은 그대로 계산하고 상품 등락은 비움")
    I = indicators(B); c = B[-1]['c']
    r = {**c0, 'state': 'ok', 'asof': asof,
         'ind': {'k': round(I['k'][-1], 1), 'd': round(I['d'][-1], 1),
                 'rsi': round(I['rsi'][-1], 1), 'disp': round(I['disp'][-1], 1),
                 'close': round(c, 2), 'pclose': round(P[-1]['c'], 2) if pok else None,
                 'chg': pct(c, B[-2]['c']), 'pchg': pct(P[-1]['c'], P[-2]['c']) if pok else None}}
    if not pok:
        r['pstale'] = True
    r['dip'] = dip_card(base, prod, bars, I)
    r['mkt'] = mkt_state(base, B, I, r['dip']['drop'])
    r['hist'] = history(base, prod, bars, I)
    r['stage'] = stage_of(r)
    r['live'] = live_state(B)
    return r


# ───────────── 시장 참고: VIX · UVIX (판정에 쓰지 않음) ─────────────
def vix_brief(V):
    c = [b['c'] for b in V]; m5 = sma(c, 5)
    return {'c': round(c[-1], 2), 'chg': pct(c[-1], c[-2]), 'm5': round(m5[-1], 2), 'above5': c[-1] >= m5[-1],
            'hi1m': c[-1] >= max(c[-21:]), 'lo1m': c[-1] <= min(c[-21:])}


def market_card(S, V, vxf):
    m5 = sma([b['c'] for b in V], 5)
    return {'spy': round(S[-1]['c'], 2), 'spyChg': pct(S[-1]['c'], S[-2]['c']), 'vix': vix_brief(V), 'fut': vxf,
            'spark': [{'d': V[i]['d'], 'c': round(V[i]['c'], 2), 'm5': round(m5[i], 2)} for i in range(len(V) - 21, len(V))]}


def uvix_brief(U):
    c = [b['c'] for b in U]
    return {'close': round(c[-1], 2), 'chg': pct(c[-1], c[-2]), 'jump': not 0.4 < c[-1] / c[-2] < 3,   # 역병합 보정이 덜 됐을 수 있는 급변
            'spark': [{'d': b['d'], 'c': round(b['c'], 2)} for b in U[-21:]], 'allLow': round(min(c), 2)}


UVIX_DAYS = 60    # UVIX 옐로우닷 뒤 SPY·QQQ·SOXX를 견주는 기간 — 옐로우닷 과거 결과 기간(15·30)과 다른 숫자라 따로 둔다


def uvix_dip(U, bars, days=UVIX_DAYS):
    """UVIX 옐로우닷 — 참고용(사용자 요청, 2026-11). UVIX의 두 지표가 모두 바닥권인 날 = 불안이 급하게 가라앉아
       시장이 아주 조용해진 날. 주식 옐로우닷과 뜻이 반대이고 UVIX는 오래 들고 있으면 녹아내리므로 판정에는 쓰지 않는다.
       ① UVIX를 다음 날 샀다면 옐로우닷 과거 결과와 같은 기간(DIP_DAYS) 안 +10%·+20% — 아무 날 샀을 때와 함께
       ② 그 뒤 60거래일 SPY·QQQ·SOXX(종가 기준 평균 등락 · 오른 비율 · -10% 넘게 빠진 비율) — 같은 기간 아무 날과 함께"""
    if len(U) < 60:
        return None
    I = indicators(U); last = len(U) - 1
    on = is_dip(I, last); run = 0
    while on and run <= last and is_dip(I, last - run):
        run += 1
    li = next((i for i in range(last, 0, -1) if is_dip(I, i)), None)
    starts = [i for i in range(1, len(U)) if is_dip(I, i) and not is_dip(I, i - 1)]
    h1 = h2 = n = 0
    for i in range(len(U) - DIP_DAYS - 1):
        e = U[i + 1]['o']; hi = max(U[j]['h'] for j in range(i + 1, i + DIP_DAYS + 1))
        n += 1; h1 += hi >= e * (1 + TARGET / 100); h2 += hi >= e * (1 + TARGET2 / 100)
    out = {'on': on, 'run': run, 'past': dip_past(U, I, U), 'from': U[0]['d'],
           'any': {'hit': round(h1 / n * 100), 'hit20': round(h2 / n * 100), 'n': n} if n else None,
           'drop': round((U[-1]['c'] / max(b['c'] for b in U) - 1) * 100, 2), 'stocks': []}   # -99.95를 -100으로 반올림하지 않게
    if li is not None:
        out['last'] = {'date': U[li]['d'], 'age': last - li}

    def fwd(P, i):
        c0 = P[i]['c']
        return P[i + days]['c'] / c0 - 1, min(P[j]['l'] for j in range(i + 1, i + days + 1)) / c0 - 1

    def stat(rows):
        return {'n': len(rows), 'ret': round(sum(r for r, _ in rows) / len(rows) * 100, 1),
                'up': round(sum(1 for r, _ in rows if r > 0) / len(rows) * 100),
                'dd10': round(sum(1 for _, d in rows if d <= -0.10) / len(rows) * 100)} if rows else None

    sd = {U[i]['d'] for i in starts}
    for s in ('SPY', 'QQQ', 'SOXX'):
        P = bars.get(s) or []
        ok = [i for i, b in enumerate(P) if b['d'] >= U[0]['d'] and i + days < len(P)]
        a, b_ = stat([fwd(P, i) for i in ok if P[i]['d'] in sd]), stat([fwd(P, i) for i in ok])
        if a and b_:
            out['stocks'].append({'s': s, 'dip': a, 'all': b_})
    return out


# ───────────── 시장 참고: 하이일드 스프레드 (판정에 쓰지 않음) ─────────────
HY_URL = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAMLH0A0HYM2'


def fetch_hy():
    """하이일드 스프레드 — ICE BofA US High Yield 옵션조정 스프레드(%) · FRED BAMLH0A0HYM2 (2026-11-24 사용자: 상황판에도).
       신용이 낮은 회사채 이자가 미국 국채보다 얼마나 높은지. 벌어지면 돈 빌리기가 어려워지고 있다는 뜻이다.
       FRED는 ICE 자료를 최근 3년치만 주고 하루 늦게 올린다. 브라우저 흉내 UA(market.UA)를 막아서 파이썬 기본 UA로 받는다.
       못 받으면 None — 상황판의 다른 칸은 그대로 만든다"""
    try:
        with urllib.request.urlopen(HY_URL, timeout=30) as r:
            text = r.read().decode('utf-8')
    except Exception as e:
        print('하이일드 스프레드를 못 받음:', e)
        return None
    return hy_stats(text)


def fred_rows(text):
    """FRED CSV(날짜,값) → [(날짜, 값)] — 값이 빈 날('.')은 뺀다"""
    rows = []
    for line in text.splitlines()[1:]:
        d, _, v = line.partition(',')
        try:
            rows.append((d, float(v)))
        except ValueError:
            pass
    return rows


def hy_stats(text):
    """FRED CSV(날짜,값) → 지금 값 · 2주(10거래일)·1개월(21거래일) 변화 · 1년 범위 · 받은 기간(약 3년)의 가운데 값·위치 · 최근 3개월 그래프"""
    rows = fred_rows(text)
    if len(rows) < 60:
        return None
    d, v = rows[-1]
    cut = (datetime.date.fromisoformat(d) - datetime.timedelta(days=365)).isoformat()
    yr = [x for dd, x in rows if dd > cut]
    vs = sorted(x for _, x in rows)
    lo, hi = min(rows, key=lambda r: r[1]), max(rows, key=lambda r: r[1])
    return {'v': v, 'date': d, 'chg2w': round(v - rows[-11][1], 2), 'chg1m': round(v - rows[-22][1], 2),
            'lo1y': min(yr), 'hi1y': max(yr), 'from': rows[0][0], 'med': vs[len(vs) // 2],
            'pct': round(sum(x < v for x in vs) / len(vs) * 100),
            'lo': {'v': lo[1], 'd': lo[0]}, 'hi': {'v': hi[1], 'd': hi[0]},
            'spark': [{'d': dd, 'v': x} for dd, x in rows[-63:]]}


# ───────────── 시장 지표: 부도 걱정 (판정에 넣지 않음) — 회사채(BAA) 값 · 빨간 점 '부도 걱정 급증' ─────────────
CREDIT_URL = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAA10Y'
GAP_TH = -1.7         # 빨간 점: 회사채 ETF(LQD)가 국채 ETF(IEF)보다 10거래일 수익이 이만큼(%p)보다 더 뒤처지면
UP_HY, UP_BAA = 0.2, 0.1   # '커지는 중': 2주 변화가 이만큼 넘게. BAA는 하이일드의 절반쯤만 움직여서(2023-12~ 2주 변화 기울기 2.2) 0.1
OLD_DAYS = 10         # 새 값을 못 받으면 지난 상황판 값을 이만큼(달력 날) 이어 쓴다


def fetch_credit():
    """회사채(무디스 BAA) 금리 − 미국 10년 국채 금리(%) · FRED BAA10Y — 보여 주기만 한다(하이일드를 못 받았을 때 '부도 걱정' 줄에 대신).
       FRED는 하루 이틀 늦게 올려서 빨간 점은 이 값이 아니라 credit_etf(그날 종가)로 켠다(2026-11-26). 못 받으면 None"""
    try:
        with urllib.request.urlopen(CREDIT_URL, timeout=30) as r:
            text = r.read().decode('utf-8')
    except Exception as e:
        print('회사채 스프레드를 못 받음:', e)
        return None
    return credit_stats(text)


def credit_stats(text):
    """FRED CSV → 회사채(BAA) 스프레드 지금 값 · 2주(10거래일) 변화"""
    rows = fred_rows(text)
    if len(rows) < 11:
        return None
    d, v = rows[-1]
    return {'v': v, 'date': d, 'chg2w': round(v - rows[-11][1], 2)}


def credit_etf(L, I, th=GAP_TH):
    """부도 걱정 급증(빨간 점) — 회사채 ETF LQD와 국채 ETF IEF(미국 7~10년)의 10거래일 수익 차이(수정종가 · 분배금 포함, %p).
       회사채 값이 국채보다 많이 빠짐 = 회사채 이자가 국채보다 빠르게 오름 = 회사 부도 걱정이 급하게 커짐. 그날 종가로 바로 안다.
       2026-11-26 사용자 결정(예전엔 FRED BAA 2주 +0.2%p — 하루 이틀 늦게 나와 옐로우닷 날에 쓸모가 없었다 · 맨 위 설명).
       th보다 작으면(더 뒤처지면) 켜짐. 반환: gap · lqd · ief(10거래일 수익 %) · date · th · warn · since(켜진 묶음 첫날) 또는 last(마지막 켜진 날)
       · runs · days(2011년부터 켜진 묶음 수 · 날 수). 둘이 함께 있는 날만 센다"""
    x = {b['d']: b.get('a') or b['c'] for b in L}
    y = {b['d']: b.get('a') or b['c'] for b in I}
    ds = sorted(d for d in x if d in y)
    if len(ds) < 11:
        return None
    gap = [None] * 10 + [(x[ds[i]] / x[ds[i - 10]] - y[ds[i]] / y[ds[i - 10]]) * 100 for i in range(10, len(ds))]
    hot = [g is not None and round(g, 6) < th for g in gap]
    out = {'gap': round(gap[-1], 2), 'lqd': round((x[ds[-1]] / x[ds[-11]] - 1) * 100, 2), 'ief': round((y[ds[-1]] / y[ds[-11]] - 1) * 100, 2),
           'date': ds[-1], 'th': th, 'warn': hot[-1]}
    if hot[-1]:
        i = len(ds) - 1
        while i > 0 and hot[i - 1]:
            i -= 1
        out['since'] = ds[i]
    else:
        last = next((i for i in range(len(ds) - 1, -1, -1) if hot[i]), None)
        if last is not None:
            out['last'] = ds[last]
    k = [i for i in range(len(ds)) if hot[i] and ds[i] >= '2011']
    out['days'] = len(k)
    out['runs'] = sum(1 for j, i in enumerate(k) if j == 0 or k[j - 1] != i - 1)
    return out


def keep_old(new, prev, asof, late=0):
    """새 값이 있으면 그대로 — 날짜가 asof보다 late일(달력) 넘게 이르면 old 표시(자료가 멈춤).
       새 값을 못 받았으면 지난 상황판의 값을 old로 이어 쓴다(그 값 날짜가 OLD_DAYS일 안일 때만, 그 뒤로는 None).
       2026-11-26 검토: 못 받은 날 '부도 걱정' 줄과 빨간 점이 아무 말 없이 사라졌다"""
    age = lambda z: (datetime.date.fromisoformat(asof) - datetime.date.fromisoformat(z['date'])).days
    if new:
        if age(new) > late:
            new['old'] = True
        return new
    if prev and prev.get('date') and age(prev) <= OLD_DAYS:
        return {**prev, 'old': True}
    return None


# ───────────── 시장 참고: 월봉 과열 꺾임 (판정에 쓰지 않음) ─────────────
WARN_MONTHS = 12      # 꺾인 뒤 이 개월 안이면 요약 탭 VIX 줄에 적는다


def monthly(B):
    """일봉 → 월봉(그 달 첫 시가 · 고가 · 저가 · 마지막 종가 · 수정종가, 날짜는 그 달 마지막 거래일)"""
    M = []
    for b in B:
        if M and M[-1]['d'][:7] == b['d'][:7]:
            m = M[-1]; m['h'] = max(m['h'], b['h']); m['l'] = min(m['l'], b['l']); m['c'] = b['c']; m['a'] = b.get('a', b['c']); m['d'] = b['d']
        else:
            M.append({'d': b['d'], 'o': b['o'], 'h': b['h'], 'l': b['l'], 'c': b['c'], 'a': b.get('a', b['c'])})
    return M


def month_done(d):
    """그 날이 그 달 마지막 평일이면 월봉이 끝난 것으로 본다(공휴일은 모름)"""
    x = datetime.date.fromisoformat(d) + datetime.timedelta(days=1)
    while x.weekday() >= 5:
        x += datetime.timedelta(days=1)
    return x.month != datetime.date.fromisoformat(d).month


def month_warn(sym, B):
    """월봉 과열 꺾임 — 월봉 %K(5) · CCI(20) · RSI(14)가 모두 과열권(80 · +100 · 70 이상)에 들어갔다가 모두 내려온 달.
       2026-11-24 사용자 요청(블로그가 이번 추세 전환을 맞춘 신호). 과거엔 다음 1년이 평소보다 덜 오르고 더 깊게 빠졌다.
       3·6개월 뒤는 평소만큼 올라 '곧 하락' 신호는 아니고, 옐로우닷 · 옐로우업다운 판단에는 쓰지 않는다(붙이면 수익만 줄었음).
       월봉에서는 CCI(20개월)가 하는 일이 있어 세 지표 그대로 센다. 마지막 달은 그 달이 끝나야 확정"""
    M = monthly(B)
    if len(M) < 30:
        return None
    I = indicators(M); K, C, R = I['k'], I['cci'], I['rsi']
    ev, arm = [], False
    for i in range(len(M)):
        if None in (K[i], C[i], R[i]):
            continue
        if K[i] >= 80 and C[i] >= 100 and R[i] >= 70:
            arm = True
        elif arm and K[i] < 80 and C[i] < 100 and R[i] < 70:
            ev.append(i); arm = False
    last = len(M) - 1; done = month_done(M[-1]['d'])

    def fw(i, h):
        return M[i + h]['a'] / M[i]['a'] - 1 if i + h <= last - (0 if done else 1) else None

    def low(i, h):
        return min(m['l'] for m in M[i + 1:i + h + 1]) / M[i]['c'] - 1 if i + h <= last - (0 if done else 1) else None

    def stat(ix):
        r12 = [x for x in (fw(i, 12) for i in ix) if x is not None]
        r6 = [x for x in (fw(i, 6) for i in ix) if x is not None]
        lo = [x for x in (low(i, 12) for i in ix) if x is not None]
        if not r12:
            return None
        f = lambda v: round(sum(v) / len(v) * 100, 1)
        return {'n': len(r12), 'r12': f(r12), 'r6': f(r6), 'low': f(lo), 'up': round(sum(x > 0 for x in r12) / len(r12) * 100)}

    out = {'sym': sym, 'from': M[0]['d'][:4], 'hot': K[last] is not None and K[last] >= 80 and C[last] >= 100 and R[last] >= 70,
           'past': stat(ev), 'all': stat(range(20, len(M))), 'n': len(ev)}
    if ev:
        i = ev[-1]; a = datetime.date.fromisoformat(M[i]['d']); b = datetime.date.fromisoformat(M[-1]['d'])
        out['last'] = {'m': M[i]['d'][:7], 'ago': (b.year - a.year) * 12 + b.month - a.month, 'open': i == last and not done}
    return out


def summary_row(sym, B):
    """지표 값 칸 한 종목 — 두 지표 · 50일 평균 대비 · 평소 범위 안 위치 · 1년 고점 대비"""
    if len(B) < 60:
        return {'sym': sym, 'na': True}
    I = indicators(B); c = B[-1]['c']
    pos = (c - I['bl'][-1]) / (I['bu'][-1] - I['bl'][-1]) * 100 if I['bu'][-1] != I['bl'][-1] else 50
    bb = ('위쪽 끝 밖' if pos > 100 else '위쪽 끝 근처' if pos >= 80 else '아래쪽 끝 밖' if pos < 0 else
          '아래쪽 끝 근처' if pos <= 20 else '가운데')
    return {'sym': sym, 'close': round(c, 2), 'chg': pct(c, B[-2]['c']), 'k': round(I['k'][-1], 1),
            'd': round(I['d'][-1], 1), 'rsi': round(I['rsi'][-1], 1),
            'disp': round(I['disp'][-1], 1), 'bb': f'{bb} ({pos:.0f}%)',
            'hi1y': pct(c, max(b['c'] for b in B[-252:]))}


def main():
    bars = {}
    for s in SYMS:
        bars[s] = fetch(s)          # 장이 아직 안 끝난 오늘 봉은 빠져 있다
        print(f'{s}: {len(bars[s])}봉' + (f" ~ {bars[s][-1]['d']}" if bars[s] else ''))
        time.sleep(0.4)
    if any(not bars[s] for s in ('SPY', 'QQQ', 'SOXX', '^VIX')):
        print('핵심 자료가 비어 저장하지 않고 중단'); sys.exit(1)
    asof = bars['SPY'][-1]['d']                       # 기준 거래일: 미국 주식 마지막 확정 봉. VIX가 더 앞서 있으면 맞춘다
    for s in SYMS:
        bars[s] = [b for b in bars[s] if b['d'] <= asof]
    for prod, base in PAIRS:                          # 3배 상품의 하루짜리 가격 오류는 빼고 센다 (종목 탭과 같은 규칙)
        bars[prod], bad = drop_glitch(bars[prod], bars[base], 3)
        for x in bad:
            print(f"{prod}: 가격 오류로 뺀 날 {x['d']} ${x['c']} (전날 ${x['prev']} · 다음 날 ${x['next']})")

    fut = fetch_vx(bars['^VIX'][-1]['d'])
    vxf = None
    if fut:
        spot = bars['^VIX'][-1]['c']
        vxf = {**fut, 'back': fut['vx1'] < spot or fut['vx2'] < fut['vx1']}
    mk = market_card(bars['SPY'], bars['^VIX'], vxf)
    cards = []
    for prod, base in PAIRS:
        c = card(prod, base, bars)
        cards.append(c)
        print(f"{base}({prod}): {(c.get('stage') or {}).get('text', c.get('line'))}")
    try:
        with open('desk.json', encoding='utf-8') as f:
            prev = json.load(f)                       # 지난 상황판 — 못 받은 값을 이어 쓸 때
    except (OSError, ValueError):
        prev = {}
    ce = None
    try:
        L, I = ([b for b in fetch(t) if b['d'] <= asof] for t in ('LQD', 'IEF'))
        ce = credit_etf(L, I)
    except Exception as e:
        print('회사채 · 국채 ETF를 못 받음:', e)
    ce = keep_old(ce, prev.get('creditEtf'), asof)              # 그날 종가가 아니면 old
    hy = keep_old(fetch_hy(), prev.get('hy'), asof, late=5)     # FRED는 하루 이틀 늦는 게 보통 — 닷새 넘게 멈추면 old
    cr = keep_old(fetch_credit(), prev.get('credit'), asof, late=5)
    out = {'rule': RULE, 'asof': asof, 'target': TARGET,
           'updated': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='minutes'),
           'cards': cards, 'market': mk, 'headline': headline(cards, mk['vix'], hy, cr, ce),
           'uvix': uvix_brief(bars['UVIX']) if len(bars['UVIX']) > 60 else None,
           'uvixDip': uvix_dip(bars['UVIX'], bars),
           'monthWarn': [w for w in (month_warn(b, bars[b]) for _, b in PAIRS) if w],
           'hy': hy,
           'credit': cr,
           'creditEtf': ce,
           'table': [summary_row(s.replace('^', ''), bars[s]) for s in SYMS]}
    with open('desk.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('desk.json 저장 —', asof, '|', out['headline'])


if __name__ == '__main__':
    main()
