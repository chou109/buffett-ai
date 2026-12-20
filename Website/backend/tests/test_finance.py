"""Regression tests for the equity model and point-in-time data selection."""
from copy import deepcopy
import math
import pytest
from pydantic import ValidationError
from backend import market,research,learning
from backend.valuation import Assumptions,discounted,implied,evaluate,classify,price_limit


@pytest.mark.parametrize('rate',[-.12,0,.02,.09,.4])
def test_dcf_reverse_and_sum(rate):
    plan=discounted(3,rate,.10,.02)
    assert len(plan['pv'])==10
    assert plan['value']==pytest.approx(sum(plan['pv'])+plan['terminalValue'])
    assert implied(3,plan['value'],.10,.02)==pytest.approx(100*rate,abs=1e-8)
    assert discounted(3,rate,.11,.02)['value']<plan['value']<discounted(3,rate+.01,.10,.02)['value']


def test_constant_growth_is_gordon_perpetuity():
    assert discounted(3,.02,.1,.02)['value']==pytest.approx(3*1.02/.08)
    assert discounted(0,.02,.1,.02) is None
    assert discounted(1,.02,.02,.02) is None
    assert implied(3,1e9,.1,.02) is None


def test_apple_valuation_is_reproducible_to_the_cent(monkeypatch):
    # Freeze the filing date, quote and V1 so subsequent training cannot change this example.
    day='2026-12-18'
    monkeypatch.setattr('backend.valuation.today',lambda:day)
    weights=[.02468577198183545,.5016665406533841,.0528133540239267,
             .1961314816781849,-.10621767172919434,.10544066500603166]
    model={'id':1,'state':{'weights':weights}}
    data=market.load('AAPL')
    r=evaluate(data,day,Assumptions(price=328.73),model)
    d=r['derivation']
    assert d['median']==108807 and r['normal']==122431.5
    assert r['cashPerShare']==pytest.approx(122431.5/14720.306)
    assert 100*sum(x*w for x,w in zip(d['inputs'],d['weights']))==pytest.approx(r['metrics']['predicted'])
    assert r['growth']==8.1
    assert [y['growth'] for y in d['years']]==pytest.approx([8.1]*5+[6.88,5.66,4.44,3.22,2])
    cash=r['cashPerShare']
    for n,y in enumerate(d['years'],1):
        cash*=1+y['growth']/100
        assert y['cash']==pytest.approx(cash)
        assert y['pv']==pytest.approx(cash/1.1**n)
    assert d['pvSum']==pytest.approx(72.97367784)
    assert d['terminalAtTen']==pytest.approx(cash*1.02/.08)
    assert r['fair']==pytest.approx(d['pvSum']+d['terminalAtTen']/1.1**10)
    assert d['rawBuy']==pytest.approx(110.9368615778)
    assert d['discountCheck']['rate']==9 and d['discountCheck']['buy']==127.80
    assert r['buy']==110.93 and round(r['fair'],2)*.75==pytest.approx(110.94)
    other=evaluate(data,day,Assumptions(price=110.93),model)
    assert other['derivation']==d and other['buy']==r['buy']
    manual=evaluate(data,day,Assumptions(growth=15,discount=8,safety=0),model)
    assert manual['derivation']['years'][0]['growth']==15
    assert manual['derivation']['rawBuy']==manual['fair'] and manual['buy']==294.71


@pytest.mark.parametrize('params',[{'discount':5,'terminal':4},{'price':0},{'price':math.inf},
    {'safety':math.nan},{'growth':41},{'maintenance':29.9},{'unknown':True}])
def test_bad_assumptions_rejected(params):
    with pytest.raises(ValidationError):
        Assumptions(**params)


def test_verdict_boundaries():
    assert price_limit(110.936861577831)==110.93
    assert price_limit(377.02)==377.02
    assert classify(70,100,75,70,[])[0]=='买入候选'
    assert classify(70,100,75,70,['现金波动'])[0]=='重点核查'
    assert classify(75,100,75,70,[])[0]=='重点核查'
    assert classify(100,100,75,70,[])[0]=='继续观察'
    assert classify(100.01,100,75,70,[])[0]=='等待价格'


def test_quarterly_balance_and_million_unit():
    header=dict(accn='123-1',form='10-Q',filed='2026-05-03',fp='Q1',end='2026-03-31')
    def tag(value,units='USD',**extras):
        return {'units':{units:[{**header,**extras,'val':value}]}}
    flows={k:tag(100000000,start='2026-01-01') for k in [
        'Revenues','NetIncomeLoss','NetCashProvidedByUsedInOperatingActivities','PaymentsToAcquirePropertyPlantAndEquipment']}
    cash=tag(58000000)
    cash['units']['USD'].insert(0,{**header,'end':'2025-12-31','val':12000000})
    snapshot={'cik':42,'facts':{'us-gaap':{**flows,'CashAndCashEquivalentsAtCarryingValue':cash,
            'WeightedAverageNumberOfDilutedSharesOutstanding':tag(711,'shares',start='2026-01-01'),
            'LongTermDebtAndCapitalLeaseObligations':tag(89000000)},
            'dei':{'EntityCommonStockSharesOutstanding':tag(705784744,'shares',end='2026-04-15')}}}
    row=market.filings(snapshot)[0]
    assert row['shares']==711 and '百万股' in row['tags']['shares']
    assert row['cash']==58 and row['debt']==89


def test_36_week_cumulative_and_ttm():
    data=market.load('PEP')
    _,c,_,sources=market.point(data,'2026-11-15')
    assert [s['period'] for s in sources]==['FY','Q3','Q3']
    assert c['period']=='TTM' and c['end']=='2026-09-05'
    year,interim,prior=sources
    for field in ['revenue','profit','ocf','capex']:
        assert c[field]==year[field]+interim[field]-prior[field]
    assert c['fcf']==c['ocf']-c['capex']


def test_splits_and_future_quotes_do_not_change_earlier_price_or_edit_facts():
    data=market.load('AAPL')
    original=deepcopy(data)
    before=market.point(data,'2020-08-28')
    after=market.point(data,'2020-08-31')
    assert before[2][-1][1]==pytest.approx(499.23,abs=.01)
    assert after[2][-1][1]==pytest.approx(129.04,abs=.01)
    assert after[1]['shares']==pytest.approx(before[1]['shares']*4)
    assert before[2][-1][0]=='2020-08-28'
    assert data==original


def test_first_available_only_and_replay_excludes_later_context():
    v=research.report('AAPL','2016-04-28',Assumptions(),{'id':3,'state':{'weights':[.25]*6}})
    assert v['model']==0 and v['profile']=={} and not v['business']
    assert not v['derivation']['weights']
    assert all(s['year']<2016 for s in v['methodSources'])
    assert v['price']==pytest.approx(94.83,abs=.01)
    assert v['current']['filed']=='2016-04-27'
    assert v['lens']['year']<=2015
    assert all(y['filed']<=v['asof'] for y in v['history']+v['sources'])
    assert market.point(market.load('AAPL'),'2016-04-26')[1]['end']=='2015-12-26'
    with pytest.raises(ValueError,match='历史回测'):
        market.point(market.load('0700.HK'),'2016-04-28')


def test_unreliable_baseline_produces_no_price():
    data=market.load('AAPL')
    for row in data['reports']:
        if row['period']=='FY':
            row['ocf']=0
    v=evaluate(data,'2015-11-01',Assumptions(),None)
    assert v['fair'] is v['margin'] is v['buy'] is None
    assert v['verdict']=='暂不估值' and not v['scenarios']
    assert not v.get('derivation')


def test_cagr_display_is_not_the_capped_feature():
    data=market.load('NVDA')
    r=evaluate(data,'2026-03-01',Assumptions(),None)
    y=r['history']
    actual=100*((y[-1]['revenue']/y[-4]['revenue'])**(1/3)-1)
    assert actual>50 and r['metrics']['cagr']==pytest.approx(actual)
    assert learning.features(y)[0]==.5


@pytest.fixture
def example():
    return {'price':92.79,'fair':31.59,'buy':23.69,'currency':'USD','scenarios':[{'value':22}],
            'verdict':'等待价格','warnings':[]}


def test_scenario_amount_threshold_separation_and_hallucination_filter(example):
    answer=research.scenario(example,'如果股价下跌 30%，判断会改变吗？')
    assert '64.95 USD' in answer and '仍为「等待价格」' in answer
    assert '内在价值 31.59 USD，估值参考价 23.69 USD' in answer
    assert '变为「买入候选」' in research.scenario(example,'如果股价跌至 20 呢？')
    assert '变为「重点核查」' in research.scenario(example,'跌到23')
    assert '变为「继续观察」' in research.scenario(example,'涨到30')
    assert '无' in research.scenario(example,'股价下跌100%')
    assert '情景价' not in research.scenario(example,'营收下跌 30% 怎么看？')
    assert '情景价' not in research.scenario(example,'利润率降至10%怎么买？')
    unsafe='股价最终变成62.05美元。买入线是31.59美元。立即买入。请跟踪客户留存[1]。[9]'
    assert research.grounded_explanation(unsafe,example,1)=='请跟踪客户留存[1]。'


def test_combined_operating_and_price_scenario():
    r=research.report('AAPL','2016-04-28',Assumptions(),None)
    answer=research.scenario(r,'如果未来五年利润不增长，股价跌至20呢')
    zero=research.report('AAPL','2016-04-28',Assumptions(growth=0,price=20),None)
    assert '年增速 0%' in answer and '20.00 USD' in answer
    assert f'内在价值 {zero["fair"]:.2f}' in answer
    assert zero['verdict'] in answer
