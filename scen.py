"""시나리오 점검판 — scen.json 생성

2026-11-30 사용자: 예상하는 시나리오를 여러 개 두고, 지금이 어느 쪽에 가까운지 한눈에 보고 싶다.
자료는 포트폴리오 채널이 넘긴 '시나리오 점검판 자료'(월가아재 전망 · 사용자가 예상하는 시나리오 · 신호 제안).
시나리오 이름 · 사용자 판단 · 계좌 글은 scenarios.json, 신호 계산은 여기.

- 신호마다 ●(그 시나리오 쪽) · ○(반대 쪽) · –(아직 · 애매)를 정하고, 시나리오마다 ● 수를 센다.
- 지난달 말(그때 이미 나와 있던 자료만 — 물가 · 고용 · 성장은 발표가 늦어서 관측일 + 늦음으로 가림)도 같은 셈으로 견준다.
- 지금 시장 상태(성장 기대 · 물가 압력 · 경기 둔화 · 시장에 돈이 마름)는 한 달 새 주식 · 반도체 · 금 · 구리 · 10년 금리의 방향으로 고른다.
- 지난 1년(2026-11-30 사용자: 시간 흐름으로 보기): 달마다 마지막 거래일의 지도를 같은 셈으로 다시 만든다(hist · 그때 이미 나와 있던 자료만).
  그 달의 '한 달 전'은 그 앞 달 말이다. 신호마다 ●가 되는 기준(NEED)을 같이 넣어 화면의 갈림길('이게 바뀌면 더 가까워집니다')에 쓴다.
- 앞으로 — 선거 달력(2026-11-30 사용자: 월가아재가 내년 · 2028년 대선 전 시장이 안 좋을 거라 했다, 선거로 앞으로 언제쯤 사는 게 좋을지):
  미국 대통령 임기 4년(대선 해 = 4년 차)마다 S&P500(가격 · 1950~) · 임기 몇 번째 달 말에 사면 12개월 뒤 · 선거날 뒤 1년 · 두 번째 임기만 따로,
  한국 선거(대통령 · 국회의원 · 지방) 앞뒤 주가(OECD 한국 주가지수 · 달). 해를 섞는 시험으로 우연인지도 본다(cycle).
- 판단을 돕는 화면이지 사고팔라는 신호가 아니다. 옐로우닷 · 옐로우업다운 계산과 상관없다.
- prices.py · desk.py를 불러오지 않는다(market.fetch만). FRED는 브라우저 흉내 UA를 막아서 파이썬 기본 UA로 받는다.
  하나를 못 받아도 그 신호만 '자료 없음'으로 두고 나머지는 만든다."""
import json, time, datetime, urllib.request, urllib.parse, bisect, random, statistics
from market import fetch, UA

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


# 신호마다 ●(그 시나리오 쪽)가 되는 기준 — 화면의 가지 '이게 바뀌면 더 가까워집니다'에 그대로 보인다.
# 아래 signals()의 문턱을 바꾸면 여기도 같이 고친다(tests.py Scen이 이름마다 있는지 본다)
NEED = {
    '근원 물가가 3개월 전보다 오름': '근원 PCE 전년비가 3개월 전보다 0.1%p 이상 높아짐',
    '기대 인플레(10년) 상승': '10년 기대 인플레가 3개월 새 0.1%p 이상 오름',
    '10년 금리 상승': '10년 금리가 3개월 새 0.15%p 이상 오름',
    '금 · 구리가 함께 오름': '3개월 새 금 · 구리가 둘 다 오름',
    '반도체 강세(AI 투자가 이어짐)': '반도체(SOX)가 3개월 새 5% 이상 오름',
    '노동생산성 전년비 2.5% 넘게 이어짐': '노동생산성 전년비가 두 분기 연속 2.5% 이상',
    '근원 물가가 내려감': '근원 PCE 전년비가 3개월 전보다 0.1%p 이상 낮아짐',
    '실업률 안정(삼 법칙 0.3 아래)': '삼 법칙이 0.3 아래',
    'S&P500 · 반도체가 고점 근처(−5% 안)': 'S&P500 · 반도체 둘 다 고점 대비 −5% 안',
    '신용 스프레드가 좁음': '하이일드 스프레드가 3년 중 낮은 쪽 1/4 안',
    '30년 금리 5% 넘음': '30년 금리가 5% 이상',
    '기간 프리미엄 상승(1년)': '기간 프리미엄이 1년 새 0.2%p 이상 오름',
    '금리가 오르는데 달러가 약해짐': '3개월 새 10년 금리가 0.15%p 이상 오르는데 달러지수는 2% 이상 내림',
    '금이 크게 오름(3개월 +10%)': '금이 3개월 새 10% 이상 오름',
    '실업률 상승(삼 법칙 0.5 이상)': '삼 법칙이 0.5 이상',
    '실업수당 청구 증가(4주 평균 3개월 +10%)': '실업수당 청구 4주 평균이 3개월 전보다 10% 이상 많음',
    '하이일드 스프레드 확대(3개월 +0.5%p)': '하이일드 스프레드가 3개월 새 0.5%p 이상 벌어짐',
    '구리 약세': '구리가 3개월 새 5% 이상 내림',
    '금리 하락': '10년 금리가 3개월 새 0.15%p 이상 내림',
    '달러 강세': '달러지수가 3개월 새 2% 이상 오름',
    'S&P500 최고점 대비 −10% 넘게': 'S&P500이 최고점보다 10% 이상 낮음',
    '한 달 새 주식 · 금 · 구리가 함께 빠짐': '한 달 새 S&P500 · 금 · 구리가 모두 2% 이상 내림',
    'VIX 30 넘음': 'VIX가 30 이상',
    '하이일드 스프레드 2주 +0.1%p 넘게': '하이일드 스프레드가 2주 새 0.1%p 넘게 벌어짐',
    '부도 걱정 급증(상황판 빨간 점)': '회사채 ETF(LQD)가 국채 ETF(IEF)보다 2주 수익이 1.7%p 넘게 뒤처짐',
    '달러 강세(한 달 +1%)': '달러지수가 한 달 새 1% 이상 오름'}
# 신호마다 뜻 — 이 신호가 그 시나리오 쪽(●)이면 무슨 뜻인지, 처음 보는 사람도 알게 한 문장으로(화면 가지의 '뜻')
MEAN = {
    '근원 물가가 3개월 전보다 오름': '음식 · 에너지를 뺀 물가가 다시 빨라진다는 뜻입니다. 물가가 오르면 금리를 내리기 어렵습니다.',
    '기대 인플레(10년) 상승': '채권 시장이 앞으로 10년 물가를 더 높게 보기 시작했다는 뜻입니다.',
    '10년 금리 상승': '돈 빌리는 값이 오른다는 뜻입니다. 물가 걱정이 클 때 오르고, 기술주에 부담이 됩니다.',
    '금 · 구리가 함께 오름': '실물 자산으로 돈이 몰린다는 뜻입니다. 물가가 오를 때 흔한 모습입니다.',
    '반도체 강세(AI 투자가 이어짐)': 'AI 설비 투자가 계속된다는 뜻입니다. 이 돈이 물가를 밀어 올리는 출발점입니다.',
    '노동생산성 전년비 2.5% 넘게 이어짐': '일하는 시간당 만드는 양이 빠르게 는다는 뜻입니다. AI가 실제로 일을 덜어 준다는 증거가 됩니다.',
    '근원 물가가 내려감': '같은 돈으로 더 많이 만들 수 있게 되면 물가가 내려갑니다.',
    '실업률 안정(삼 법칙 0.3 아래)': '생산성이 올라도 해고가 늘지 않는다는 뜻입니다. 좋은 쪽의 생산성 향상입니다.',
    'S&P500 · 반도체가 고점 근처(−5% 안)': '시장이 좋은 미래를 믿고 있다는 뜻입니다.',
    '신용 스프레드가 좁음': '돈을 빌려준 사람들이 회사 부도를 거의 걱정하지 않는다는 뜻입니다.',
    '30년 금리 5% 넘음': '정부가 오래 빌리는 돈의 이자가 크게 올랐다는 뜻입니다. 나랏빚 걱정이 클 때 오릅니다.',
    '기간 프리미엄 상승(1년)': '오래 빌려주는 사람들이 위험하다며 이자를 더 달라고 한다는 뜻입니다.',
    '금리가 오르는데 달러가 약해짐': '보통은 금리가 오르면 달러도 강해지는데, 반대라면 미국 돈 자체를 덜 믿는다는 뜻입니다.',
    '금이 크게 오름(3개월 +10%)': '돈 가치가 떨어질까 걱정해 금으로 피한다는 뜻입니다.',
    '실업률 상승(삼 법칙 0.5 이상)': '실업률이 1년 새 가장 낮을 때보다 0.5%p 넘게 올랐다는 뜻입니다. 과거에 이 선을 넘으면 경기침체인 때가 많았습니다.',
    '실업수당 청구 증가(4주 평균 3개월 +10%)': '일자리를 잃는 사람이 늘고 있다는 뜻입니다.',
    '하이일드 스프레드 확대(3개월 +0.5%p)': '회사 부도 걱정이 커져 돈 빌리기가 어려워진다는 뜻입니다.',
    '구리 약세': '공장 · 건설에 쓰는 구리를 덜 산다는 뜻입니다. 경기가 식을 때 먼저 빠집니다.',
    '금리 하락': '경기가 나빠질 걸 걱정해 안전한 국채로 돈이 몰린다는 뜻입니다.',
    '달러 강세': '불안할 때 달러로 돈이 몰린다는 뜻입니다.',
    'S&P500 최고점 대비 −10% 넘게': '주식이 흔히 말하는 조정 이상으로 빠졌다는 뜻입니다.',
    '한 달 새 주식 · 금 · 구리가 함께 빠짐': '가리지 않고 판다는 뜻입니다. 큰 충격이 오거나 현금이 급할 때 나타나곤 합니다.',
    'VIX 30 넘음': '시장이 크게 겁먹었다는 뜻입니다(평소는 20 아래).',
    '하이일드 스프레드 2주 +0.1%p 넘게': '짧은 사이에 회사 부도 걱정이 커진다는 뜻입니다.',
    '부도 걱정 급증(상황판 빨간 점)': '회사채가 국채보다 크게 빠졌다는 뜻입니다. 상황판의 빨간 점과 같은 경고입니다.',
    '달러 강세(한 달 +1%)': '불안해서 달러를 찾는 사람이 늘었다는 뜻입니다.'}
# 다른 시나리오와 가르는 신호 — ①과 ③은 둘 다 금리가 오르지만 ①은 보통 달러도 강해지고, ③은 달러가 약해진다
FORK = {'금리가 오르는데 달러가 약해짐': '①과 가르는 신호'}


def S(name, st, val, date=None):
    out = {'name': name, 'st': st if st is not None else 0, 'na': st is None, 'val': val, 'date': date, 'need': NEED.get(name), 'mean': MEAN.get(name)}
    if name in FORK:
        out['fork'] = FORK[name]
    return out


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


def state(X, asof, lagged=False):
    """지금 시장 상태 — 한 달 새 방향(값 ±1% · 10년 금리 ±0.1%p 안은 '그대로'). lagged: 지난 날처럼 발표 늦음을 넣어 가릴 때"""
    g = {k: upto(X[k], asof, FRED[k][1] if lagged and k in FRED else 0) for k in ('^GSPC', '^SOX', 'GC=F', 'HG=F', 'DGS10') if k in X}
    if len(g) < 5:
        return None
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
    DESC = {'S&P500': '미국 큰 회사 500개 주가', '반도체(SOX)': '미국 반도체 회사 주가 — AI 투자 분위기', '금 ($/oz)': '불안 · 물가 걱정 때 강함',
            '구리 ($/lb)': '공장 · 건설에 쓰여 경기가 좋을 때 강함', 'WTI 유가 ($)': '미국 원유 값', '달러지수': '다른 큰 나라 돈과 견준 달러 값',
            '원달러': '1달러에 몇 원', 'VIX': '시장 불안 지수 — 20 넘으면 높은 편', '하이일드 스프레드': '신용 낮은 회사가 정부보다 더 내는 이자 — 클수록 부도 걱정',
            '10년 금리': '미국 정부가 10년 빌릴 때 이자', '30년 금리': '30년 빌릴 때 이자 — 나랏빚 걱정에 민감',
            '10년 실질금리': '10년 금리에서 기대 물가를 뺀 것 — 실제로 느끼는 이자 부담', '10년 기대 인플레': '채권 시장이 보는 앞으로 10년 물가',
            '기간 프리미엄': '오래 빌려줄 때 더 받는 이자 — 나랏빚 · 물가를 못 믿을수록 큼', '10년−3개월 금리차': '긴 금리 − 짧은 금리, 마이너스면 경기침체 경고로 봄',
            '근원 PCE 전년비': '연준이 보는 물가(음식 · 에너지 뺌) — 목표 2%', '근원 CPI 전년비': '소비자 물가(음식 · 에너지 뺌)',
            '실업률': '일하고 싶은데 일자리가 없는 사람 비율', '삼 법칙': '실업률이 1년 새 가장 낮을 때보다 얼마나 올랐나 — 0.5 넘으면 침체 경고',
            '실업수당 청구(주)': '한 주 동안 새로 실업수당을 신청한 사람 수', '실질 GDP(연율)': '물가를 뺀 경제 성장률(1년으로 환산)',
            '노동생산성 전년비': '일하는 시간당 만드는 양이 1년 새 늘어난 정도'}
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
        rows.append({'name': name, 'now': f(now), 'p3': f(p3), 'p12': f(p12), 'date': date, 'desc': DESC.get(name, '')})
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


# ───────────── 정치 사이클 — 앞으로 선거 달력 ─────────────
CY_FROM = 1950                                   # 흔히 쓰는 시작 해(그 앞 대공황 · 전쟁 때는 따로 본다)
SECOND = (1956, 1972, 1984, 1996, 2004, 2012, 2024)   # 재선된 대통령의 두 번째 임기가 시작된 대선(1951년 연임 제한 뒤 — 다음 대선에 못 나옴)
KR = {   # 한국 선거 날짜(직선 대통령 1987~ · 국회의원 · 지방선거) — 다음 선거는 scenarios.json calendar
    'pres': ['1987-12-16', '1992-12-18', '1997-12-18', '2002-12-19', '2007-12-19', '2012-12-19', '2017-05-09', '2022-03-09', '2025-06-03'],
    'gen': ['1988-04-26', '1992-03-24', '1996-04-11', '2000-04-13', '2004-04-15', '2008-04-09', '2012-04-11', '2016-04-13', '2020-04-15', '2024-04-10'],
    'local': ['1995-06-27', '1998-06-04', '2002-06-13', '2006-05-31', '2010-06-02', '2014-06-04', '2018-06-13', '2022-06-01', '2026-06-03']}


def us_eday(y):
    """미국 선거일 — 11월 첫 월요일 다음 화요일"""
    d = datetime.date(y, 11, 1)
    return (d + datetime.timedelta(days=(0 - d.weekday()) % 7 + 1)).isoformat()


def cyear(y):
    """대통령 임기 몇 년 차 — 대선 해가 4년 차, 그다음 해(취임)가 1년 차"""
    return (y - 1) % 4 + 1


def stat(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return None
    return {'n': len(v), 'avg': round(statistics.mean(v), 1), 'med': round(statistics.median(v), 1),
            'up': sum(1 for x in v if x > 0), 'min': round(v[0], 1), 'max': round(v[-1], 1)}


def yahoo_long(sym, start=-1325635200):
    """1928년부터 일봉 종가 — market.fetch는 1970년부터라 정치 사이클(1950~)에만 따로 받는다"""
    url = (f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}'
           f'?period1={start}&period2={int(time.time())}&interval=1d')
    for k in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                res = json.load(r)['chart']['result'][0]
            return [(datetime.datetime.fromtimestamp(t, datetime.timezone.utc).date().isoformat(), c)
                    for t, c in zip(res['timestamp'], res['indicators']['quote'][0]['close']) if c]
        except Exception as e:
            print(f'{sym} 긴 자료 못 받음:', e); time.sleep(2)
    return []


def cycle(spx, krm, asof):
    """S&P500(spx: [(날짜, 종가)] · 가격, 배당 뺌)을 미국 대통령 임기로 나눠 본 지난 기록 + 한국 선거 앞뒤 주가(krm: OECD 한국 주가지수, 달).
       asof 뒤 값은 쓰지 않는다. 올해(아직 안 끝난 해)는 해마다 기록에 넣지 않는다"""
    s = [x for x in spx if x[0] <= asof]
    ds = [d for d, _ in s]
    def at(d):
        i = bisect.bisect_right(ds, d) - 1
        return s[i][1] if i >= 0 else None
    def plus(d, n):
        return (D(d) + datetime.timedelta(days=n)).isoformat()
    ye = {}
    for d, c in s:
        ye[int(d[:4])] = c
    Y = int(asof[:4])
    ret = {y: (ye[y] / ye[y - 1] - 1) * 100 for y in range(min(ye) + 1, Y)}
    sec = {e + k for e in SECOND for k in (1, 2, 3, 4)}
    new = [y for y in ret if y >= CY_FROM]
    years = []
    for k in (1, 2, 3, 4):
        ys = [y for y in new if cyear(y) == k]
        years.append({'k': k, 'all': stat([ret[y] for y in ys]), 'second': stat([ret[y] for y in ys if y in sec]),
                      'first': stat([ret[y] for y in ys if y not in sec]),
                      'old': stat([ret[y] for y in ret if y < 1968 and cyear(y) == k]),   # 1929~1967(대공황 · 전쟁 포함)
                      'secondYears': [[y, round(ret[y], 1)] for y in ys if y in sec]})
    # 선거날 → 1년 뒤 · 중간선거 해 가장 낮은 날 → 1년 뒤(지나고 나서야 아는 날)
    elec = {2: [], 4: []}
    low = []
    for y in range(CY_FROM, Y + 1):
        k = cyear(y)
        if k not in (2, 4) or plus(us_eday(y), 365) > asof:
            continue
        e = us_eday(y)
        elec[k].append((y, (at(plus(e, 365)) / at(e) - 1) * 100))
        if k == 2:
            yr = [(d, c) for d, c in s if d[:4] == str(y)]
            lo = min(yr, key=lambda x: x[1])
            hi = max(c for d, c in s if f'{y - 1}-01-01' <= d <= lo[0])
            low.append(((at(plus(lo[0], 365)) / lo[1] - 1) * 100, (lo[1] / hi - 1) * 100))
    after = {str(k): {'all': stat([r for y, r in v]), 'second': stat([r for y, r in v if y in sec]),
                      'first': stat([r for y, r in v if y not in sec])} for k, v in elec.items()}
    # 임기 몇 번째 달(1~48) 말에 사면 12개월 뒤 — 이번 달(아직 안 끝남)은 뺀다
    me = {}
    for d, c in s:
        if d[:7] < asof[:7]:
            me[d[:7]] = c
    mk = sorted(me)
    fwd = {}
    for i, k in enumerate(mk[:-12]):
        if k >= f'{CY_FROM}-01':
            fwd.setdefault((cyear(int(k[:4])) - 1) * 12 + int(k[5:7]), []).append((me[mk[i + 12]] / me[k] - 1) * 100)
    months = [[round(statistics.mean(fwd[c]), 1), len(fwd[c]), sum(1 for x in fwd[c] if x > 0)] if c in fwd else None for c in range(1, 49)]
    by_year = [stat([x for c in range(k * 12 - 11, k * 12 + 1) for x in fwd.get(c, [])]) for k in (1, 2, 3, 4)]
    # 해를 마구 섞었을 때 3년 차 − 2년 차 차이가 이만큼 이상 나올 확률(씨앗을 고정해 날마다 같은 값) — 1968~는 이 규칙이 책으로 알려진 뒤
    def ptest(lo):
        ys = [y for y in ret if y >= lo]
        def gap(R):
            return statistics.mean([r for y, r in zip(ys, R) if cyear(y) == 3]) - statistics.mean([r for y, r in zip(ys, R) if cyear(y) == 2])
        R = [ret[y] for y in ys]; real = gap(R); rnd = random.Random(1); n = 0
        for _ in range(4000):
            R2 = R[:]; rnd.shuffle(R2); n += gap(R2) >= real
        return {'from': lo, 'to': Y - 1, 'd': round(real, 1), 'p': round(n / 4000, 3)}
    # 지금 — 이번 임기 몇 년 차 · 올해 · 가장 최근 미국 선거날 뒤
    k = cyear(Y)
    last_e = max((us_eday(y) for y in (Y - 1, Y) if y % 2 == 0 and us_eday(y) <= asof), default=None)
    now = {'year': Y, 'k': k, 'second': (Y - k) in SECOND, 'ytd': round((s[-1][1] / ye[Y - 1] - 1) * 100, 1),
           'elec': last_e, 'since': round((s[-1][1] / at(last_e) - 1) * 100, 1) if last_e else None,
           'elecK': cyear(int(last_e[:4])) if last_e else None}
    # 한국 선거 앞뒤(달 자료 — 선거가 든 달 기준): 6개월 전 → 선거 · 선거 → 6개월 · 선거 → 12개월
    kr = None
    if krm:
        md_ = [d for d, _ in krm]; mc = [c for _, c in krm]
        def w(d, a, b):
            k = d[:7] + '-01'
            if k not in md_:
                return None
            i = md_.index(k)
            return None if i + a < 0 or i + b >= len(mc) else (mc[i + b] / mc[i + a] - 1) * 100
        kr = {t: {'rows': [[d] + [None if v is None else round(v, 1) for v in (w(d, -6, 0), w(d, 0, 6), w(d, 0, 12))] for d in E],
                  'b6': stat([w(d, -6, 0) for d in E]), 'a6': stat([w(d, 0, 6) for d in E]), 'a12': stat([w(d, 0, 12) for d in E])}
              for t, E in KR.items()}
        # 선거 뒤 6개월(가운데 값)이 아무 달 n개를 뽑았을 때와 다른가 — 양쪽 확률(씨앗 고정)
        allv = [(mc[i + 6] / mc[i] - 1) * 100 for i in range(len(mc) - 6)]
        rnd = random.Random(2)
        for t, E in KR.items():
            v = [x for x in (w(d, 0, 6) for d in E) if x is not None]
            m = statistics.median(v); lo = hi = 0
            for _ in range(4000):
                r = statistics.median(rnd.sample(allv, len(v))); lo += r <= m; hi += r >= m
            kr[t]['p6'] = round(min(1, 2 * min(lo, hi) / 4000), 2)
        kr['base6'] = stat(allv)
        kr['base12'] = stat([(mc[i + 12] / mc[i] - 1) * 100 for i in range(len(mc) - 12)])
        kr['from'] = md_[0][:4]
    nxt = [{'d': us_eday(y), 'what': 'pres' if y % 4 == 0 else 'mid'} for y in range(Y, Y + 6) if y % 2 == 0 and us_eday(y) > asof]
    # 앞으로 큰 흐름 — 지금과 같은 임기 몇 번째 달(달 말)에서 출발한 지난 임기들의 길(출발 = 0%) · 4년 뒤 12월까지.
    # 모두(19번 · 범위) · 이번처럼 두 번째 임기에서 출발한 길(가운데) · 올해 실제 길(주마다, 지금 = 0%)
    cm = (k - 1) * 12 + int(asof[5:7])
    H = 48 + 12 - int(asof[5:7])
    paths = {}
    for i, key in enumerate(mk):
        y = int(key[:4])
        if key >= f'{CY_FROM}-01' and (cyear(y) - 1) * 12 + int(key[5:7]) == cm:
            paths[key] = [(me[mk[i + h]] / me[key] - 1) * 100 for h in range(H + 1) if i + h < len(mk)]
    def q(v, p):
        v = sorted(v); x = (len(v) - 1) * p; a = int(x); b = min(a + 1, len(v) - 1)
        return round(v[a] + (v[b] - v[a]) * (x - a), 1)
    is2 = lambda key: int(key[:4]) - cyear(int(key[:4])) in SECOND
    band = []
    for h in range(H + 1):
        v = [p[h] for p in paths.values() if len(p) > h]
        v2 = [p[h] for key, p in paths.items() if len(p) > h and is2(key)]
        band.append([q(v, .1), q(v, .25), q(v, .5), q(v, .75), q(v, .9), q(v2, .5) if len(v2) >= 3 else None, len(v), len(v2)] if len(v) >= 5 else None)
    wk = {}
    for d, c in s:
        if d >= f'{Y - 1}-12-31':
            wk[datetime.date.fromisoformat(d).isocalendar()[:2]] = (d, c)
    y0 = max((d, c) for d, c in s if d < f'{Y}-01-01')                      # 지난해 마지막 종가에서 시작
    past = [[d, round((c / s[-1][1] - 1) * 100, 1)] for d, c in [y0] + [x for x in sorted(wk.values()) if x[0] > y0[0]]]
    if past[-1][0] != s[-1][0]:
        past.append([s[-1][0], 0.0])
    lo_k = min(paths, key=lambda key: min(paths[key])) if paths else None
    worst = None
    if lo_k:
        j = paths[lo_k].index(min(paths[lo_k])); i0 = mk.index(lo_k)
        worst = {'start': lo_k, 'at': mk[i0 + j], 'v': round(paths[lo_k][j], 1), 'second': is2(lo_k)}
    flow = {'cm': cm, 'h': H, 'band': band, 'past': past, 'n': len(paths), 'nSec': sum(1 for key in paths if is2(key)),
            'worst': worst, 'starts': sorted(paths)}
    return {'asof': asof, 'from': CY_FROM, 'to': Y - 1, 'years': years, 'after': after,
            'low': {'after': stat([a for a, b in low]), 'dd': stat([b for a, b in low])},
            'months': months, 'byYear': by_year, 'base': stat([x for v in fwd.values() for x in v]),
            'test': [ptest(CY_FROM), ptest(1968)], 'now': now, 'kr': kr, 'next': nxt, 'flow': flow}


# ───────────── 시장 모습의 지난 기록 — 지금 모습이 무슨 뜻인지 풀 때 쓴다 ─────────────
BIG = {   # '크게' — 그 모습의 방향이 모두 평소 한 달 움직임(30일 변화의 표준편차)보다 클 때
    'growth': [('반도체', 1), ('구리', 1)], 'infl': [('금', 1), ('구리', 1), ('10년 금리', 1)],
    'slow': [('금', 1), ('구리', -1), ('10년 금리', -1)], 'dry': [('주식', -1), ('금', -1), ('구리', -1)]}


def state_hist(X, asof, now=None):
    """2000년 10월(금 · 구리 선물 자료가 넉넉한 때)부터 지난달 말까지 달마다 같은 규칙으로 시장 모습을 세고,
       모습마다 얼마나 흔했나 · 얼마나 이어졌나 · 그 뒤 S&P500(3 · 12개월) · 이번처럼 크게 움직인 달을 남긴다"""
    spx = X.get('^GSPC') or []
    last = {}
    for d, _ in spx:
        if '2000-10' <= d[:7] < asof[:7]:
            last[d[:7]] = d
    keys = sorted(last)
    if len(keys) < 60:
        return None
    ends = [last[k] for k in keys]; ds = [d for d, _ in spx]
    def at(d):
        return spx[bisect.bisect_right(ds, d) - 1][1]
    def fwd(i, m):
        return (at(ends[i + m]) / at(ends[i]) - 1) * 100 if i + m < len(ends) else None
    sts = [state(X, d, True) for d in ends]
    names = ('주식', '반도체', '금', '구리', '10년 금리')
    mv = {n: [s['moves'][n] if s else None for s in sts] for n in names}
    sd = {n: statistics.pstdev([x for x in v if x is not None]) for n, v in mv.items()}
    out = {'from': keys[0], 'to': keys[-1], 'n': len(ends), 'sd': {n: round(v, 2) for n, v in sd.items()},
           'f3': stat([fwd(i, 3) for i in range(len(ends))]), 'f12': stat([fwd(i, 12) for i in range(len(ends))]), 'states': {}}
    for k, parts in BIG.items():
        idx = [i for i, s in enumerate(sts) if s and k in s['top']]
        runs, cur = [], []
        for i in idx:
            if cur and i == cur[-1] + 1:
                cur.append(i)
            else:
                if cur:
                    runs.append(cur)
                cur = [i]
        if cur:
            runs.append(cur)
        big = [i for i in range(len(ends)) if all(mv[n][i] is not None and sg_ * mv[n][i] >= sd[n] for n, sg_ in parts)]
        out['states'][k] = {'n': len(idx), 'share': round(len(idx) / len(ends), 3), 'runs': len(runs),
                            'len': statistics.median([len(r) for r in runs]) if runs else 0,
                            'one': round(sum(1 for r in runs if len(r) == 1) / len(runs), 2) if runs else 0,
                            'long': sum(1 for r in runs if len(r) >= 3),
                            'f3': stat([fwd(i, 3) for i in idx]), 'f12': stat([fwd(i, 12) for i in idx]),
                            'big': [{'m': keys[i], 'mv': {n: mv[n][i] for n, _ in parts}, 'f3': None if fwd(i, 3) is None else round(fwd(i, 3), 1),
                                     'f12': None if fwd(i, 12) is None else round(fwd(i, 12), 1)} for i in big]}
    if now:   # 지금 한 달 움직임이 평소의 몇 배인가 · 지금 '크게'인 모습
        out['nowZ'] = {n: round(now['moves'][n] / sd[n], 1) for n in names if sd[n]}
        out['nowBig'] = [k for k, parts in BIG.items() if all(sg_ * now['moves'][n] >= sd[n] for n, sg_ in parts)]
    return out


HIST = 12   # 지난 달 지도 수(달마다 마지막 거래일)


def month_ends(X, asof, n=HIST + 1):
    """asof 달 앞의 달마다 마지막 S&P500 거래일 — 마지막 n개(맨 앞 하나는 그다음 달의 '한 달 전'으로만 쓴다)"""
    last = {}
    for d, _ in X['^GSPC']:
        if d[:7] < asof[:7]:
            last[d[:7]] = d
    return [last[k] for k in sorted(last)[-n:]]


def count(sig):
    return {k: sum(1 for s in v if s['st'] == 1) for k, v in sig.items()}


def pack(sig):
    """지난 달 지도 — 신호 이름 · 기준은 지금 것과 같은 차례라 [상태(자료 없음은 None), 값, 날짜]만"""
    return {k: [[None if s['na'] else s['st'], s['val'], s['date']] for s in v] for k, v in sig.items()}


def build(X):
    asof = X['^GSPC'][-1][0]
    now = signals(X, asof, False)
    # 지난 달 지도 — 달마다 마지막 거래일에 그때 이미 나와 있던 자료로(발표 늦음 FRED[k][1]만큼 늦춰) 다시 센다.
    # 지도마다 '한 달 전'은 그 앞 달 말이고, 지금은 지난달 말과 견준다(화면의 지난 1년 흐름과 같은 점끼리)
    snaps = [(d, signals(X, d, True), state(X, d, True)) for d in month_ends(X, asof)]
    hist = []
    for i in range(1, len(snaps)):
        d, sg, st = snaps[i]
        pd, psg, pst = snaps[i - 1]
        hist.append({'d': d, 'agoD': pd, 'state': st, 'stAgo': pst['score'] if pst else None,
                     'n': count(sg), 'ago': count(psg), 'sig': pack(sg)})
    last = snaps[-1] if snaps else None
    cn, ca = count(now), count(last[1]) if last else {}
    sc = [{'id': k, 'sig': now[k], 'n': cn[k], 'of': len(now[k]), 'ago': ca.get(k)} for k in ('1', '2', '3', '4', '5')]
    st_now = state(X, asof)
    return {'asof': asof, 'ago': last[0] if last else None, 'state': st_now, 'stateAgo': last[2] if last else None,
            'scen': sc, 'hist': hist, 'nums': numbers(X), 'stateHist': state_hist(X, asof, st_now)}


def main():
    X = {}
    for k in FRED:
        X[k] = fred(k); print(f'{k}: {len(X[k])}개' + (f' ~ {X[k][-1][0]}' if X[k] else '')); time.sleep(0.3)
    for k in YAHOO:
        X[k] = yahoo(k, adj=k in ('LQD', 'IEF')); print(f'{k}: {len(X[k])}개' + (f' ~ {X[k][-1][0]}' if X[k] else '')); time.sleep(0.3)
    if not X['^GSPC']:
        print('S&P500을 못 받아 저장하지 않고 끝'); return
    out = build(X)
    try:
        spx = yahoo_long('^GSPC')
        if not spx or spx[0][0] > f'{CY_FROM}-01-01':
            raise ValueError('S&P500 1950년 앞 자료가 없음')
        out['cycle'] = cycle(spx, fred('SPASTT01KRM661N'), out['asof'])
    except Exception as e:
        print('정치 사이클 못 셈:', e)
        try:
            old = json.load(open('scen.json', encoding='utf-8')).get('cycle')
            if old:
                out['cycle'] = old; print('  지난 scen.json의 정치 사이클을 이어 씀', old.get('asof'))
        except (OSError, ValueError):
            pass
    out['updated'] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    with open('scen.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    st = out['state']
    print('scen.json 저장 —', out['asof'], '| 지금 상태', st and st['top'], '|', ' · '.join(f"{s['id']} {s['n']}/{s['of']}(지난달 말 {s['ago']})" for s in out['scen']))
    print('지난 달 지도', len(out['hist']), '개:', ' '.join(f"{h['d'][2:7]}:{'·'.join(h['state']['top']) if h['state'] else '?'}" for h in out['hist']))


if __name__ == '__main__':
    main()
