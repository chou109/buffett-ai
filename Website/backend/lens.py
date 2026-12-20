"""Source-linked historical lessons and their conditional application to a report."""
from .common import today
from . import insight

LETTERS='https://www.berkshirehathaway.com/letters/'
# Year, page (0 for HTML), passage anchor, historical summary and the question it raises.
CASES={
    'owner':(1986,0,'owner earnings','股东盈余',
        '巴菲特从会计盈利出发，加回部分非现金费用，再扣除维持竞争力和业务规模所需的资本投入，必要时还要考虑新增营运资金。',
        '把维持业务的开支与扩张投入分开后，股东能持续拿走多少现金？'),
    'discount':(1992,0,'discounted at an appropriate interest rate','现金流折现',
        '巴菲特引用约翰·伯尔·威廉斯的估值方法，把企业余下寿命内预计流入和流出的现金，按合适的利率折算到今天。',
        '现金流有多可靠，折现率变动会让估值变化多少？'),
    'margin':(1992,0,'margin of safety','安全边际',
        '巴菲特在讨论折现估值时强调，估算价值只略高于价格，留给判断错误的余地就太小。',
        '如果增长低于预期，今天的价格还能留下多少余地？'),
    'circle':(1996,0,'circle of competence','能力圈',
        '巴菲特认为投资者只需评估自己能理解的企业，关键在于知道判断的边界。',
        '如果产品和竞争格局持续变化，我们有把握估计几年后的盈利吗？'),
    'candy':(2007,6,'See’s Candy','喜诗糖果',
        '喜诗在销量增长有限的市场里增加了利润，扩张所需的额外资本却很少。巴菲特看重这种把利润留给股东的能力。',
        '品牌能否支持提价，同时守住销量和回款，避免把大部分利润再投进去？'),
    'capital':(2007,7,'FlightSafety','飞安公司',
        '飞安公司的客户重视培训质量，但增长还得持续购入模拟器。巴菲特把新增利润和为此追加的资本放在一起比较。',
        '扩张带来的现金增量，能否覆盖设备更新、折旧和资金成本？'),
    'shoes':(2007,8,'Dexter','德克斯特鞋业',
        '巴菲特复盘 1993 年收购时承认，他高估了竞争优势的持久性。以伯克希尔股票支付又放大了损失。',
        '如果品牌溢价或渠道优势消失，留下的资产和客户关系还能创造多少现金？'),
    'ibm':(2011,6,'IBM','IBM',
        '巴菲特用 IBM 解释回购价格如何影响剩余股东的持股比例，同时强调未来盈利才是投资成败的主要因素。',
        '总利润是否增长，股数减少能否持续提升每股盈利？'),
    'apple':(2020,5,'We began buying Apple','苹果',
        '巴菲特回顾了伯克希尔主要账户自 2016 年末开始投资苹果的过程，解释苹果回购如何提高剩余股东的持股比例。',
        '回购后股数是否真正下降，每股现金流的增长有多少来自经营改善？'),
    'apple_profit':(2021,5,'repurchases did the job','苹果的留存利润',
        '巴菲特区分伯克希尔收到的苹果股息和按持股比例享有的盈利，并说明苹果如何把部分留存利润用于回购。',
        '回购投入能否持续增加每股价值？'),
    'coke':(2022,3,'Coca-Cola','可口可乐',
        '巴菲特回顾了伯克希尔持有可口可乐期间现金股息的长期增长。持续盈利让早年的一笔投资多年后仍能贡献更多现金。',
        '未来分红能否由真实经营现金流承担，提价之后还有多少人继续购买？'),
    'japan':(2024,10,'Japanese Investments','日本五大商社',
        '巴菲特在信中介绍五家日本商社的业务和资本配置，并在下一页说明伯克希尔如何用日元负债平衡货币风险。',
        '分红、再投资与融资成本合起来看，股东实际留下了什么？')
}
DIRECT={'KO':'coke','AAPL':'apple','IBM':'ibm'}
# Forward hypotheses and falsification tests, authored for this tool, never presented as quotes.
OUTLOOK={
    'AAPL':('增量更依赖老用户换机和服务变现。回购能提高每股收益，但不能长期弥补产品需求转弱。',
            '若连续两个财季产品收入同比下滑，且服务毛利增量补不回产品毛利缺口，下调每股现金流增速。'),
    'KO':('长期增长主要看提价和产品组合。若销量稳定，浓缩液与授权业务可以把更多利润转成现金分红。',
          '若连续两个季度提价为正、全球单箱销量却同比下降，重新评估品牌定价权。若年度分红超过自由现金流，复核分红可持续性。'),
    '600519.SS':('增长更依赖高端白酒的真实动销、出厂价和直营渠道占比。经销商囤货造成的收入增长不宜外推。',
                  '若核心产品批发价持续低于经销商进货成本，且连续两个季度销售收现同比下降，先下调增长预期。'),
    '000858.SZ':('核心单品的终端售价与经销商回款决定复苏质量。先消化库存，销量改善才可能变成自由现金流。',
                  '若合同负债与销售收现同时连续两个季度同比下滑，或批发价持续低于经销成本，延后复苏假设。'),
    '0700.HK':('游戏和广告能否把用户时长转化为新增毛利，将决定算力投资后的现金回报。支付与企业服务还要看利润率。',
               '若连续两期资本开支增速高于经营现金流增速，且广告或游戏毛利率下降，下调现金流恢复预期。'),
    '9988.HK':('电商补贴与云基础设施建设会争夺现金。商家变现和云业务利润能否覆盖两项投入，决定现金流何时恢复。',
               '若云收入增长但云业务利润率连续两季走低，同时零售业务现金回报未改善，延后现金流转正预期。'),
    'MSFT':('云服务和企业软件的续费、提价是主要增长来源。新增算力必须产生足够毛利，才能消化设备折旧。',
            '若云毛利率连续两个季度同比下滑且资本开支仍快于经营现金流增长，降低现金流增速。'),
    'GOOGL':('搜索广告仍是现金来源，新增算力和云业务会改变现金回报。关键在于生成式搜索能否维持每次查询的变现效率。',
             '若搜索广告增速连续两个季度放缓、获客成本占广告收入比重上升，同时算力支出加速，重算利润率。'),
    'NVDA':('推理需求扩张和软件生态是增量来源。客户转用自研芯片，或采购由短缺转为消化库存，都会压低定价能力。',
            '若连续两季库存增速高于收入增速、毛利率同时同比下降，将增长假设向下修正。'),
    'TSLA':('汽车端需要销量与单车利润共同改善，储能可以提供新利润。未兑现的自动驾驶收入不计入单独溢价。',
            '若剔除积分后的汽车毛利率和单车销售收入连续两个季度同比下滑，且储能毛利增量不足以补回，下调估值。'),
    'ADBE':('创意工具能否保住续订、生产力工具能否拉动新增订阅，决定了未来现金流。要看生成式功能带来的付费增量能否覆盖获客和算力成本。',
            '若经营现金流连续两季同比下降，需下调增长预期。另查数字媒体净新增 ARR，缺失时保留疑问。'),
    'COST':('会员续费支撑低加价率，增量来自开店和会费增长。新店需要维持成熟门店的周转效率。',
            '若续费率连续两季同比下降，同时剔除汇率和油价后的同店客流转负，重新评估会员黏性。'),
    'MCD':('租金和加盟费增长取决于加盟商的单店回报。菜单提价若损害客流，门店扩张很难弥补。',
           '若同店销售仅靠提价维持且客流连续两季下降，重新评估单店现金流。'),
    'PG':('品牌提价能否保住销量决定利润率。零售商自有品牌会直接影响货架份额。',
          '若有机销量与市场份额连续两季同时下降，调低定价权假设。'),
    'PEP':('食品与饮料的渠道协同有助于吸收成本。未来增长需要零食销量和饮料单价共同支撑。',
           '若两大业务的销量连续两季同比收缩，且毛利率没有改善，降低增长预期。'),
    'WMT':('供应链规模和履约效率决定低价模式能否维持。电商与门店共享库存有机会提高周转速度。',
           '若存货连续两季增速高于收入，且美国同店客流下降，先下调周转和利润率假设。'),
    'SBUX':('门店现金回报取决于订单量恢复能否覆盖工资和租金，扩店只能放大单店经营成果。',
            '若同店交易量和门店经营利润率连续两季同比下降，暂缓外推新店贡献。'),
    'NKE':('新品原价售出和批发渠道恢复是利润修复的前提。靠打折清库存的收入难以持续。',
           '若存货增速连续两季快于销售，毛利率同步下降，降低品牌溢价预期。'),
    'AMZN':('云业务增长和零售履约提效需要先覆盖数据中心与物流投入。现金流改善取决于新增资产的利用率。',
            '若云业务经营利润增量连续两期落后于新增折旧，同时零售利润率回落，推迟自由现金流恢复时间。'),
    'META':('广告单价和展示量共同决定收入，新增推荐算力只有提高广告变现效率才能覆盖持续支出。',
            '若广告单价和每位用户收入连续两季同比下滑，同时资本开支上升，下调新增算力回报。'),
    'HD':('专业承包商复购和大额订单决定家装周期复苏强度，库存周转决定利润能否转成现金。',
          '若大额订单与同店交易量持续同比收缩，且库存周转变慢，延后周期复苏假设。'),
    'JNJ':('新药与医疗器械需要接替专利到期产品，诉讼支出会影响可分配现金。',
           '若新产品销售增量连续两季不足以抵消到期药物的收入损失，下调中期增长预期。'),
    'XOM':('低成本储量与维持产量所需的投入决定跨周期回报，单年高油价不能作为常态。',
           '若产量持平却需要持续增加上游投资，先按更高的维持性资本开支重新测算。'),
    'DIS':('流媒体盈利和乐园客流是主要经营变量。内容投入需要通过订阅、授权和线下消费反复回收。',
           '若流媒体提价伴随订户流失且乐园人均消费下滑，复核内容资产的回收周期。'),
    'V':('跨境交易和支付笔数推动网络收入，手续费率能否稳定决定新增交易的利润贡献。',
         '若支付量增长但净收入增速持续落后，同时客户激励占比上升，下调费率假设。'),
    'IBM':('软件续费和咨询订单兑现决定增长，收购和回购都要用每股现金回报检验。',
           '若软件续约走弱、股数减少而每股自由现金流连续两个财年下降，降低资本配置评价。'),
    'INTC':('制造转型依赖新工艺良率、产线利用率和外部订单。产能回报改善前，资本开支会继续挤压现金。',
            '若代工经营亏损连续两季扩大且毛利率未恢复，推迟正常盈利时间。'),
    'NFLX':('会员提价和广告收入能否覆盖内容现金支出，决定新增收入能留下多少现金。',
            '若内容现金支出连续两期快于收入增长，且付费留存走弱，下调长期现金转化率。'),
    'ORCL':('云合同转化为收入的速度必须赶上机房扩建。传统数据库的续约现金流承担了部分扩张压力。',
            '若剩余履约义务上升而现金回款持续落后，且租赁承诺继续增加，延后现金回报预期。'),
    '7203.T':('混动汽车的单车盈利可以支持电动化投入。汽车制造与消费金融需要分别评估现金需求。',
              '若销量上升但剔除汇率后的汽车分部利润连续两季下降，先下调单车盈利假设。')
}
OUTLOOK.update({
    '1211.HK':('出口和海外本地生产有机会扩大销量，利润取决于供应链节省的成本能否超过终端降价和扩产折旧。',
               '若汽车销量增加但单车毛利连续两期同比下降，同时库存天数增加，下调扩张回报。'),
    '300750.SZ':('动力电池看装车量和每度电的毛利，储能看产能利用率。材料价格下行会压低名义收入，需同步观察出货量。',
                  '若出货量增长而单位电量毛利与经营现金流连续两期下降，重算新增产能的现金回报。'),
    '1810.HK':('手机与互联网服务提供现金，汽车业务决定新增资本的回报。整车规模扩大要伴随单车亏损收窄。',
               '若汽车交付增加但单车毛利持续下降，同时手机业务毛利率走低，延后整体现金流改善预期。'),
    '3690.HK':('外卖平台需要用配送密度降低履约成本。只有补贴收缩后订单仍能留存，市场份额才会带来现金回报。',
               '若核心本地商业连续两期经营亏损，且减少补贴后订单量明显下滑，不再假设短期利润修复。'),
    '000333.SZ':('海外家电和楼宇业务可以贡献增量，自动化投入要通过更快周转和更高毛利来收回。',
                  '若连续两期存货和应收账款增速均高于收入，且经营现金流下降，降低增长质量评价。'),
    '000651.SZ':('空调更新需求决定销量，分红可持续性取决于经销商回款。渠道去库存时要特别关注现金转化。',
                  '若连续两个财年分红高于自由现金流，且核心空调销量下滑，重新测算可持续分红。'),
    '9618.HK':('订单密度提升有助于摊薄自营仓配成本，但新业务补贴可能抵消零售端的利润。',
               '若连续两季履约支出占收入比重上升，同时零售经营利润率下降，下调规模效应预期。'),
    '603288.SS':('家庭复购和餐饮需求支持调味品销量，新增利润取决于产品组合改善能否覆盖渠道投入。',
                  '若经销商数量增加但连续两期销售收现和主力产品销量下降，重新核查终端需求。')
})
OUTLOOK['002594.SZ']=OUTLOOK['1211.HK']
OUTLOOK['3750.HK']=OUTLOOK['300750.SZ']
THEMES={
    'candy':{'600519.SS','000858.SZ','PEP','PG','MCD','SBUX','COST','WMT','HD','603288.SS','000651.SZ'},
    'capital':{'AMZN','MSFT','META','GOOGL','INTC','XOM','7203.T','9988.HK','ORCL','0700.HK',
               '002594.SZ','1211.HK','3750.HK','300750.SZ','1810.HK','9618.HK','000333.SZ'},
    'shoes':{'NKE','DIS','ADBE','NFLX'},
    'circle':{'TSLA','NVDA','JNJ'}
}


def reference(key):
    year,page,_,title,text,question=CASES[key]
    path=str(year)+(f'ltr.pdf#page={page}' if page else '.html')
    return dict(key=key,title=title,year=year,available=f'{year+1}-06-30',url=LETTERS+path,
                location=f'第 {page} 页' if page else '正文',text=text,question=question)


def method_sources(r):
    keys=['owner','discount','margin']
    if r['symbol'] in DIRECT:
        keys.append(DIRECT[r['symbol']])
    if r['symbol']=='AAPL':
        keys.append('apple_profit')
    return [{**ref,'anchor':CASES[k][2]} for k in keys
            if (ref:=reference(k))['available']<=r['asof']]


def select(r):
    symbol=r['symbol']
    if r['asof']!=today():
        # Even the choice of a later investing success as an analogy can leak information.
        return 'owner' if not r['fair'] else 'margin'
    if symbol in DIRECT:
        return DIRECT[symbol]
    if r.get('specialty'):
        return 'circle'
    for key,tickers in THEMES.items():
        if symbol in tickers:
            return key
    if (r['metrics']['capexRatio'] or 0)>50:
        return 'capital'
    industry=r.get('profile',{}).get('industry') or ''
    if any(s in industry for s in ('Retail','Food','Beverage','Restaurants')):
        return 'candy'
    if any(s in industry for s in ('Technology','Software','Semiconductor','Biotechnology')):
        return 'circle'
    return 'owner' if not r['fair'] else 'margin'


def analysis(r):
    ref=reference(select(r))
    if ref['available']>r['asof']:
        return None
    ref['relation']='直接讨论过这家公司' if DIRECT.get(r['symbol'])==ref['key'] else '投资方法类比'
    c,m=r['current'],r['metrics']
    last=r['history'][-1]
    past=r['history'][-4] if len(r['history'])>=4 else None
    required=r['decision']['required']
    if not r['fair']:
        reason=r['decision']['trigger']
    elif r['implied'] is None or required is None:
        reason='价格超出可反推的增速范围，先核查现金流是否具有代表性。'
    else:
        rate=r['implied']
        movement=f'增长 {rate:.1f}%' if rate>=0 else f'下降 {-rate:.1f}%'
        reason=f'当前股价对应前五年每股现金流年均{movement}。'
        if r['options']['safety']>0:
            limit=f'年均增速至少要达到 {required:.1f}%' if required>=0 else f'年均降幅不能超过 {-required:.1f}%'
            reason+=f'若还要留出 {r["options"]["safety"]:g}% 安全边际，{limit}。'
        reason+=f'基准增速为 {r["growth"]:.1f}%。'
    signal=''
    if not r.get('priceBasis') and past and past.get('shares') and last.get('shares') and past.get('fcf',0)>0 and last.get('fcf',0)>0:
        change=100*(last['shares']/past['shares']-1)
        per=100*((last['fcf']/last['shares'])/(past['fcf']/past['shares'])-1)
        signal=(f'{past["end"][:4]} 至 {last["end"][:4]} 财年，股数累计变化 {change:+.1f}%，'
                f'每股自由现金流累计变化 {per:+.1f}%。')
    if ref['key']=='coke' and c.get('dividend') and c['fcf']>0:
        signal=f'本期现金分红占自由现金流的 {c["dividend"]/c["fcf"]*100:.1f}%，要核对分红增长有没有透支现金。'
    elif (ref['key']=='capital' or not signal) and m['capexRatio'] is not None:
        signal=f'本期资本开支相当于经营现金流的 {m["capexRatio"]:.1f}%。'
    outlook,check=OUTLOOK.get(r['symbol'],('','')) if r['asof']==today() else ('','')
    if r['asof']==today():
        direction,facts,watch=insight.drivers(r)
        signal=facts+signal
        if not outlook or r['checks'].get('online'):
            outlook,check=direction,watch
        if r.get('specialty'):
            conclusion=insight.limited(r['checks'].get('online') or {'specialty':r['specialty']})
            outlook,signal,check=conclusion['reason'],conclusion['signal'],conclusion['check']
    comparison=r.get('checks',{}).get('online',{}).get('comparison')
    if r.get('checks',{}).get('release'):
        outlook='创意工具订阅增长放慢时，主要看生产力和客户体验业务能否接力。若新工具只提高使用量，付费和回款没有跟上，历史增速就难以维持。'
        check='跟踪单季经营现金流能否恢复同比增长、创意订阅能否超过持平指引。若现金流连续两季同比下降，应重新估计增长率。'
    elif not r.get('specialty') and comparison and comparison['high']<comparison['predicted']:
        outlook=(f'{comparison["period"]}的公司指引折合营收同比 {comparison["low"]:+.1f}% 至 {comparison["high"]:+.1f}%，'
                 '低于历史模型。中期估值依赖收入恢复、利润率和回款改善，不宜把历史增速直接外推。')
        check='若实际营收低于指引下限或经营现金流继续走弱，重新估计常态现金流并下调增长假设。'
    if not outlook:
        outlook='现金流增长的主要约束是追加资本投入。' if (m['capexRatio'] or 0)>50 else '中期估值取决于收入增长能否兑现为每股现金流。'
        check='若连续两个财年的收入增长，但每股自由现金流下降，取消当前增长假设。'
    return {**ref,'reason':reason,'signal':signal,'outlook':outlook,'check':check}


def comparisons():
    return [reference(key) for key in ('coke','shoes','apple','japan','candy','capital')]
