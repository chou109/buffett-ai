"""Network discovery contracts, using only temporary files and small synthetic disclosures."""
from datetime import datetime
import json
import time
from unittest.mock import Mock

import pytest

from backend import common, discovery, fundamentals, guidance, market, profiles, research, sources
from backend.valuation import Assumptions


def sample():
    url='https://www.sec.gov/Archives/edgar/data/1/012/ex99.htm'
    rows=[dict(metric='营收',period=period,filed='2026-12-08',salesRange=values,url=url,source='8-K',
               excerpt='net revenue',numeric=True) for period,values in [('2026 Q4',[3000,3100]),('2026 财年',[10260,10360])]]
    return dict(day='2026-12-19',checked='2026-12-19 10:25',stamp=time.time(),retry=False,financial=True,
                industry=dict(title='Sample',metrics={'Profit Margin':'8.3%'},count=11,peers=[],
                              checked='2026-12-19',url='https://stockanalysis.com/stocks/industry/sample/'),
                guidance=rows,documents=[dict(kind='release',url=url,title='8-K',filed='2026-12-08')],gaps=[],facts=[])


def test_outlook_table_keeps_quarter_distinct_from_full_year():
    html="""<h3>Q4 FY27 Guidance</h3><table><tr><td>Revenue</td><td>$12.14 - $12.29 billion</td></tr></table>
        <h3>Full Year FY27 Guidance</h3><table><tr><td>Revenue</td><td>$46.25 - $46.40 billion</td></tr></table>
        <h3>Three months ended November</h3><table><tr><td>Revenue</td><td>$18.11 billion</td></tr></table>"""
    result,_=guidance.release_html(html)
    assert [(v['period'],v['salesRange']) for v in result]==[('2027 Q4',[12140,12290]),('2027 财年',[46250,46400])]


def test_text_guidance_and_context_only_apply_to_adjacent_bullets():
    text="""<p>Outlook for the fourth quarter of fiscal 2027:</p>
            <p>• Revenue is expected to be $130.0 billion, plus or minus 3%.</p>
            <p>• The company expects gross margin of 72%.</p>
            <p>We expect cash flow to improve by 3%.</p>"""
    rows,_=guidance.release_html(text)
    assert rows[0]['metric']=='营收' and rows[0]['estimate']==[130000,3]
    assert rows[0]['period']=='2027 Q4' and rows[-1]['period']==''
    assert 'salesRange' not in rows[0]


def test_expense_not_revenue_and_only_full_company_usd_range():
    line=guidance.guidance_line('On expense, we expect the fourth quarter to be $27.5 billion, including revenue-related expenses.')
    assert line['metric']=='费用'
    assert guidance.guidance_line('公司预计2027年营业利润增长12%。')['metric']=='盈利能力'
    assert guidance.guidance_line('We expect fourth quarter NII of $25 billion.')['metric']=='净利息收入'
    for bad in ['Gross margin','Services revenue','International revenue','Operating income','Subscription revenue']:
        assert not guidance.revenue_range(bad+' $3.11 to $3.2 billion')
    assert not guidance.revenue_range('Revenue $2...5 to $5 billion')
    assert not guidance.revenue_range('Revenue $5 million to $6 billion')


@pytest.mark.parametrize('text',[
    'Profitability $0.7 billion operating income in Q3 and we maintained momentum on many projects.',
    'Last quarter revenue exceeded our guidance of $4 billion.',
    'Analysts expect 2027 revenue of $2 billion.',
    'We withdraw our revenue guidance of $2 billion for 2027.',
    'Our previous forecast for revenue was $2.1 billion in Q2.',
    'The company reported 2026 revenue growth of 15%, above our guidance.',
    'We expect the additional week to contribute $500 million to FY27 revenue.',
    '公司此前预计今年收入增长10%。'])
def test_no_historical_or_third_party_guidance(text):
    assert not guidance.guidance_line(text)


def test_call_excludes_analysts_and_questions():
    html="""<main><div><div>C. Doe</div><div>Chief Executive Officer</div>
            <p>We expect 2027 revenue to grow 12%.</p></div>
            <div><div>A. Roe</div><div>Equity Analyst</div><p>We expect revenue of $3 billion.</p></div>
            <div><div>D. Doe</div><div>CFO</div><p>We expect 2028 net income of $1 billion.</p></div></main>"""
    rows=guidance.call_html(html)
    assert len(rows)==1 and rows[0]['speaker'].startswith('C. Doe')


def test_range_can_downgrade_model_without_rewriting_dcf():
    def compare(data):
        out={'issues':[],'quarters':[]}
        fundamentals.online_checks(out,data,'2026-12-19',[dict(end='2026-02-01',revenue=11102.6)],
                                   dict(filed='2026-12-08',end='2026-11-01'),dict(margin=15,predicted=11))
        return out
    data=dict(online=sample(),base='USD',pointInTime=True)
    result=compare(data)
    assert result['online']['comparison']['high']==pytest.approx(-6.69,abs=.01)
    assert '指引上限' in result['issues'][0] and '6.7 个百分点' in result['online']['analysis'][0]
    for updated in [dict(priorDocuments='昨天'),dict(financial=False),dict(guidance=sample()['guidance'][1:])]:
        assert 'comparison' not in compare(dict(data,online={**sample(),**updated}))['online']
    assert 'comparison' not in compare(dict(data,base='CNY'))['online']
    data['online']['guidance'][1]['url']='https://example.org/'
    assert 'comparison' not in compare(data)['online']


def test_dated_report_never_loads_live_materials(monkeypatch):
    spy=Mock(side_effect=AssertionError('history read live material'))
    monkeypatch.setattr(discovery,'saved',spy)
    r=research.report('AAPL','2024-11-20',Assumptions(),None)
    assert 'online' not in r['checks']
    spy.assert_not_called()


def test_answer_and_ai_context_use_same_public_records(monkeypatch):
    web=sample()
    web.update(day=common.today())
    monkeypatch.setattr(discovery,'saved',lambda ticker:web)
    r=research.report('AAPL',common.today(),Assumptions(),None)
    result=research.operating_answer(r,'最新财报、管理层指引和行业对比支持当前判断吗？')
    assert result['verified'] and '102.60 至 103.60' in result['answer'] and '11 家' in result['answer']
    assert web['industry']['url'] in {s['url'] for s in result['sources']}
    assert research.operating_context(r)['联网研究']['guidance']==web['guidance']


def test_only_one_job_per_symbol_and_cache_retry(monkeypatch,tmp_path):
    monkeypatch.setattr(discovery,'ROOT',tmp_path)
    monkeypatch.setattr(discovery,'ACTIVE',{})
    pool=Mock()
    monkeypatch.setattr(discovery,'POOL',pool)
    monkeypatch.setattr(discovery,'collect',lambda *a:sample())
    assert discovery.start('AAPL')['phase']
    assert discovery.start('AAPL',True)['phase']
    pool.submit.assert_called_once()
    discovery._run('AAPL')
    assert discovery.start('AAPL')['result']['financial']
    discovery.start('AAPL',True)
    pool.submit.assert_called_once()
    old=discovery.saved('AAPL')
    common.dump(tmp_path/'AAPL.json',dict(old,stamp=time.time()-1800,retry=True))
    assert discovery.start('AAPL')['phase'] and pool.submit.call_count==2
    for key in ('../AAPL','https://somewhere.invalid','AA..PL','UNKNOWN000999','0000000.HK'):
        with pytest.raises(ValueError):
            discovery.start(key)


def test_failed_refresh_preserves_original_source_dates(monkeypatch,tmp_path):
    monkeypatch.setattr(discovery,'ROOT',tmp_path)
    monkeypatch.setattr(discovery,'ACTIVE',{})
    monkeypatch.setattr(discovery,'collect',lambda *a:dict(financial=False,documents=[],facts=[],guidance=[],industry=None,gaps=[],retry=True))
    old=sample()
    common.dump(tmp_path/'CRM.json',old)
    discovery._run('CRM')
    result=discovery.saved('CRM')
    assert result['priorDocuments']==old['checked'] and result['priorIndustry']
    assert result['documents']==old['documents'] and result['retry']


def test_older_snapshot_does_not_overwrite_existing_financials(monkeypatch,tmp_path):
    monkeypatch.setattr(market,'STORE',tmp_path)
    previous=dict(reports=[dict(end='2026-09-30')],prices=[['2026-12-18',170]],pointInTime=True)
    common.dump(tmp_path/'MSFT.json',previous)
    monkeypatch.setattr(market,'acquire',lambda *a,**kw:dict(previous,reports=[dict(end='2026-06-30')]))
    assert not discovery.financials('MSFT',None)
    assert market.load('MSFT')==previous


def test_bank_summary_preserves_real_fields_without_dcf(monkeypatch):
    raw=[dict(end='2025-09-30',period='Q3',profit=900,interest=1400),
         dict(end='2026-09-30',period='Q3',profit=990,interest=1450,provision=50)]
    monkeypatch.setattr(market,'stockanalysis',lambda *args,**kwargs:(raw,'USD',['income-table']))
    result=sources.income_summary('JPM')
    assert '银行' in result['note'] and result['rows'][-1]['yoy']==pytest.approx(10)
    assert 'capex' not in str(result) and 'buy' not in result


def test_local_peers_drop_dual_counter_stale_and_negative(monkeypatch):
    now=int(datetime.now(common.HKT).timestamp())
    def row(code,pe,title='相同行业',stamp=now):
        return dict(f12=code,f13=116,f14=code,f100=title,f115=pe,f124=stamp)
    rows=[row('00700',10),row('80700',9),row('00003',8),row('00004',11),row('00005',30),row('00006',-1),
          row('00007',5,'其他行业'),row('00011',20,stamp=now-86400)]
    monkeypatch.setattr(sources,'read',lambda url:json.dumps({'data':{'total':len(rows),'diff':rows}}))
    group=sources.local_peers('0700.HK')
    assert group['pe']==10 and group['count']==3 and group['median']==11


def test_issuer_suffixes_and_spoofed_profile(monkeypatch,tmp_path):
    assert profiles.profile_path('005930.KS')=='quote/krx/005930'
    assert profiles.profile_path('0700.HK')=='quote/hkg/0700'
    assert profiles.profile_path('BRK-B')=='stocks/brk-b'
    assert not market.exchange('abc.invalid')
    monkeypatch.setattr(profiles,'DATA',tmp_path)
    monkeypatch.setattr(profiles,'fetch',lambda *a,**kw:'<title>Beta (BETA) Company Profile</title><p>'+'business '*20+'</p>')
    with pytest.raises(ValueError,match='证券代码'):
        profiles.gather_profile('ALPHA',True)
    monkeypatch.setattr(profiles,'fetch',lambda *a,**kw:'<title>SAP (SAP) Company Profile</title><p>'+'company '*18+'</p>')
    with pytest.raises(ValueError,match='交易所'):
        profiles.gather_profile('SAP.DE',True)


def test_regional_pdf_date_units_and_ytd_do_not_mix():
    text='2026 年第三季度报告 本报告期 本报告期比上年同期增减 年初至报告期末 营业收入（元） 48,676,524,908.00 -8.62% 151,808,907,767.00 -1.77%'
    r=guidance.quarterly_sales(text)
    assert r['end']=='2026-09-30' and r['value']==pytest.approx(48676.524908)
    assert not guidance.quarterly_sales(text.replace('（元）','（万元）'))
    hk='Three months ended September 30, 2026 September 30, 2025 Year-over-year change (RMB in millions) Revenue 107,239.5 113,120.7 -5.2%'
    assert guidance.quarterly_sales(hk)['value']==107239.5
    assert not guidance.quarterly_sales(hk.replace('Three months','Nine months'))
    assert not guidance.quarterly_sales(hk.replace('-5.2%','5.2%'))


def test_conflicting_original_filing_stops_quote(monkeypatch):
    r=research.report('0700.HK',common.today(),Assumptions(),None)
    web=sample()
    web['day']=common.today()
    web['documents'][0]['sales']=dict(value=1,currency=r['base'],end=r['checks']['quarters'][-1]['end'],page=3,yoy=2)
    monkeypatch.setattr(discovery,'saved',lambda ticker:web)
    updated=research.report('0700.HK',common.today(),Assumptions(),None)
    assert updated['checks']['sourceMismatch'] in updated['blockers']
    assert updated['fair'] is None and updated['buy'] is None


def test_qa_commentary_cannot_become_formal_guidance():
    doc={}
    html="""<main><div><div>Research Desk</div><div>Analyst</div><p>We expect revenue of $9 billion in Q4.</p></div>
        <div><div>M. Smith</div><div>President</div><p>We expect revenue to grow by 15% in the next fiscal year.</p></div></main>"""
    assert not guidance.call_html(html,doc)
    assert len(doc['remarks'])==1 and doc['remarks'][0]['speaker'].startswith('M. Smith')
    assert not guidance.guidance_line('Third quarter revenue of $47 billion was higher than our guidance.')


def test_public_index_drops_old_and_recognizes_fiscal_year_spanning_two_years(monkeypatch):
    monkeypatch.setattr(sources,'today',lambda:'2026-12-19')
    pages="""<p><span>Q4 1986 - Annual report</span>Apr 29, 1987</p>
        <p><span>Q2 26/27 - Quarterly report</span>Oct 30, 2026</p>
        <p><span>Q3 2026 Investor Call - Earnings release</span>Oct 14, 2026</p>"""
    monkeypatch.setattr(sources,'read',lambda url:pages)
    docs=sources.public_filings('SAP.DE')
    assert {d['filed'] for d in docs}=={'2026-10-30','2026-10-14'}


def test_issuer_directory_can_identify_new_listing(monkeypatch,tmp_path):
    registry={'ABC':{'CIK':'0000000009'}}
    monkeypatch.setattr(market,'CACHE',tmp_path)
    monkeypatch.setattr(market,'companies',lambda:registry)
    rows=dict(fields=['cik','name','ticker','exchange'],data=[[1,'New Co','NEWCO','Nasdaq'],[2,'Conflict','ABC','NYSE']])
    fetch=Mock(return_value=json.dumps(rows))
    monkeypatch.setattr(market,'fetch',fetch)
    market.update_directory.cache_clear()
    market.update_directory('2026-12-19')
    market.update_directory('2026-12-19')
    assert registry['NEWCO']['CIK']=='0000000001' and registry['ABC']['CIK']=='0000000009'
    fetch.assert_called_once()
    market.update_directory.cache_clear()
