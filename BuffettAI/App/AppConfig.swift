import Foundation

enum AppConfig {
    static let privacyPolicyURL = URL(string: "https://macmini.blog/privacy")!
    static let termsURL = URL(string: "https://macmini.blog/terms")!
    static let supportURL = URL(string: "https://macmini.blog/support")!

    static let subscriptionsEnabled: Bool = {
        if let value = Bundle.main.object(forInfoDictionaryKey: "BUFFETT_SUBSCRIPTIONS_ENABLED") as? Bool {
            return value
        }
        if let value = Bundle.main.object(forInfoDictionaryKey: "BUFFETT_SUBSCRIPTIONS_ENABLED") as? String {
            return ["YES", "TRUE", "1"].contains(value.uppercased())
        }
        return false
    }()

    static let apiBaseURL: URL = {
        if let value = Bundle.main.object(forInfoDictionaryKey: "BUFFETT_API_BASE_URL") as? String,
           let url = URL(string: value), url.scheme == "https" {
            return url
        }
        return URL(string: "https://macmini.blog")!
    }()

    static let monthlyProductID = "com.chou109.buffettai.monthly"
    static let yearlyProductID = "com.chou109.buffettai.yearly"
    static let productIDs: Set<String> = [monthlyProductID, yearlyProductID]
}

enum AppLanguage: String, CaseIterable, Identifiable {
    case chinese = "zh-Hans"
    case english = "en"

    var id: String { rawValue }

    var locale: Locale { Locale(identifier: rawValue) }
}

enum AppLocalization {
    static func isEnglish(locale: Locale) -> Bool {
        locale.identifier.lowercased().hasPrefix("en")
    }

    /// Formats API date values while leaving fiscal periods and unknown text unchanged.
    /// Date-only values use a short, readable calendar style. ISO date-time values also
    /// include the local time so backend timestamps do not appear as raw ISO strings.
    static func date(_ value: String?, locale: Locale) -> String? {
        guard let value else { return nil }
        let raw = value.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !raw.isEmpty else { return raw }

        let hasTime = raw.contains("T") || raw.range(of: #"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}"#, options: .regularExpression) != nil
        let parsed = parseDate(raw, hasTime: hasTime)
        guard let parsed else { return raw }

        let formatter = DateFormatter()
        formatter.locale = isEnglish(locale: locale) ? Locale(identifier: "en_US") : Locale(identifier: "zh_CN")
        formatter.calendar = Calendar(identifier: .gregorian)
        formatter.dateFormat = hasTime
            ? (isEnglish(locale: locale) ? "MMM d, yyyy, h:mm a" : "yyyy年M月d日 HH:mm")
            : (isEnglish(locale: locale) ? "MMM d, yyyy" : "yyyy年M月d日")
        return formatter.string(from: parsed)
    }

    static func verdict(_ value: String?, locale: Locale) -> String? {
        guard let value else { return nil }
        let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
        guard isEnglish(locale: locale) else { return trimmed }

        switch trimmed.lowercased() {
        case "等待价格", "waiting for price": return "Waiting for price"
        case "暂不估值", "valuation unavailable": return "Valuation unavailable"
        case "继续观察", "continue watching": return "Continue watching"
        case "重点核查", "review carefully": return "Review carefully"
        default: return trimmed
        }
    }

    static func decisionTitle(_ value: String?, locale: Locale) -> String? {
        guard let value else { return nil }
        let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
        guard isEnglish(locale: locale) else { return trimmed }

        if trimmed.hasPrefix("暂不买入") {
            if trimmed.contains("价格高于乐观估值") {
                return "Do not buy yet · Price above optimistic value"
            }
            return "Do not buy yet"
        }
        return verdict(trimmed, locale: locale)
    }

    static func methodTitle(_ value: String?, locale: Locale) -> String? {
        guard let value else { return nil }
        let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
        guard isEnglish(locale: locale) else { return trimmed }

        switch trimmed {
        case "股东盈余": return "Owner earnings"
        case "现金流折现": return "Discounted cash flow"
        case "安全边际": return "Margin of safety"
        case "苹果": return "Apple"
        case "苹果的留存利润": return "Apple retained earnings"
        default: return trimmed
        }
    }

    static func message(_ value: String?, locale: Locale) -> String? {
        guard let value else { return nil }
        let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
        guard isEnglish(locale: locale) else { return trimmed }

        switch trimmed {
        case "正在联网核对公司资料": return "Checking company information online"
        case "正在计算估值和研究结论": return "Calculating valuation and research conclusion"
        case "判断已保存": return "Decision saved"
        case "订阅商品暂时不可用，请稍后重试。": return "Subscription products are temporarily unavailable. Please try again later."
        case "购买正在等待确认。": return "Purchase is waiting for confirmation."
        case "购买结果无法识别。": return "The purchase result could not be identified."
        case "购买未完成，请稍后重试。": return "Purchase was not completed. Please try again later."
        case "恢复购买失败，请确认已登录同一 Apple 账户。": return "Restore failed. Make sure you are signed in with the same Apple Account."
        case "服务地址配置无效。": return "The service address is invalid."
        case "服务器返回的数据无法读取。": return "The server returned unreadable data."
        case "暂时没有取得完整研究资料，请稍后重试。": return "Complete research data is not available yet. Please try again later."
        case "文件超过 20 MB，无法导入。": return "Files over 20 MB cannot be imported."
        default:
            if trimmed.hasPrefix("已导入 ") {
                return "Imported " + trimmed.dropFirst(4)
            }
            return trimmed
        }
    }

    private static func parseDate(_ value: String, hasTime: Bool) -> Date? {
        if !hasTime {
            let formatter = DateFormatter()
            formatter.locale = Locale(identifier: "en_US_POSIX")
            formatter.calendar = Calendar(identifier: .gregorian)
            formatter.dateFormat = "yyyy-MM-dd"
            return formatter.date(from: String(value.prefix(10)))
        }

        let iso = ISO8601DateFormatter()
        iso.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        if let date = iso.date(from: value) { return date }
        iso.formatOptions = [.withInternetDateTime]
        if let date = iso.date(from: value) { return date }

        let fallback = DateFormatter()
        fallback.locale = Locale(identifier: "en_US_POSIX")
        for format in ["yyyy-MM-dd'T'HH:mm:ss", "yyyy-MM-dd HH:mm:ss", "yyyy-MM-dd HH:mm"] {
            fallback.dateFormat = format
            let length = format.count
            if let date = fallback.date(from: String(value.prefix(length))) { return date }
        }
        return nil
    }
}

