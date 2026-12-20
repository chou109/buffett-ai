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

struct FiscalSnapshot: Codable {
    let period: String?
    let end: String?
    let revenue: Double?
    let profit: Double?
    let ocf: Double?
    let capex: Double?
    let fcf: Double?
    let shares: Double?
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
    let currency: String
    let price: Double?
    let fair: Double?
    let buy: Double?
    let margin: Double?
    let verdict: String?
    let priceDate: String?
    let specialty: String?
    let priceBasis: String?
    let decision: Decision?
    let current: FiscalSnapshot?
    let metrics: ReportMetrics?
    let blockers: [String]?
    let warnings: [String]?
    let business: String?
    let risk: String?
    let checks: ReportChecks?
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

    var errorDescription: String? {
        switch self {
        case .invalidURL: return "服务地址配置无效。"
        case .server(let message): return message
        case .invalidResponse: return "服务器返回的数据无法读取。"
        case .researchUnavailable: return "暂时没有取得完整研究资料，请稍后重试。"
        }
    }
}

