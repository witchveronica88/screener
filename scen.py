"""시나리오 점검판 — scen.json 생성

2026-11-30 사용자: 예상하는 시나리오를 여러 개 두고, 지금이 어느 쪽에 가까운지 한눈에 보고 싶다.
자료는 포트폴리오 채널이 넘긴 '시나리오 점검판 자료'(월가아재 전망 · 사용자가 예상하는 시나리오 · 신호 제안).
시나리오 이름 · 사용자 판단 · 계좌 글은 scenarios.json, 신호 계산은 여기.

- 신호마다 ●(그 시나리오 쪽) · ○(반대 쪽) · –(아직 · 애매)를 정하고, 시나리오마다 ● 수를 센다.
- 한 달 전(30일 전 · 그때 이미 나와 있던 자료만 — 물가 · 고용 · 성장은 발표가 늦어서 관측일 + 늦음으로 가림)도 같은 셈으로 견준다.
- 지금 시장 상태(성장 기대 · 물가 압력 · 경기 둔화 · 시장에 돈이 마름)는 한 달 새 주식 · 반도체 · 금 · 구리 · 10년 금리의 방향으로 고른다.
- 판단을 돕는 화면이지 사고팔라는 신호가 아니다. 옐로우닷 · 옐로우업다운 계산과 상관없다.
- prices.py · desk.py를 불러오지 않는다(market.fetch만). FRED는 브라우저 흉내 UA를 막아서 파이썬 기본 UA로 받는다.
  하나를 못 받아도 그 신호만 '자료 없음'으로 두고 나머지는 만든다."""
import json, time, datetime, urllib.request
from market import fetch

FRED = {   # 기호: (이름, 관측일 뒤 발표까지 늦음 · 일)
    'PCEPILFE': ('근원 PCE 물가', 58), 'CPILFESL': ('근원 CPI', 45), 'T10YIE': ('10년 기대 인플레', 1),
    'DGS10': ('10년 금리', 1), 'DGS30': ('30년 금리', 1), 'DFII10': ('10년 실질금리', 1),
    'THREEFYTP10': ('기간 프리미엄', 7), 'T10Y3M': ('10년−3개월 금리차', 1),
    'SAHMREALTIME': ('삼 법칙', 38), 'UNRATE': ('실업률', 38), 'ICSA': ('실업수당 청구', 6),
    'OPHNFB': ('노동생산성', 130), 'A191RL1Q225SBEA': ('실질 GDP', 120), 'BAMLH0A0HYM2': ('하이일드 스프레드', 1)}
YAHOO = {'^GSPC': 'S&P500', '^SOX': '반도체(SOX)', 'GC=F': '금', 'HG=F': '구리', 'CL=F': 'WTI 유가',
         'DX-Y.NYB': '달러지수', 'KRW=X': '원달러', '^VIX': 'VIX', 'LQD': 'LQD', 'IEF': 'IEF'}
GAP_TH = -1.7            # 상황판 빨간 점(부도 걱정 급증)과 같은 문턱 — LQD가 IEF보다 2주 수익이 1.7%p 넘게 뒤처짐
MONTH = 30


def D(s):
    return datetime.date.fromisoformat(s)


def fred(sym):
    url = f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sym}'
    for k in range(2):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                text = r.read().decode('utf-8')
            out = []
            for line in text.splitlines()[1:]:
                d, _, v = line.partition(',')
                try:
                    out.append((d, float(v)))
                except ValueError:
                    pass
            return out
        except Exception as e:
            print(f'{sym} 못 받음:', e); time.sleep(2)
    return []


def yahoo(sym, adj=False):
    return [(b['d'], (b.get('a') or b['c']) if adj else b['c']) for b in fetch(sym) if b.get('c')]


def upto(s, asof, lag=0):
    """asof 날 이미 나와 있던 값만 — 관측일 + 늦음 ≤ asof"""
    cut = (D(asof) - datetime.timedelta(days=lag)).isoformat()
    return [x for x in s if x[0] <= cut]


def before(s, days):
    """마지막 값에서 days일 전(그날이나 그 앞의 마지막 값)"""
    if not s:
        return None
    c = (D(s[-1][0]) - datetime.timedelta(days=days)).isoformat()
    r = [x for x in s if x[0] <= c]
    return r[-1] if r else None


def chg(s, days, pct=True):
    a = before(s, days)
    if not s or not a or (pct and not a[1]):
        return None
    return (s[-1][1] / a[1] - 1) * 100 if pct else s[-1][1] - a[1]


def yoy(s, k, back=0):
    """전년비 % — 월 자료 k=12, 분기 k=4. back: 몇 칸 앞의 전년비"""
    i = len(s) - 1 - back
    if i - k < 0:
        return None
    return (s[i][1] / s[i - k][1] - 1) * 100


def ym(d):
    return f'{int(d[5:7])}월'


def qq(d):
    return f"{(int(d[5:7]) - 1) // 3 + 1}분기"


def md(d):
    return f'{int(d[5:7])}/{int(d[8:10])}'


def sg(v, n=1, u='%'):
    return '—' if v is None else f"{'+' if v > 0 else ''}{v:.{n}f}{u}"


def tri(v, up, dn):
    """v ≥ up → 1, v ≤ dn → −1, 그 사이 0 (v가 없으면 None)"""
    if v is None:
        return None
    return 1 if v >= up else -1 if v <= dn else 0


def S(name, st, val, date=None):
    return {'name': name, 'st': st if st is not None else 0, 'na': st is None, 'val': val, 'date': date}


def signals(X, asof, lagged):
    """시나리오 ①~⑤의 신호. X: 기호 → [(날짜, 값)], lagged: 한 달 전처럼 발표 늦음을 넣어 가릴 때"""
    g = {k: upto(v, asof, FRED[k][1] if lagged and k in FRED else 0) for k, v in X.items()}
    def lastd(k):
        return g[k][-1][0] if g.get(k) else None
    pce = g['PCEPILFE']; pce_now, pce_3 = yoy(pce, 12), yoy(pce, 12, 3)
    pce_d = None if pce_now is None or pce_3 is None else pce_now - pce_3
    pce_txt = f"근원 PCE 전년비 {pce_now:.2f}% ({ym(lastd('PCEPILFE'))}) · 3개월 전 {pce_3:.2f}%" if pce_d is not None else '자료 없음'
    t10, t10_3 = g['DGS10'], chg(g['DGS10'], 91, False)
    gold3, cop3, sox3 = chg(g['GC=F'], 91), chg(g['HG=F'], 91), chg(g['^SOX'], 91)
    dxy3, dxy1 = chg(g['DX-Y.NYB'], 91), chg(g['DX-Y.NYB'], MONTH)
    hy = g['BAMLH0A0HYM2']
    def high_dd(k):
        s = g[k]
        return None if not s else (s[-1][1] / max(v for _, v in s) - 1) * 100
    spx_dd, sox_dd = high_dd('^GSPC'), high_dd('^SOX')
    def both(a, b, up, dn):
        if a is None or b is None:
            return None
        return 1 if a >= up and b >= up else -1 if a <= dn and b <= dn else 0
    out = {}
    # ① AI 투자로 물가가 오른다
    bei3 = chg(g['T10YIE'], 91, False)
    out['1'] = [
        S('근원 물가가 3개월 전보다 오름', tri(pce_d, 0.1, -0.1), pce_txt),
        S('기대 인플레(10년) 상승', tri(bei3, 0.1, -0.1), f"{g['T10YIE'][-1][1]:.2f}% · 3개월 {sg(bei3, 2, '%p')}" if bei3 is not None else '자료 없음', lastd('T10YIE')),
        S('10년 금리 상승', tri(t10_3, 0.15, -0.15), f"{t10[-1][1]:.2f}% · 3개월 {sg(t10_3, 2, '%p')}" if t10_3 is not None else '자료 없음', lastd('DGS10')),
        S('금 · 구리가 함께 오름', both(gold3, cop3, 0, 0), f'3개월 금 {sg(gold3)} · 구리 {sg(cop3)}' if gold3 is not None and cop3 is not None else '자료 없음', lastd('GC=F')),
        S('반도체 강세(AI 투자가 이어짐)', tri(sox3, 5, -5), f'반도체(SOX) 3개월 {sg(sox3)}' if sox3 is not None else '자료 없음', lastd('^SOX'))]
    # ② AI가 생산성을 끌어올린다
    op = g['OPHNFB']; op_now, op_1 = yoy(op, 4), yoy(op, 4, 1)
    sahm = g['SAHMREALTIME'][-1][1] if g['SAHMREALTIME'] else None
    hy3y = [v for d, v in hy if hy and D(d) >= D(hy[-1][0]) - datetime.timedelta(days=3 * 365)]
    hyq = None
    if hy3y:
        srt = sorted(hy3y); lo, hi = srt[len(srt) // 4], srt[len(srt) * 3 // 4]
        v = hy[-1][1]; hyq = (1 if v <= lo else -1 if v >= hi else 0, lo, hi)
    near = None if spx_dd is None or sox_dd is None else (1 if spx_dd > -5 and sox_dd > -5 else -1 if min(spx_dd, sox_dd) <= -15 else 0)
    out['2'] = [
        S('노동생산성 전년비 2.5% 넘게 이어짐', None if op_now is None or op_1 is None else 1 if op_now >= 2.5 and op_1 >= 2.5 else -1 if op_now < 2.0 else 0,
          f"전년비 {op_now:.2f}% ({qq(lastd('OPHNFB'))}) · 그 앞 분기 {op_1:.2f}%" if op_now is not None and op_1 is not None else '자료 없음'),
        S('근원 물가가 내려감', tri(None if pce_d is None else -pce_d, 0.1, -0.1), pce_txt),
        S('실업률 안정(삼 법칙 0.3 아래)', None if sahm is None else 1 if sahm < 0.3 else -1 if sahm >= 0.5 else 0,
          f"삼 법칙 {sahm:.2f} ({ym(lastd('SAHMREALTIME'))})" if sahm is not None else '자료 없음'),
        S('S&P500 · 반도체가 고점 근처(−5% 안)', near, f'고점 대비 S&P500 {sg(spx_dd)} · 반도체 {sg(sox_dd)}' if near is not None else '자료 없음', lastd('^GSPC')),
        S('신용 스프레드가 좁음', None if hyq is None else hyq[0],
          f'하이일드 스프레드 {hy[-1][1]:.2f}% · 3년 아래 1/4 {hyq[1]:.2f}% · 위 1/4 {hyq[2]:.2f}%' if hyq else '자료 없음', lastd('BAMLH0A0HYM2'))]
    # ③ 나랏빚 한계로 돈 가치가 떨어진다
    t30 = g['DGS30'][-1][1] if g['DGS30'] else None
    tp1y = chg(g['THREEFYTP10'], 365, False)
    split = None
    if t10_3 is not None and dxy3 is not None:
        split = 1 if t10_3 >= 0.15 and dxy3 <= -2 else -1 if t10_3 >= 0.15 and dxy3 >= 2 else 0
    out['3'] = [
        S('30년 금리 5% 넘음', tri(t30, 5.0, 4.5), f'{t30:.2f}%' if t30 is not None else '자료 없음', lastd('DGS30')),
        S('기간 프리미엄 상승(1년)', tri(tp1y, 0.2, -0.2), f"{g['THREEFYTP10'][-1][1]:.2f}%p · 1년 {sg(tp1y, 2, '%p')}" if tp1y is not None else '자료 없음', lastd('THREEFYTP10')),
        S('금리가 오르는데 달러가 약해짐', split, f"3개월 10년 금리 {sg(t10_3, 2, '%p')} · 달러지수 {sg(dxy3)}" if split is not None else '자료 없음', lastd('DX-Y.NYB')),
        S('금이 크게 오름(3개월 +10%)', tri(gold3, 10, -5), f'금 3개월 {sg(gold3)}' if gold3 is not None else '자료 없음', lastd('GC=F'))]
    # ④ 2028년까지 나쁜 장(둔화)
    ic = g['ICSA']
    ic4 = [v for _, v in ic[-4:]]; ic4o = [v for _, v in ic[-17:-13]] if len(ic) >= 17 else []
    icc = (sum(ic4) / 4 / (sum(ic4o) / 4) - 1) * 100 if len(ic4) == 4 and len(ic4o) == 4 else None
    hy3 = chg(hy, 91, False)
    spx_ddv = spx_dd
    out['4'] = [
        S('실업률 상승(삼 법칙 0.5 이상)', None if sahm is None else 1 if sahm >= 0.5 else -1 if sahm < 0.3 else 0,
          f"삼 법칙 {sahm:.2f} ({ym(lastd('SAHMREALTIME'))})" if sahm is not None else '자료 없음'),
        S('실업수당 청구 증가(4주 평균 3개월 +10%)', tri(icc, 10, 0), f'4주 평균 {sum(ic4) / 4 / 1e4:.1f}만 · 3개월 전보다 {sg(icc)}' if icc is not None else '자료 없음', lastd('ICSA')),
        S('하이일드 스프레드 확대(3개월 +0.5%p)', tri(hy3, 0.5, -0.25), f"{hy[-1][1]:.2f}% · 3개월 {sg(hy3, 2, '%p')}" if hy3 is not None else '자료 없음', lastd('BAMLH0A0HYM2')),
        S('구리 약세', tri(None if cop3 is None else -cop3, 5, -5), f'구리 3개월 {sg(cop3)}' if cop3 is not None else '자료 없음', lastd('HG=F')),
        S('금리 하락', tri(None if t10_3 is None else -t10_3, 0.15, -0.15), f"10년 금리 3개월 {sg(t10_3, 2, '%p')}" if t10_3 is not None else '자료 없음', lastd('DGS10')),
        S('달러 강세', tri(dxy3, 2, -2), f'달러지수 3개월 {sg(dxy3)}' if dxy3 is not None else '자료 없음', lastd('DX-Y.NYB')),
        S('S&P500 최고점 대비 −10% 넘게', tri(None if spx_ddv is None else -spx_ddv, 10, 5), f'최고점 대비 {sg(spx_ddv)}' if spx_ddv is not None else '자료 없음', lastd('^GSPC'))]
    # ⑤ 시장에 돈이 마른다(짧은 충격)
    s1, g1, c1 = chg(g['^GSPC'], MONTH), chg(g['GC=F'], MONTH), chg(g['HG=F'], MONTH)
    alldown = None if None in (s1, g1, c1) else 1 if max(s1, g1, c1) <= -2 else -1 if min(s1, g1, c1) >= 0 else 0
    vix = g['^VIX'][-1][1] if g['^VIX'] else None
    hy2 = chg(hy, 14, False)
    lq, ie = g['LQD'], g['IEF']
    gap = None
    if len(lq) > 11 and len(ie) > 11:
        gap = (lq[-1][1] / lq[-11][1] - ie[-1][1] / ie[-11][1]) * 100
    out['5'] = [
        S('한 달 새 주식 · 금 · 구리가 함께 빠짐', alldown, f'한 달 S&P500 {sg(s1)} · 금 {sg(g1)} · 구리 {sg(c1)}' if alldown is not None else '자료 없음', lastd('^GSPC')),
        S('VIX 30 넘음', tri(vix, 30, 20), f'VIX {vix:.2f}' if vix is not None else '자료 없음', lastd('^VIX')),
        S('하이일드 스프레드 2주 +0.1%p 넘게', None if hy2 is None else 1 if hy2 > 0.1 else -1 if hy2 < -0.1 else 0, f"2주 {sg(hy2, 2, '%p')}" if hy2 is not None else '자료 없음', lastd('BAMLH0A0HYM2')),
        S('부도 걱정 급증(상황판 빨간 점)', None if gap is None else 1 if gap < GAP_TH else 0 if gap < -1.0 else -1,
          f"회사채 ETF가 국채 ETF보다 2주 {abs(gap):.1f}%p {'뒤처짐' if gap < 0 else '앞섬'} · 켜지는 기준 1.7%p" if gap is not None else '자료 없음', lastd('LQD')),
        S('달러 강세(한 달 +1%)', tri(dxy1, 1, -1), f'달러지수 한 달 {sg(dxy1)}' if dxy1 is not None else '자료 없음', lastd('DX-Y.NYB'))]
    return out


def state(X, asof):
    """지금 시장 상태 — 한 달 새 방향(값 ±1% · 10년 금리 ±0.1%p 안은 '그대로')"""
    g = {k: upto(v, asof) for k, v in X.items()}
    s1, x1, g1, c1 = (chg(g[k], MONTH) for k in ('^GSPC', '^SOX', 'GC=F', 'HG=F'))
    t1 = chg(g['DGS10'], MONTH, False)
    if None in (s1, x1, g1, c1, t1):
        return None
    up, dn = (lambda v: v >= 1), (lambda v: v <= -1)
    rup, rdn, rflat = (lambda v: v >= 0.1), (lambda v: v <= -0.1), (lambda v: abs(v) < 0.1)
    rule = {'growth': [('반도체 강세', up(x1)), ('구리 강세', up(c1)), ('금리 안정', rflat(t1))],
            'infl': [('금 상승', up(g1)), ('구리 상승', up(c1)), ('장기금리 상승', rup(t1))],
            'slow': [('금 강세', up(g1)), ('구리 약세', dn(c1)), ('금리 하락', rdn(t1))],
            'dry': [('주식 하락', dn(s1)), ('금 하락', dn(g1)), ('구리 하락', dn(c1))]}
    score = {k: sum(1 for _, ok in v if ok) for k, v in rule.items()}
    best = max(score.values())
    top = [k for k in rule if score[k] == best] if best >= 2 else []
    return {'asof': g['^GSPC'][-1][0], 'top': top, 'score': score,
            'parts': {k: [[n, ok] for n, ok in v] for k, v in rule.items()},
            'moves': {'주식': round(s1, 1), '반도체': round(x1, 1), '금': round(g1, 1), '구리': round(c1, 1), '10년 금리': round(t1, 2)}}


def numbers(X):
    """지금 숫자 표 — 지금 · 3개월 전 · 1년 전"""
    rows = []
    def add(name, k, fmt, kind='lvl'):
        s = X.get(k) or []
        if not s:
            return
        a3, a12 = before(s, 91), before(s, 365)
        if kind == 'yoy12':
            now, p3, p12 = yoy(s, 12), yoy(s, 12, 3), yoy(s, 12, 12)
            date = ym(s[-1][0])
        elif kind == 'yoy4':
            now, p3, p12 = yoy(s, 4), yoy(s, 4, 1), yoy(s, 4, 4)
            date = qq(s[-1][0])
        else:
            now, p3, p12 = s[-1][1], a3[1] if a3 else None, a12[1] if a12 else None
            date = md(s[-1][0]) if kind == 'lvl' else ym(s[-1][0]) if kind == 'm' else qq(s[-1][0])
        f = lambda v: '—' if v is None else fmt(v)
        rows.append({'name': name, 'now': f(now), 'p3': f(p3), 'p12': f(p12), 'date': date})
    add('S&P500', '^GSPC', lambda v: f'{v:,.0f}'); add('반도체(SOX)', '^SOX', lambda v: f'{v:,.0f}')
    add('금 ($/oz)', 'GC=F', lambda v: f'{v:,.0f}'); add('구리 ($/lb)', 'HG=F', lambda v: f'{v:.2f}')
    add('WTI 유가 ($)', 'CL=F', lambda v: f'{v:.1f}'); add('달러지수', 'DX-Y.NYB', lambda v: f'{v:.1f}')
    add('원달러', 'KRW=X', lambda v: f'{v:,.1f}'); add('VIX', '^VIX', lambda v: f'{v:.1f}')
    add('하이일드 스프레드', 'BAMLH0A0HYM2', lambda v: f'{v:.2f}%'); add('10년 금리', 'DGS10', lambda v: f'{v:.2f}%')
    add('30년 금리', 'DGS30', lambda v: f'{v:.2f}%'); add('10년 실질금리', 'DFII10', lambda v: f'{v:.2f}%')
    add('10년 기대 인플레', 'T10YIE', lambda v: f'{v:.2f}%'); add('기간 프리미엄', 'THREEFYTP10', lambda v: f'{v:.2f}%p')
    add('10년−3개월 금리차', 'T10Y3M', lambda v: f'{v:+.2f}%p')
    add('근원 PCE 전년비', 'PCEPILFE', lambda v: f'{v:.2f}%', 'yoy12'); add('근원 CPI 전년비', 'CPILFESL', lambda v: f'{v:.2f}%', 'yoy12')
    add('실업률', 'UNRATE', lambda v: f'{v:.1f}%', 'm'); add('삼 법칙', 'SAHMREALTIME', lambda v: f'{v:.2f}', 'm')
    add('실업수당 청구(주)', 'ICSA', lambda v: f'{v / 1e4:.1f}만')
    add('실질 GDP(연율)', 'A191RL1Q225SBEA', lambda v: f'{v:+.1f}%', 'q'); add('노동생산성 전년비', 'OPHNFB', lambda v: f'{v:.2f}%', 'yoy4')
    return rows


def build(X):
    asof = max(v[-1][0] for k, v in X.items() if k in ('^GSPC',) and v)
    ago = (D(asof) - datetime.timedelta(days=MONTH)).isoformat()
    now, then = signals(X, asof, False), signals(X, ago, True)
    sc = []
    for k in ('1', '2', '3', '4', '5'):
        n = sum(1 for s in now[k] if s['st'] == 1)
        m = sum(1 for s in then[k] if s['st'] == 1)
        sc.append({'id': k, 'sig': now[k], 'n': n, 'of': len(now[k]), 'ago': m})
    return {'asof': asof, 'ago': ago, 'state': state(X, asof), 'stateAgo': state(X, ago), 'scen': sc, 'nums': numbers(X)}


def main():
    X = {}
    for k in FRED:
        X[k] = fred(k); print(f'{k}: {len(X[k])}개' + (f' ~ {X[k][-1][0]}' if X[k] else '')); time.sleep(0.3)
    for k in YAHOO:
        X[k] = yahoo(k, adj=k in ('LQD', 'IEF')); print(f'{k}: {len(X[k])}개' + (f' ~ {X[k][-1][0]}' if X[k] else '')); time.sleep(0.3)
    if not X['^GSPC']:
        print('S&P500을 못 받아 저장하지 않고 끝'); return
    out = build(X)
    out['updated'] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    with open('scen.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    st = out['state']
    print('scen.json 저장 —', out['asof'], '| 지금 상태', st and st['top'], '|', ' · '.join(f"{s['id']} {s['n']}/{s['of']}(한 달 전 {s['ago']})" for s in out['scen']))


if __name__ == '__main__':
    main()
