"""Evidence and date boundaries for operating checks and price decisions."""
from copy import deepcopy

import pytest

from backend import market, research
from backend.fundamentals import change
from backend.valuation import Assumptions, discounted, evaluate

DAY='2026-12-19'


def report(ticker='ADBE',day=DAY,**options):
    return research.report(ticker,day,Assumptions(**options),None)


def test_unreported_quarter_and_new_quote_do_not_leak_into_replay():
    before=report(day='2026-12-08')
    assert before['current']['end']=='2026-08-28' and 'release' not in before['checks']
    assert '2026-11-27' not in str(before['checks'])
    assert before['priceDate']=='2026-12-08'
    first=report(day='2026-12-09')
    assert first['current']['form']=='8-K' and first['current']['end']=='2026-11-27'
    assert all(s['filed']<='2026-12-09' for s in first['sources'])
    assert report(day='2026-12-17')['close']==pytest.approx(202.45)
    assert report(day='2026-12-18')['close']==pytest.approx(205.09)


def test_under_reference_price_is_not_a_recommendation():
    r=report()
    assert r['price']<=r['buy'] and r['warnings']
    assert r['decision']['action']=='暂不买入'
    assert '买入线' not in r['decision']['title']
    for q in ('已到买入线不就是推荐买吗？','股价低于估值参考价，为什么还不买？'):
        reply=research.operating_answer(r,q)
        assert reply['case'].startswith('暂不买入') and '不会自动触发买入' in reply['answer']
        assert r['warnings'][0] in reply['answer'] and r['decision']['trigger'] in reply['answer']


def test_conservative_threshold_and_unresolved_risks_are_distinct():
    from backend.valuation import decision
    r=report()
    r.update(price=74,fair=100,buy=75,margin=26,scenarios=[dict(value=v) for v in (70,100,130)],warnings=[])
    assert decision(r)['title']=='暂不买入，股价仍高于保守估值'
    r.update(price=70,margin=30)
    assert decision(r)['action']=='买入候选'
    r.update(warnings=['营收下降。'])
    assert decision(r)['action']=='暂不买入' and '营收下降' in decision(r)['reason']


def test_single_quarter_flows_and_full_year_bridge():
    r=report()
    q=r['checks']['quarters']
    assert [row['period'] for row in q]==['Q1','Q2','Q3','Q4']
    assert [row['ocf'] for row in q]==[2958,2165,2523,2802]
    assert [row['prior']['ocf'] for row in q]==[2482,2191,2198,3160]
    assert q[2]['yoy']['ocf']==pytest.approx((2523/2198-1)*100)
    assert q[3]['yoy']['ocf']==pytest.approx((2802/3160-1)*100)
    assert q[-1]['revenue']==6866 and q[-1]['profit']==1865 and q[-1]['fcf']==2752
    for key,expected in dict(ocf=10448,capex=230,fcf=10218,revenue=26642,profit=7293).items():
        assert sum(row[key] for row in q)==r['current'][key]==expected
    assert r['current']['shares']==399 and r['current']['sbc']==2102 and r['current']['buyback']==8845
    assert r['checks']['annual']['fcf']==pytest.approx(100*(10218/9852-1))
    info=r['checks']['release']
    assert sum(x['delta'] for x in info['bridge'])==2802-3160
    assert info['business'][0]['values'][-1]==28100 and info['business'][0]['yoy'][-1]==9.5
    assert info['business'][1]['values'][-1]==4960 and '净新增 ARR' in info['missing']
    assert '未连续两季下降' in r['checks']['trend']
    assert '5.1%' in info['outlook'] and '3.1%' in info['outlook']


def test_price_pass_alone_does_not_cancel_warnings_and_flat_includes_terminal():
    r=report(price=202.45)
    assert r['buy']>r['price'] and r['scenarios'][0]['value']>r['price']
    assert r['verdict']=='重点核查' and r['decision']['title'].startswith('暂不买入')
    assert '重点核查' in research.scenario(r,'如果股价跌至100呢？')
    assert r['normal']==10035
    stress=r['stress']
    assert stress['flat']['value']==pytest.approx(discounted(10035/399,0,.1,0)['value'])
    assert stress['flat']['buy']==188.62 and stress['afterSbc']['buy']==149.11
    other=report(terminal=3,discount=12,safety=30)
    assert other['stress']['flat']['value']==pytest.approx(10035/399/.12)
    assert other['stress']['flat']['buy']==146.71


def test_annual_filing_supersedes_release_without_mutating_company_archive():
    data=market.load('ADBE')
    original=deepcopy(data)
    annual=market.point(data,DAY)[1]
    assert data==original and annual['preliminary']
    regular={**annual,'form':'10-K','acc':'formal','filed':'2026-12-19','ocf':10460}
    regular.pop('preliminary')
    data['reports'].append(regular)
    data['prices'].append(['2026-12-18',210.55])
    years,c,prices,sources=market.point(data,DAY)
    assert len([y for y in years if y['end']==annual['end']])==1
    assert c['form']=='10-K' and c['ocf']==10460 and len(sources)==1
    assert prices[-1]==['2026-12-18',210.55] and prices[-2][0]=='2026-12-17'
    assert market.point(data,'2026-12-18')[1]['form']=='8-K'


def test_new_unmodelled_notice_or_missing_quarter_cannot_create_candidate():
    d=market.load('AAPL')
    d['notices']={'checked':DAY,'items':[dict(filed=DAY,acc='sample',form='8-K',url='https://www.sec.gov/')]}
    r=evaluate(d,DAY,Assumptions(price=1),None)
    assert r['checks']['pending']['filed']==DAY and r['verdict']=='重点核查'
    assert 'pending' not in evaluate(d,'2026-12-18',Assumptions(price=1),None)['checks']
    d['notices']['items']=[]
    d['reports']=[q for q in d['reports'] if q['end']!='2026-06-27']
    incomplete=evaluate(d,DAY,Assumptions(price=1),None)
    assert incomplete['verdict']=='重点核查'
    assert all(q['end']!='2026-09-26' for q in incomplete['checks']['quarters'])
    assert change(12,0) is None and change(12,-1) is None


def test_read_only_quarterly_snapshots_are_single_period_and_reconcile(monkeypatch):
    monkeypatch.setattr(market,'today',lambda:DAY)
    r=report('0700.HK')
    assert sum(q['ocf'] for q in r['checks']['quarters'])==r['current']['ocf']
    assert len(r['checks']['quarters'])==4 and 'mismatch' not in r['checks']
    assert r['checks']['quarters'][-1]['ocf']==2652
    assert report('000858.SZ')['checks']['mismatch']==['收入','净利润']
    assert report('000858.SZ')['fair'] is None
    with pytest.raises(ValueError,match='历史回测'):
        report('0700.HK','2026-12-18')


def test_question_and_model_receive_the_same_evidence():
    r=report()
    msg=research.operating_answer(r,'数字媒体净新增年化经常性收入和经营现金流连续两季同比下降了吗？')
    assert msg['verified'] and '未连续两季下降' in msg['case']
    assert '25.23' in msg['answer'] and '28.02' in msg['answer'] and '不能替代' in msg['answer']
    assert any(s['url'].endswith('adbeex991q426.htm') for s in msg['sources'])
    assert any('adobe.com' in s['url'] for s in msg['sources'])
    context=research.operating_context(r)
    assert context['近四个单季'][-1]['ocf']==2802 and '净新增 ARR' in context['缺失指标']
    assert '188.62' in research.operating_answer(r,'长期零增长压力测试')['case']
    assert '102.18' in research.operating_answer(r,'全年同比如何？')['answer']
    assert research.operating_answer(r,'如果股价跌到 150 怎么办？') is None
    assert research.operating_answer(r,'Warren Buffett 如何判断护城河？') is None


def test_successor_filings_and_partial_earnings_remain_date_safe():
    assert report('XOM','2026-08-02')['current']['end']=='2026-03-31'
    assert report('XOM','2026-08-03')['current']['end']=='2026-06-30'
    assert report('XOM','2026-11-02')['current']['end']=='2026-09-30'
    assert 'pending' not in report('NKE','2026-12-16')['checks']
    r=report('NKE','2026-12-17',price=1)
    assert r['current']['end']=='2026-08-31' and '110.23' in r['checks']['pending']['note']
    assert r['verdict']=='重点核查'


def test_reconciliation_and_gaps_cover_the_packaged_universe(monkeypatch):
    monkeypatch.setattr(market,'today',lambda:DAY)
    for path in market.STORE.glob('*.json'):
        if not market.supplement(path.stem):
            continue
        r=evaluate(market.load(path.stem),DAY,Assumptions(),None)
        assert len(r['checks']['quarters'])==4, path.stem
        if r['checks'].get('differences'):
            assert not r['fair'] and 'stress' not in r
        assert not (r['warnings'] and r['verdict']=='买入候选')
