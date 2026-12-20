"""Short investment hypotheses. They are analyst checklists, never Buffett quotes."""
import json
import re

from bs4 import BeautifulSoup
from .common import DATA,ROOT,fetch,dump,save

# Each entry is name, search aliases, business model, potential advantage, what could invalidate it.
NOTES={
 'AAPL':('苹果','Apple iPhone','硬件销售、应用分发和订阅服务','设备之间的协同与迁移成本','若换机周期继续拉长，服务增长能否弥补硬件放缓？追踪活跃设备、服务毛利率和分成规则。'),
 'KO':('可口可乐','Coca-Cola Coke','浓缩液、饮料品牌授权及装瓶分销','消费者习惯和全球装瓶网络','分地区比较提价、产品组合和实际销量。若提价伴随持续失量，品牌溢价就需要重估。'),
 'MSFT':('微软','Microsoft Azure','企业软件订阅、云计算及个人计算','企业工作流、开发者生态与切换成本','比较云业务增量毛利和数据中心资本开支，观察折旧增加能否被利用率提升覆盖。'),
 'GOOGL':('谷歌','Google Alphabet','搜索与视频广告、云服务','搜索分发、广告主网络与数据积累','生成式搜索能否维持每次查询的变现效率？跟踪获客成本、流量入口与算力开支。'),
 'COST':('好市多','Costco 开市客','会员仓储零售和会费','采购规模、低加价率与会员信任','检验会费提高后的续费率、客流量和成熟门店同店增长，区分开店与内生增长。'),
 'MCD':('麦当劳',"McDonald's",'特许经营租金与加盟费、自营餐厅','核心地段网络、品牌和标准化供应链','观察加盟商的店均利润与同店客流。促销若持续挤压加盟商收益，扩张质量会下降。'),
 'PG':('宝洁','Procter Gamble P&G','日用消费品牌及多渠道零售','货架覆盖与长期消费习惯','跟踪提价后的真实销量、零售商自有品牌份额和原材料成本。'),
 'PEP':('百事公司','PepsiCo 百事可乐','饮料和休闲食品销售','品牌组合和终端配送密度','拆开零食与饮料的销量和提价，关注渠道库存与健康消费趋势。'),
 'WMT':('沃尔玛','Walmart','大规模零售、电商与会员业务','采购规模、门店密度和履约成本','检验电商履约成本、同店客流与库存周转能否共同改善。'),
 'SBUX':('星巴克','Starbucks','直营咖啡店、授权店与包装饮品','品牌心智和门店网络','对照同店客流与客单价，关注人工、租约和新店投资回收期。'),
 'NKE':('耐克','Nike','运动鞋服的研发、品牌与销售','运动员合作、产品创新与品牌辨识度','观察新品原价售罄率、折扣依赖及批发渠道恢复速度。'),
 'AMZN':('亚马逊','Amazon AWS','线上零售、商家服务、广告与云计算','双边平台网络、履约规模与云服务切换成本','将云算力投资与零售物流投资分开，检验新增收入最终能否抵消折旧和建设成本。'),
 'META':('Meta','Facebook 脸书 Instagram','社交平台广告和虚拟现实产品','社交关系网络与广告投放效率','跟踪用户时长、广告单价和推荐算法投入，检验新增算力是否提高单位收入。'),
 'NVDA':('英伟达','Nvidia 辉达 CUDA','加速计算芯片、互联网络和软件平台','开发者工具、软硬件协同和生态迁移成本','关注客户自研芯片、集中采购和库存周期。若推理成本降低，需求增量能否抵消价格压力？'),
 'TSLA':('特斯拉','Tesla','电动汽车、储能及软件服务','制造效率、充电网络和车队规模','跟踪剔除积分后的汽车毛利、交付和储能盈利。未实现的自动驾驶收入需单独验证。'),
 'HD':('家得宝','Home Depot','家装用品与专业客户零售','仓储门店网络与专业承包商采购关系','将住房交易周期同专业客户复购分开，跟踪大额订单和库存周转。'),
 'JNJ':('强生','Johnson Johnson','创新药品与医疗器械','专利、临床证据和医院采购关系','检查核心药物专利到期、新药管线和诉讼负担对现金流的影响。'),
 'XOM':('埃克森美孚','Exxon Mobil','油气勘探、生产、炼化及化工','低成本资源和上下游一体化','以油价中枢而非单年高点估算现金流，核对维持产量的投资需求。'),
 'DIS':('迪士尼','Disney','影视内容、流媒体与主题乐园','长期知识产权和跨渠道授权能力','拆分乐园客流和流媒体每用户盈利，核实内容投入能否长期收回。'),
 'V':('维萨','Visa','跨机构支付网络与交易处理服务','双边网络和商户接受度','比较支付笔数、跨境交易和实际费率，留意监管降费与本地支付替代。'),
 'IBM':('IBM','国际商业机器','混合云软件、企业咨询与基础设施','关键业务系统的替换成本','关注软件续约、咨询订单转化及并购形成的商誉减值风险。'),
 'INTC':('英特尔','Intel','处理器设计、晶圆制造与代工','架构兼容性和制造投入门槛','用制程进度、晶圆良率和代工利用率检验资本开支回收能力。'),
 'ADBE':('奥多比','Adobe Photoshop','创意、文档及营销软件订阅','专业工作流、文件标准和协作成本','核实生成式工具带来的新增付费能否抵消低成本替代和推理费用。'),
 'NFLX':('奈飞','Netflix 网飞','流媒体会员订阅和广告','内容分发规模与推荐能力','对比内容现金支出与摊销，关注提价后的退订率及广告层贡献。'),
 '600519.SS':('贵州茅台','茅台 Moutai 600519','高端白酒生产及直销、经销','品牌稀缺性、工艺积累和渠道','跟踪批发价与出厂价差、社会库存和合同负债，分清渠道压货与真实动销。'),
 '000858.SZ':('五粮液','Wuliangye 000858','白酒生产和品牌运营','品牌、基酒储备与渠道覆盖','检查核心单品批价、经销商回款和库存月数能否同时改善。'),
 '0700.HK':('腾讯控股','腾讯 Tencent 微信 00700 700','游戏、网络广告、支付与企业服务','社交关系链、内容生态和支付场景','分别核对游戏流水、广告变现与云业务算力投入，关注平台规则与监管改变。'),
 '9988.HK':('阿里巴巴','Alibaba 淘宝 09988','电商平台、云计算和本地生活','商家网络、物流协同和云基础设施','观察商户留存、变现率与即时零售补贴。云增长需覆盖算力和折旧投入。'),
 '7203.T':('丰田汽车','Toyota 丰田','汽车生产销售与金融服务','全球供应链和精益生产体系','分开工业和金融板块，跟踪混动汽车利润、汇率及电动化投入。'),
 '1211.HK':('比亚迪股份','BYD 01211','新能源车、动力电池与电子制造','核心零部件自研、供应链一体化和生产规模','将销量与单车盈利分开，核对存货周转、供应商付款周期和海外工厂利用率。'),
 '300750.SZ':('宁德时代','CATL 宁德','动力与储能电池销售、材料和回收','研发积累、量产良率与客户认证','比较单位电量利润和产能利用率，跟踪原料价格传导与客户自制电池的进展。'),
 '1810.HK':('小米集团','Xiaomi 小米 01810','消费电子、互联网服务与智能汽车','设备生态、渠道覆盖与用户规模','分别核对手机毛利率、互联网服务人均收入和汽车业务现金需求。'),
 '3690.HK':('美团','Meituan 美团外卖 03690','本地生活交易、配送、广告与零售','商户覆盖、订单密度和配送网络','单独核对每单配送成本、获客补贴和核心本地商业经营利润。'),
 '000333.SZ':('美的集团','Midea 美的','家电、楼宇科技和工业自动化','采购规模、供应链周转和国内外渠道','对照终端零售、经销商库存与应收账款，检查海外扩张的资本效率。'),
 '000651.SZ':('格力电器','Gree 格力','空调和其他家电生产销售','核心部件制造能力与渠道服务网络','比较零售端销量和渠道库存，观察高分红能否由经营现金承担。'),
 '9618.HK':('京东集团','JD.com 京东 09618','自营电商、平台服务和物流履约','自营供应链和仓配体系','检查零售经营利润率、库存周转天数和物流网络的单位成本。'),
 '603288.SS':('海天味业','Haitian 海天','酱油及其他调味品生产与分销','经销网络、消费习惯和规模采购','拆分餐饮与家庭渠道的动销和回款，核对提价与原料成本的关系。'),
 'ORCL':('甲骨文','Oracle','数据库授权与维护、云计算服务','企业核心数据库的兼容性和迁移成本','区分已签合同、实际收入与现金回款，核查数据中心建设承诺和融资结构。')
}


def describe(symbol,name):
    profile=DATA/'profiles'/f'{symbol}.json'
    info=json.loads(profile.read_bytes()) if profile.exists() else {}
    title,alias,business,moat,risk=NOTES.get(symbol,(info.get('name') or name,name,'','', ''))
    return dict(name=title,alias=alias,business=business,moat=moat,risk=risk,profile=info)


def specialty(profile,data):
    """Identify businesses where operating cash minus capex is a poor equity valuation basis."""
    industry=profile.get('industry') or ''
    last=(data.get('reports') or [{}])[-1]
    if re.search(r'\bREIT\b',industry,re.I) or 'ffo' in last:
        return '地产信托'
    if re.search(r'\bBanks?\b',industry,re.I) or ('interest' in last and ('deposits' in last or 'beforeLosses' in last)):
        return '银行'
    if re.search(r'\bInsurance\b',industry,re.I) or 'premiums' in last:
        return '保险'
    network=re.search(r'\b(?:payments? technology company|payments? network|network of payment processors)\b',
                      (profile.get('description') or '')[:280],re.I)
    if profile.get('sector')=='Financials' and not (network and industry=='Credit Services'):
        return '金融服务'
    return None


def profile_path(symbol):
    from .market import exchange
    path=symbol.lower()
    if venue:=exchange(symbol):
        code=symbol.split('.')[0]
        if venue in ('sto','cph','hel','tsx','tsxv'):
            code=code.replace('-','.')
        path=f'quote/{venue}/{code}'
    else:
        path='stocks/'+path
    return path


def gather_profile(symbol,refresh=False,*,persist=True):
    from .market import verify_security
    url='https://stockanalysis.com/'+profile_path(symbol)+'/company/'
    parsed=BeautifulSoup(fetch(url,'profile/'+symbol+'.html',refresh=refresh,seconds=12),'lxml')
    verify_security(parsed,symbol)
    table={r[0]:r[1] for row in parsed.select('tr') if len(r:=[x.get_text(' ',strip=True) for x in row.select('td,th')])==2}
    intro=' '.join(p.get_text(' ',strip=True) for p in parsed.select('p') if len(p.text)>80)[:1700]
    if not intro:
        raise ValueError('找不到公司介绍')
    title=parsed.title.get_text(' ',strip=True) if parsed.title else ''
    match=re.search(r'^(.+?) \((?:[A-Z]+:)?([A-Z0-9.-]+)\) Company Profile',title)
    result={'description':intro,'url':url,'name':match[1] if match else symbol,
        'industry':table.get('Industry'),'sector':table.get('Sector'),'website':table.get('Website')}
    if isin:=table.get('ISIN Number'):
        if re.fullmatch(r'[A-Z]{2}[A-Z0-9]{9}\d',isin):
            result['isin']=isin
    link=parsed.find('a',href=re.compile(r'^/stocks/industry/[a-z0-9-]+/$'))
    if link and link.get_text(' ',strip=True)==result['industry']:
        result['industryPath']=link['href']
    if persist:
        dump(DATA/'profiles'/f'{symbol}.json',result)
    return result


def logo(symbol):
    from .common import CACHE
    html=BeautifulSoup((CACHE/'profile'/f'{symbol}.html').read_bytes(),'lxml')
    mark=html.select_one('img[src^="https://logos.stockanalysis.com/"]')
    if not mark:
        return
    src=mark['src']
    if not re.fullmatch(r'https://logos\.stockanalysis\.com/[\w./-]+\.(?:svg|png)',src):
        return
    content=fetch(src,'logo/'+symbol+'.'+src.split('.')[-1])
    if src.endswith('.svg') and b'<svg' in content[:900] and not re.search(rb'<script|onload=|<foreignObject|javascript:|<!ENTITY',content,re.I):
        save(ROOT/'frontend/public/logos'/(symbol+'.svg'),content)
    elif src.endswith('.png') and content.startswith(b'\x89PNG'):
        save(ROOT/'frontend/public/logos'/(symbol+'.png'),content)


if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    def get(item):
        try:
            data=gather_profile(item)
            logo(item)
            print(item,data['sector'],flush=True)
        except (OSError,ValueError) as e:
            print(item,e,flush=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(get,NOTES))
