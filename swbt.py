#!/usr/bin/env python3
"""스위치법 백테스트 → switch_bt.json (손으로 돌린다 · 매일 돌지 않음)

2026-12-03 사용자(포트폴리오 채널을 거쳐): 스크리너에 스위치 종목을 모아 놨으니 스위치법 백테스트 결과도 여기에 모으고,
스위치에 알맞은 종목을 추려 실제로 돌려 기록해 달라.

계산은 Finance 트래커 앱 코드가 한다 — finance 저장소의 scripts/switch_backtest.js(커밋 0903a86)를 고치지 않고 그대로 부른다.
앱(scripts/tracker/tracker.html, v9.4)을 화면 없이 띄워 날마다 종가를 넣고, 앱이 띄운 체결을 모두 기록한 뒤 다음 날로 넘긴다.
  시드 $15,000 · 15칸 · 한 번에 $1,000 · 단리 · 홍길동씨(돈많음씨 선택 주문은 안 누름) · 업다운만 다 팔리고 떨법이 남으면
  다음 날 장 전에 똥 처리 · 다 팔리면 새 사이클 · 수수료 편도 0.05% · 번 돈은 계좌에 둔다.
가격은 야후 일봉 종가(분할 반영 · 배당 미반영). 하루짜리 가격 오류는 매일 종가 수집과 같은 규칙(market.drop_glitch)으로 뺀다.
  P(가격 배수): 분할 반영 값이 아주 싸면 센트 반올림이 매수가 사다리를 망가뜨려서, 그 기간 가장 싼 값이 $10을 넘게 곱한다(결과 $는 그대로).
  M(돈 배수): 비싼 종목은 $1,000로 몇 주 못 사서 주식 수 내림 영향이 커지므로 시드를 M배로 돌리고 결과 $를 M으로 나눈다
             (M = 10과 '가장 비싼 값 × P × 20 ÷ 1,000' 가운데 큰 값).
  포트폴리오 채널이 먼저 돌린 4종목(SOXL · GDXU · AGQ · UGL)은 그쪽 P · M을 그대로 써서 같은 숫자가 나오게 했다.

사용: python3 swbt.py <finance 폴더> [작업 폴더]
  작업 폴더(기본 /tmp/swbt)에 가격(px/)과 결과(out/)를 둔다. 이미 있는 결과는 다시 돌리지 않는다(지우면 다시 돈다).
"""
import json, math, os, statistics as st, subprocess, sys, time, datetime, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import market   # 가격 오류 날 가리기만 빌려 쓴다 (매일 종가 수집 prices.py와 같은 규칙)

SIX = ('2020-12-03', '2026-12-01')     # 같은 6년 — 포트폴리오 채널과 같은 기간
END = SIX[1]

# 고른 종목과 까닭 (스크리너 67종목 → 아래 '고르는 기준' · 2026-12-03)
#   sent 포트폴리오 채널이 먼저 돌림 · pass 기준 넷 다 통과 · near 기준에 조금 모자람(까닭 = 모자란 것) · mine 사용자가 트래커에서 돌림
PICK = {
    'SOXL': ('sent', '본 계좌 종목'),
    'GDXU': ('sent', '포트폴리오 채널이 먼저 돌린 종목'),
    'AGQ': ('sent', '포트폴리오 채널이 먼저 돌린 종목'),
    'UGL': ('sent', '포트폴리오 채널이 먼저 돌린 종목'),
    'TQQQ': ('pass', '기준 넷 다 통과'),
    'TECL': ('pass', '기준 넷 다 통과'),
    'NAIL': ('pass', '기준 넷 다 통과'),
    'TNA': ('near', '기초 지수(IWM)가 고점을 되찾는 데 3.9년'),
    'DFEN': ('near', '하루 오르내림 2.9%로 기준(3%)에 조금 못 미치고, 기초 지수(ITA)가 고점을 되찾는 데 3.8년'),
    'HIBL': ('near', '거래가 적음 — 하루 약 $500만'),
    'KORU': ('mine', '트래커에서 돌리는 종목 (기준으로는 기초 지수 EWY가 고점을 되찾는 데 6.2년이 걸려 빠짐)'),
}
# 포트폴리오 채널 값 그대로 (그쪽 숫자와 같게)
FIX = {('SOXL', 'six'): (1, 10), ('GDXU', 'six'): (1, 10), ('AGQ', 'six'): (1, 10), ('UGL', 'six'): (2, 20),
       ('SOXL', 'all'): (30, 500), ('AGQ', 'all'): (1, 20), ('UGL', 'all'): (2, 20), ('GDXU', 'all'): (1, 10)}
# 고르는 기준 (스크리너 67종목에 똑같이 적용)
RULE = {'since': SIX[0], 'move': 3.0, 'dv': 10.0, 'uw': 2.5}


FIXED = {}   # 뺀 날 (하루짜리 가격 오류) — switch_bt.json의 fixed로 남긴다
REF = {x['tk']: (x['base'], x['mult']) for x in json.load(open('etfs.json', encoding='utf-8'))['etfs'] if x.get('base')}


def fetch(sym, wd):
    """일봉 종가. 레버리지 상품은 기초 지수는 그대로인데 상품만 하루 튀었다가 제자리로 돌아온 날(야후 자료 오류)을 뺀다.
    2026-12-03: DFEN 2024-06-03 $10.17(−64% → 다음 날 +184%로 제자리 · 기초 지수 ITA는 그날 +0.4%)이 걸림 —
    그대로 두면 그날 $10.17에 사서 다음 날 판 셈이 되어 6년 손익이 $3,357 부풀었다. 레버리지 48종목 전체 기록에서 걸리는 날은 이것뿐."""
    px = raw(sym, wd)
    if sym in REF:
        px, bad = market.drop_glitch(px, raw(REF[sym][0], wd), REF[sym][1])
        for x in bad:
            FIXED[(sym, x['d'])] = {'t': sym, **x}
    return px


def raw(sym, wd):
    f = os.path.join(wd, 'px', sym + '.json')
    if os.path.exists(f):
        return json.load(open(f))
    url = (f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}'
           f'?period1=-1325635200&period2={int(time.time())}&interval=1d')
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40) as r:
                j = json.load(r)
            break
        except Exception:
            if k == 3:
                raise
            time.sleep(2 + 3 * k)
    res = j['chart']['result'][0]
    q = res['indicators']['quote'][0]
    seen = {}
    for i, t in enumerate(res['timestamp']):
        if q['close'][i] is None:
            continue
        d = datetime.datetime.fromtimestamp(t, datetime.timezone.utc).date().isoformat()
        seen[d] = {'d': d, 'c': round(q['close'][i], 4), 'v': q['volume'][i] or 0}
    rows = sorted(seen.values(), key=lambda x: x['d'])
    os.makedirs(os.path.dirname(f), exist_ok=True)
    json.dump(rows, open(f, 'w'))
    time.sleep(0.4)
    return rows


def pm(px, a, b):
    c = [x['c'] for x in px if a <= x['d'] <= b]
    P = 1 if min(c) >= 10 else math.ceil(10 / min(c))
    return P, max(10, math.ceil(max(c) * P * 20 / 1000))


def run(fin, wd, t, kind, a, opt):
    tag = {'six': '6y', 'all': 'all', 'nod': '6yN'}[kind]
    out = os.path.join(wd, 'out', f'{t}_{tag}.json')
    if not os.path.exists(out):
        px = fetch(t, wd)
        P, M = FIX.get((t, 'six' if kind == 'nod' else kind)) or pm(px, a, END)
        pf = os.path.join(wd, 'px', t + '.c.json')
        json.dump([{'d': x['d'], 'c': x['c']} for x in px], open(pf, 'w'))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        r = subprocess.run(['node', os.path.join(fin, 'scripts/switch_backtest.js'), os.path.join(fin, 'scripts/tracker/tracker.html'),
                            pf, a, END, str(M), out, opt, str(P)], capture_output=True, text=True, timeout=1800)
        if r.returncode:
            raise RuntimeError(f'{t} {tag}: {r.stderr[-300:]}')
        j = json.load(open(out))
        j['res']['P'], j['res']['M'] = P, M
        json.dump(j, open(out, 'w'))
    return json.load(open(out))


def rets(px, a, b):
    w = [x for x in px if a <= x['d'] <= b]
    return {w[i]['d']: w[i]['c'] / w[i - 1]['c'] - 1 for i in range(1, len(w))}


def underwater(px, since='2010-01-01'):
    """since 뒤 가장 긴 '앞선 고점 아래' 기간(년)과 가장 깊은 낙폭"""
    w = [x for x in px if x['d'] >= since]
    pk, pkd, best, bf, bt, mdd = w[0]['c'], w[0]['d'], 0, '', '', 0
    for x in w:
        if x['c'] >= pk:
            pk, pkd = x['c'], x['d']
            continue
        y = (datetime.date.fromisoformat(x['d']) - datetime.date.fromisoformat(pkd)).days / 365.25
        if y > best:
            best, bf, bt = y, pkd, x['d']
        mdd = min(mdd, x['c'] / pk - 1)
    return {'uw': round(best, 1), 'from': bf, 'to': bt, 'mdd': round(mdd * 100), 'now': round(w[-1]['c'] / pk * 100 - 100)}


def mdd_of(seq):
    pk, m, pkd, at, mp = -1e18, 0, '', '', ''
    for d, v in seq:
        if v > pk:
            pk, pkd = v, d
        if v / pk - 1 < m:
            m, at, mp = v / pk - 1, d, pkd
    return round(m * 100, 1), mp, at


def crash(eq, a, b):
    """a~b 안에서 계좌가 가장 크게 줄어든 금액(그 안의 앞선 고점 → 바닥, $) — 2020년 코로나 폭락 견주기.
    계좌마다 그때까지 쌓인 이익이 달라 %로는 견줄 수 없고(일찍 시작한 SOXL은 이익이 현금으로 쌓여 −16%),
    단리라 주식에 들어가는 돈은 어느 종목이나 15칸 × $1,000이 끝이라 금액은 견줄 수 있다."""
    pk = pkd = best = None
    for d, v in eq:
        if d < a or d > b:
            continue
        if pk is None or v > pk:
            pk, pkd = v, d
        if best is None or v - pk < best[0]:
            best = (v - pk, pkd, d, pk, v)
    return {'loss': round(best[0]), 'from': best[1], 'to': best[2], 'v': [round(best[3]), round(best[4])]}


def slim(j):
    """결과 줄 + 가장 많이 빠졌을 때의 계좌 값(고점 → 바닥, $ · 시작이 늦으면 쌓인 이익이 적어 %가 커 보이므로 금액으로도 적는다)"""
    r, eq = j['res'], dict(j['eq'])
    keep = ['from', 'to', 'pnl', 'cagr', 'mdd', 'mddPeak', 'mddAt', 'added', 'fullDays', 'dung', 'uwDays', 'uwFrom', 'uwTo',
            'move', 'bh', 'cycles', 'buys', 'sells', 'P', 'M']
    o = {k: r[k] for k in keep if k in r}
    if r.get('mddPeak') in eq and r.get('mddAt') in eq:
        o['mddV'] = [round(eq[r['mddPeak']]), round(eq[r['mddAt']])]
    o['years'] = r['years_pnl']
    return o


def main():
    fin = sys.argv[1]
    wd = sys.argv[2] if len(sys.argv) > 2 else '/tmp/swbt'
    E = json.load(open('etfs.json', encoding='utf-8'))['etfs']
    base = {x['tk']: x.get('base') for x in E}
    jobs = []
    for t in PICK:
        first = fetch(t, wd)[0]['d']
        jobs += [(t, 'six', SIX[0], 'dung'), (t, 'nod', SIX[0], 'noDung'), (t, 'all', first, 'dung')]
    with ThreadPoolExecutor(4) as ex:
        R = dict(zip([(t, k) for t, k, _, _ in jobs], ex.map(lambda j: run(fin, wd, *j), jobs)))
    soxl = rets(fetch('SOXL', wd), *SIX)
    seq = {t: dict(R[(t, 'six')]['eq']) for t in PICK}
    rows = {}
    for t, (grp, why) in PICK.items():
        r6, rn, ra = R[(t, 'six')]['res'], R[(t, 'nod')]['res'], R[(t, 'all')]['res']
        px = fetch(t, wd)
        rt = rets(px, *SIX)
        ds = [d for d in soxl if d in rt]
        b = base.get(t) or t
        row = {'grp': grp, 'why': why, 'base': base.get(t), 'six': slim(R[(t, 'six')]), 'nod': {'pnl': rn['pnl'], 'mdd': rn['mdd'], 'added': rn['added']},
               'all': slim(R[(t, 'all')]), 'corr': round(st.correlation([soxl[d] for d in ds], [rt[d] for d in ds]), 2),
               'bu': underwater(fetch(b, wd)), 'px': px[-1]['c']}
        if ra['from'] < '2020-01-01':
            row['c20'] = crash(R[(t, 'all')]['eq'], '2020-01-01', '2020-12-31')
        if t != 'SOXL':
            dd = sorted(set(seq['SOXL']) & set(seq[t]))
            m, a, z = mdd_of([(d, seq['SOXL'][d] + seq[t][d]) for d in dd])
            row['with'] = {'pnl': round(seq['SOXL'][dd[-1]] + seq[t][dd[-1]] - 30000), 'mdd': m, 'mddPeak': a, 'mddAt': z}
        rows[t] = row
    keep = {}
    if os.path.exists('switch_bt.json'):   # 손으로 쓴 글(결론 head · 읽은 것 read · 종목별 note · 민감도 sens)은 다시 돌려도 남긴다
        keep = {k: v for k, v in json.load(open('switch_bt.json', encoding='utf-8')).items() if k in ('head', 'read', 'note', 'sens')}
    out = {
        '_설명': ['스위치법 백테스트 결과 — swbt.py가 만든다(손으로 돌림). 화면: 종목 탭 맨 위 \'스위치법 백테스트\'와 펼친 종목의 스위치법 칸.',
                 '계산은 finance 저장소 scripts/switch_backtest.js(0903a86)가 Finance 트래커 v9.4 앱 코드로 한다. 조건은 how.'],
        'updated': datetime.date.today().isoformat(), 'six': list(SIX), 'rule': RULE,
        'how': {'seed': 15000, 'div': 15, 'unit': 1000, 'fee': 0.05, 'src': 'finance scripts/switch_backtest.js (0903a86) · 트래커 v9.4'},
        'order': sorted(rows, key=lambda t: -rows[t]['six']['pnl']), 'rows': rows, 'fixed': list(FIXED.values()), **keep,
    }
    json.dump(out, open('switch_bt.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for t in out['order']:
        r = rows[t]
        print(f"{t:5} 6년 {r['six']['pnl']:+7} 낙폭 {r['six']['mdd']:6}% · 전체({r['all']['from'][:4]}~) {r['all']['pnl']:+7} {r['all']['mdd']:6}% · 상관 {r['corr']}")


if __name__ == '__main__':
    main()
