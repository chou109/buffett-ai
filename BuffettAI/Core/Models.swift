import Foundation

struct CompanySummary: Codable, Identifiable, Hashable {
    let symbol: String
    let name: String?
    let company: String?
    let currency: String?
    let price: Double?
    let fair: Double?
    let buy: Double?
    let verdict: String?
    let priceDate: String?
    let change: Double?

    var id: String { symbol }
    var displayName: String { name ?? company ?? symbol }

    func displayName(isEnglish: Bool) -> String {
        if isEnglish {
            if let company, !company.isEmpty, company.caseInsensitiveCompare(symbol) != .orderedSame {
                return company
            }
            return name ?? company ?? symbol
        }
        return name ?? company ?? symbol
    }
}

struct LibrarySummary: Codable {
    let total: Int?
}

struct HomeResponse: Codable {
    let date: String
    let items: [CompanySummary]
    let watch: [String]
    let recent: [String]
    let saved: Int
    let universe: Int?
    let cnUniverse: Int?
    let models: [String]
    let defaultModel: String
    let version: Int
    let library: LibrarySummary
}

struct WatchSummary: Codable {
    let watch: [String]
}

struct ResearchStatus: Codable {
    let phase: String?
    let available: Bool
    let result: WebResearch?
}

struct SearchMatch: Codable, Identifiable, Hashable {
    let symbol: String
    let company: String

    var id: String { symbol }
}

struct WebResearch: Codable {
    let name: String?
    let checked: String?
    let day: String?
    let financial: Bool?
    let gaps: [String]?
    let facts: [String]?
    let analysis: [String]?
    let specialty: String?
    let overview: OnlineOverview?
    let documents: [OnlineDocument]?
    let guidance: [OnlineGuidance]?
    let comparison: GuidanceComparison?
    let industry: IndustrySnapshot?
    let local: LocalSnapshot?
    let assessment: OnlineAssessment?
}

struct OnlineOverview: Codable {
    let currency: String?
    let period: String?
    let end: String?
    let note: String?
    let rows: [OnlineRow]?
}

struct OnlineRow: Codable, Identifiable {
    let label: String
    let value: Double
    let yoy: Double?

    var id: String { label }
}

struct OnlineDocument: Codable, Identifiable {
    let title: String
    let kind: String
    let filed: String
    let url: String

    var id: String { url }
}

struct OnlineGuidance: Codable, Identifiable {
    let metric: String
    let period: String?
    let excerpt: String
    let numeric: Bool
    let filed: String
    let url: String

    var id: String { url + metric }
}

struct GuidanceComparison: Codable {
    let period: String
    let low: Double
    let high: Double
    let predicted: Double
}

struct IndustrySnapshot: Codable {
    let title: String
    let count: Int
    let metrics: [String: String]?
}

struct LocalSnapshot: Codable {
    let title: String
    let market: String
    let day: String
    let pe: Double?
    let pb: Double?
    let median: Double
    let count: Int
}

struct OnlineAssessment: Codable {
    let title: String
    let reason: String
    let signal: String?
    let check: String
}

struct AnalysisOptions: Codable {
    var growth: Double? = nil
    var discount: Double = 10
    var terminal: Double = 2
    var safety: Double = 25
    var maintenance: Double = 100
    var price: Double? = nil
}

struct ReportRequest: Codable {
    let symbol: String
    let asof: String
    let options: AnalysisOptions
}

struct Decision: Codable {
    let action: String
    let title: String
    let reason: String
    let trigger: String
}

struct FiscalSnapshot: Codable, Identifiable {
    let period: String?
    let end: String?
    let filed: String?
    let form: String?
    let published: String?
    let preliminary: Bool?
    let revenue: Double?
    let profit: Double?
    let ocf: Double?
    let capex: Double?
    let fcf: Double?
    let shares: Double?
    let cash: Double?
    let debt: Double?
    let equity: Double?
    let operating: Double?
    let buyback: Double?
    let dividend: Double?
    let sbc: Double?
    let rd: Double?
    let gross: Double?
    let debtDue: Double?
    let receivables: Double?
    let inventory: Double?
    let url: String?
    let tags: [String: String]?

    var id: String { (end ?? "") + (form ?? "") + (url ?? "") }
}

struct ReportMetrics: Codable {
    let margin: Double?
    let conversion: Double?
    let cagr: Double?
    let predicted: Double?
    let yield: Double?
}

struct ResearchReport: Codable {
    let symbol: String
    let name: String
    let company: String?
    let currency: String
    let price: Double?
    let fair: Double?
    let buy: Double?
    let margin: Double?
    let verdict: String?
    let priceDate: String?
    let model: Int?
    let specialty: String?
    let priceBasis: String?
    let base: String?
    let asof: String?
    let close: Double?
    let why: String?
    let moat: String?
    let normal: Double?
    let cashPerShare: Double?
    let growth: Double?
    let defaultGrowth: Double?
    let options: AnalysisOptions?
    let decision: Decision?
    let lens: BuffettLens?
    let profile: CompanyProfile?
    let current: FiscalSnapshot?
    let history: [FiscalSnapshot]?
    let sources: [FiscalSnapshot]?
    let trend: [PricePoint]?
    let quoteUrl: String?
    let scenarios: [ValuationScenario]?
    let derivation: ValuationDerivation?
    let methodSources: [MethodSource]?
    let metrics: ReportMetrics?
    let blockers: [String]?
    let warnings: [String]?
    let business: String?
    let risk: String?
    let checks: ReportChecks?
}

struct PricePoint: Codable, Identifiable {
    let date: String
    let value: Double

    var id: String { date }

    init(from decoder: Decoder) throws {
        var container = try decoder.unkeyedContainer()
        date = try container.decode(String.self)
        value = try container.decode(Double.self)
    }
}

struct CompanyProfile: Codable {
    let description: String?
    let url: String?
    let sector: String?
    let industry: String?
}

struct BuffettLens: Codable {
    let title: String?
    let year: Int?
    let url: String?
    let text: String?
    let relation: String?
    let reason: String?
    let signal: String?
    let outlook: String?
    let check: String?
}

struct ValuationScenario: Codable, Identifiable {
    let label: String?
    let value: Double?
    let buy: Double?
    let discount: Double?
    let growth: Double?
    let terminalValue: Double?

    var id: String { label ?? UUID().uuidString }
}

struct DiscountYear: Codable, Identifiable {
    let growth: Double?
    let cash: Double?
    let pv: Double?

    var id: String { "\(growth ?? 0)-\(cash ?? 0)-\(pv ?? 0)" }
}

struct DiscountCheck: Codable {
    let rate: Double?
    let value: Double?
    let buy: Double?
}

struct ValuationDerivation: Codable {
    let median: Double?
    let inputs: [Double]?
    let weights: [Double]?
    let years: [DiscountYear]?
    let pvSum: Double?
    let terminalAtTen: Double?
    let rawBuy: Double?
    let discountCheck: DiscountCheck?
}

struct MethodSource: Codable, Identifiable {
    let key: String?
    let title: String?
    let year: Int?
    let url: String?
    let location: String?
    let text: String?

    var id: String { (key ?? "") + (url ?? "") }
}

struct AskRequest: Codable {
    let question: String
    let symbol: String
    let document: String
    let asof: String
    let options: AnalysisOptions
    let model: String
}

struct AskResponse: Codable, Identifiable {
    let answer: String
    let `case`: String?
    let model: String?
    let verified: Bool?
    let sources: [AskSource]?

    var id: String { answer }
}

struct AskSource: Codable, Identifiable {
    let title: String?
    let year: Int?
    let url: String?
    let excerpt: String?

    var id: String { url ?? title ?? UUID().uuidString }
}

struct DecisionRequest: Codable {
    let symbol: String
    let asof: String
    let options: AnalysisOptions
    let note: String
    let priceDate: String
    let version: Int?
}

struct DecisionResponse: Codable {
    let id: Int
}

struct SavedDecision: Codable, Identifiable {
    let id: Int
    let ticker: String
    let note: String
    let asof: String
    let created: String?
    let fiscal: String?
    let why: String?
    let forecast: Double?
    let actual: Double?
    let error: Double?
    let filing: String?
    let filed: String?
    let snapshot: CompanySummary?
}

struct ResearchContext: Codable {
    let documents: [FileRecord]
    let history: [ChatHistory]
}

struct FileRecord: Codable, Identifiable, Hashable {
    let id: String
    let name: String
    let ticker: String
    let pages: Int
}

struct ChatHistory: Codable, Identifiable {
    let question: String
    let result: AskResponse?
    let created: String?

    var id: String { question + (created ?? "") }
}

struct ReportChecks: Codable {
    let online: WebResearch?
    let trend: String?
    let checked: String?
}

enum APIError: LocalizedError {
    case invalidURL
    case server(String)
    case invalidResponse
    case researchUnavailable
    case fileTooLarge

    var errorDescription: String? {
        switch self {
        case .invalidURL: return "服务地址配置无效。"
        case .server(let message): return message
        case .invalidResponse: return "服务器返回的数据无法读取。"
        case .researchUnavailable: return "暂时没有取得完整研究资料，请稍后重试。"
        case .fileTooLarge: return "文件超过 20 MB，无法导入。"
        }
    }
}

