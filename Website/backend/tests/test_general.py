"""Coverage for non-featured listings, sector-specific evidence and learning."""
import json

import pytest

from backend import app, common, discovery, guidance, insight, learning, market, profiles, research, sources
from backend.valuation import Assumptions,evaluate,decision


def test_lookup_distinguishes_markets_and_codes(monkeypatch):
    monkeypatch.setattr(sources,'search_names',lambda s:[
        dict(symbol='2330.TW',company='Taiwan Semiconductor Manufacturing Company'),
        dict(symbol='2330.T',company='Another company'),
        dict(symbol='23301.HK',company='Not the requested code')])
    matches=app.find('2330')
    codes={x['symbol'] for x in matches}
    assert {'2330.TW','2330.T'}<=codes and '23301.HK' not in codes
    for name,symbol in [('SH600519','600519.SS'),('600519.SH','600519.SS'),('sz000651','000651.SZ'),
                        ('港股 00700','0700.HK'),('北交所:920002','920002.BJ'),('920002','920002.BJ'),
                        ('万达轴承','920002.BJ'),('NASDAQ:MU','MU'),('BRK.B','BRK-B'),
                        ('HKEX:388','0388.HK'),('2330.TW','2330.TW'),('NESN.SW','NESN.SW')]:
        assert app.find(name)[0]['symbol']==symbol
    assert profiles.profile_path('VOLV-B.ST')=='quote/sto/VOLV.B'
    assert profiles.profile_path('NESN.SW')=='quote/swx/NESN'
    assert not market.exchange('123456.INVALID')


def test_name_discovery_uses_live_equity_sources(monkeypatch):
    def fetch(url,**kw):
        if 'gtimg.cn' in url:
            return ('v_hint="us~mu.oq~\\u7f8e\\u5149\\u79d1\\u6280~mgkj~GP^us~etf.n~基金ETF~jj~GP"').encode()
        if 'yahoo.com' in url:
            return json.dumps(dict(quotes=[
                dict(quoteType='EQUITY',symbol='NESN.SW',longname='Nestlé S.A.'),
                dict(quoteType='ETF',symbol='XLK',longname='Not an issuer'),
                dict(quoteType='EQUITY',symbol='../FILE',longname='Invalid')])).encode()
        raise OSError('unavailable')
    monkeypatch.setattr(sources,'fetch',fetch)
    sources._search.cache_clear()
    try:
        assert sources.search_names('美光科技')==[dict(symbol='MU',company='美光科技')]
        assert sources.search_names('NESTLE')==[dict(symbol='NESN.SW',company='Nestlé S.A.')]
    finally:
        sources._search.cache_clear()


def test_name_discovery_has_sina_equity_fallback(monkeypatch):
    def fetch(url,**kw):
        if 'gtimg.cn' in url or 'eastmoney.com' in url:
            raise OSError('unavailable')
        return 'var suggestvalue="台积电,41,tsm,tsm,台积电,,台积电,99,1,ESG,,,";'.encode('gb18030')
    monkeypatch.setattr(sources,'fetch',fetch)
    monkeypatch.setattr(market,'companies',lambda: {'TSM':{}})
    sources._search.cache_clear()
    try:
        assert sources.search_names('台积电')==[dict(symbol='TSM',company='台积电')]
    finally:
        sources._search.cache_clear()


def test_learning_uses_new_issuer_but_not_duplicate_class_or_snapshot(tmp_path,monkeypatch):
    raw=market.load('AAPL')
    monkeypatch.setattr(market,'STORE',tmp_path)
    for ticker,dated in [('NEW-A',True),('NEW-B',True),('NEWC',False)]:
        common.dump(tmp_path/(ticker+'.json'),dict(raw,symbol=ticker,pointInTime=dated))
    rows=learning.samples()
    assert len(rows)>3 and {r['ticker'] for r in rows}=={'NEW-A'}
    assert len(rows)==len({r['target'] for r in rows})
    assert all(r['origin']<r['outcome'] for r in rows)


def test_related_filings_require_the_same_security_or_issuer(monkeypatch):
    profile=dict(name='New group',isin='ZZ0000001234',website='new.example')
    candidates={'NEW':dict(name='New group',website='different.example',url='wrong'),
                'NX.TO':dict(name='New Group',website='new.example',url='right')}
    monkeypatch.setattr(sources,'search_names',lambda _: [dict(symbol=t,company=p['name']) for t,p in candidates.items()])
    monkeypatch.setattr(profiles,'gather_profile',lambda t,**_:candidates[t])
    monkeypatch.setattr(discovery,'documents',lambda t:([dict(title='Quarterly filing',kind='filing',url=t)],None))
    docs,alt=discovery.related_disclosures('NXY.OTC',profile)
    assert alt['symbol']=='NX.TO' and docs[0]['via']=='NX.TO' and docs[0]['url']=='NX.TO'
    candidates['NX.TO']['name']='New Group Bank'
    assert discovery.related_disclosures('NXY.OTC',profile)==([],None)
    candidates['NEW']['isin']=profile['isin']
    assert discovery.related_disclosures('NXY.OTC',profile)[1]['matched']=='ISIN'


def test_investor_call_and_industry_specific_guidance(monkeypatch):
    monkeypatch.setattr(sources,'today',lambda:'2026-12-20')
    monkeypatch.setattr(sources,'read',lambda url:'''<title>Test (AMS:ABC) Earnings Call</title>
        <div><a href="/quote/ams/ABC/transcripts/131-q3-2026-tu-q-a/">Q&amp;A only</a>Dec 3, 2026</div>
        <div><a href="/quote/ams/ABC/transcripts/155-q3-2026-investor-call/">Investor Call</a>Nov 6, 2026</div>''')
    call=sources.latest_call('ABC.AS')
    assert call['filed']=='2026-11-06' and '155-q3' in call['url']
    rows,_=guidance.release_html('''<p>The company is providing updated guidance for 2027:</p>
        <p>• Domestic same-store sales growth of 3% to 4%.</p><p>• New restaurants to increase by 15%.</p>
        <p>• Analyst consensus revenue of $2.5 billion.</p>
        <p>Other business.</p><p>Rent growth of 4%.</p>''')
    assert {r['metric'] for r in rows}=={'同店销售','门店扩张'}
    assert all(r['period']=='2027 财年' and not r.get('salesRange') for r in rows)


def test_ratios_compare_positive_historical_multiples_and_reject_stale(monkeypatch):
    labels=[['Fiscal Year','Current','FY 2025','FY 2024','FY 2023','FY 2022'],
            ['Period Ending','Dec 18, 2026','Dec 31, 2025','Dec 31, 2024','Dec 31, 2023','Dec 31, 2022'],
            ['PB Ratio','2.4','1.8','2.2','-6','2'],
            ['Return on Equity (ROE)','8.8%','9%','4.1%','-10%','-']]
    table=''.join('<tr>'+''.join('<td>'+cell+'</td>' for cell in row)+'</tr>' for row in labels)
    monkeypatch.setattr(sources,'today',lambda:'2026-12-20')
    monkeypatch.setattr(sources,'read',lambda url:'<title>New (NEW) Ratios</title><table>'+table+'</table>')
    ratios=sources.ratios('NEW')
    view=insight.relative(dict(ratios=ratios,specialty='银行'))
    assert view['metrics'][0]['median']==2 and '高 20.0%' in view['text']
    assert view['metrics'][1]['median']==4.1
    monkeypatch.setattr(sources,'today',lambda:'2027-02-10')
    assert sources.ratios('NEW') is None


@pytest.mark.parametrize('industry,kind',[('Banks - Regional','银行'),('Insurance - Life','保险'),
                                          ('REIT - Industrial','地产信托'),('Capital Markets','金融服务')])
def test_special_business_cannot_get_ordinary_dcf(industry,kind):
    data=market.load('AAPL')
    data.update(symbol='UNSEEN',financial=profiles.specialty(dict(industry=industry,sector='Financials'),{}))
    r=evaluate(data,common.today(),Assumptions(price=.01),None)
    assert r['specialty']==kind and r['fair'] is None and r['buy'] is None and not r['scenarios']
    assert decision(r)['action']=='暂不估值' and decision(r)['title'].startswith('暂不买入')


def test_unverified_industry_does_not_use_featured_notes(monkeypatch):
    raw=market.load('AAPL')
    monkeypatch.setattr(research,'gather_profile',lambda issuer: {})
    monkeypatch.setattr(research.market,'acquire',lambda symbol,refresh=False: dict(raw,symbol=symbol,financial=False))
    monkeypatch.setattr(research.market,'companies',lambda: {'NEWCO':{}})
    data,info=research.company('NEWCO')
    assert data['unverifiedIndustry'] and not info['profile'].get('sector')


def test_unadjusted_share_basis_cannot_create_per_share_growth():
    from backend import fundamentals
    data=dict(symbol='AAPL',pointInTime=False,cumulative=False,priceBasis='新浪财经 · 未复权',quarterRows=[])
    years=[dict(end='2024-12-31',shares=100,fcf=100),dict(end='2025-12-31',shares=120,fcf=110)]
    current=dict(end='2025-12-31',filed='2026-01-30',fcf=110,profit=10)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(fundamentals,'supplement',lambda symbol: {})
        result=fundamentals.assess(data,common.today(),[],years,current,{})
    assert result.get('annual',{}).get('perShare') is None


def test_bank_partial_answers_and_sourced_foreign_financials_without_a_price():
    snap=sources.summary(dict(end='2026-09-30',profit=190,interest=250,provision=40),
                         dict(profit=150,interest=245,provision=20),'USD','Q3 单季','https://example.com/f')
    web=dict(overview=snap,specialty='银行',day='2026-12-18',checked='2026-12-18 12:00',
             financial=False,guidance=[],gaps=[],documents=[],name='New Bank')
    r=research.limited_report('ZZZ',web)
    result=research.limited_answer(r,'这家公司现在值得买吗？','')
    assert result['case'].startswith('暂不买入') and '贷款损失拨备' in result['answer']
    assert result['sources'][0]['url']==snap['url'] and 'calculation' not in result
    assert '保险'==sources.summary(dict(end='2026-09-30',premiums=10,profit=1),{},'CNY','FY','link')['specialty']


def test_generic_outlook_tracks_business_changes_not_symbol():
    q=dict(end='2026-09-30',yoy=dict(revenue=7,ocf=-13))
    latest=dict(end='2025-12-31',revenue=110,inventory=49,profit=9)
    r=dict(history=[dict(end='2024-12-31',revenue=100,inventory=33),latest],
           current=dict(end=q['end'],profit=12,fcf=4),checks=dict(quarters=[q]),
           profile=dict(industry='Semiconductors'),metrics=dict(capexRatio=20))
    outlook,evidence,watch=insight.drivers(r)
    assert '回款' in outlook and '库存' in outlook and '-13.0%' in evidence and '存货' in watch
    q['yoy']['ocf']=21
    assert '同步增长' in insight.drivers(r)[0]
    r['current']['profit']=-5
    assert '亏损' in insight.drivers(r)[0]
