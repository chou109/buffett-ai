import Foundation

enum AppConfig {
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

