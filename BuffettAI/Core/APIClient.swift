import Foundation

struct APIClient {
    let baseURL: URL
    private let decoder = JSONDecoder()
    private let encoder = JSONEncoder()

    init(baseURL: URL = AppConfig.apiBaseURL) {
        self.baseURL = baseURL
    }

    func home() async throws -> HomeResponse {
        try await request(path: "api/home", method: "GET", body: Optional<String>.none)
    }

    func search(_ query: String) async throws -> [SearchMatch] {
        var components = URLComponents(url: baseURL.appendingPathComponent("api/find"), resolvingAgainstBaseURL: false)
        components?.queryItems = [URLQueryItem(name: "q", value: query)]
        guard let url = components?.url else { throw APIError.invalidURL }
        return try await send(url: url, method: "GET", body: Optional<String>.none)
    }

    func prepareResearch(_ symbol: String) async throws -> WebResearch {
        let path = "api/research/\(symbol.addingPercentEncoding(withAllowedCharacters: .urlPathAllowed) ?? symbol)"
        var status: ResearchStatus = try await request(path: path, method: "POST", body: EmptyBody())
        let deadline = Date().addingTimeInterval(240)
        while let phase = status.phase, !phase.isEmpty {
            if Date() > deadline { throw APIError.researchUnavailable }
            try await Task.sleep(for: .seconds(1))
            status = try await request(path: path, method: "GET", body: Optional<String>.none)
        }
        guard let result = status.result else { throw APIError.researchUnavailable }
        return result
    }

    func report(_ symbol: String, options: AnalysisOptions = .init()) async throws -> ResearchReport {
        try await request(path: "api/report", method: "POST", body: ReportRequest(symbol: symbol, asof: "", options: options))
    }

    func toggleWatch(_ symbol: String, enabled: Bool) async throws -> WatchSummary {
        let encoded = symbol.addingPercentEncoding(withAllowedCharacters: .urlPathAllowed) ?? symbol
        var components = URLComponents(url: baseURL.appendingPathComponent("api/watch/\(encoded)"), resolvingAgainstBaseURL: false)
        components?.queryItems = [URLQueryItem(name: "enabled", value: enabled ? "true" : "false")]
        guard let url = components?.url else { throw APIError.invalidURL }
        return try await send(url: url, method: "PUT", body: Optional<String>.none)
    }

    func ask(_ question: String, symbol: String, options: AnalysisOptions?) async throws -> AskResponse {
        let body = AskRequest(question: question, symbol: symbol, document: "", asof: "", options: options ?? .init(), model: "")
        return try await request(path: "api/ask", method: "POST", body: body)
    }

    func saveDecision(_ report: ResearchReport, note: String) async throws -> DecisionResponse {
        let body = DecisionRequest(
            symbol: report.symbol,
            asof: report.asof ?? "",
            options: report.options ?? .init(),
            note: note,
            priceDate: report.priceDate ?? "",
            version: report.model
        )
        return try await request(path: "api/decisions", method: "POST", body: body)
    }

    func decisions() async throws -> [SavedDecision] {
        try await request(path: "api/decisions", method: "GET", body: Optional<String>.none)
    }

    func savedDecision(_ id: Int) async throws -> ResearchReport {
        try await request(path: "api/decisions/\(id)", method: "GET", body: Optional<String>.none)
    }

    private func request<Response: Decodable, Body: Encodable>(path: String, method: String, body: Body?) async throws -> Response {
        guard let url = URL(string: path, relativeTo: baseURL) else { throw APIError.invalidURL }
        return try await send(url: url, method: method, body: body)
    }

    private func send<Response: Decodable, Body: Encodable>(url: URL, method: String, body: Body?) async throws -> Response {
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.timeoutInterval = 30
        request.setValue("application/json", forHTTPHeaderField: "Accept")
        if let body {
            request.httpBody = try encoder.encode(body)
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        }
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else { throw APIError.invalidResponse }
        guard 200..<300 ~= http.statusCode else {
            let detail = (try? decoder.decode(ServerError.self, from: data).detail) ?? "服务暂时没有响应，请稍后重试。"
            throw APIError.server(detail)
        }
        do { return try decoder.decode(Response.self, from: data) }
        catch { throw APIError.invalidResponse }
    }
}

private struct EmptyBody: Encodable {}
private struct ServerError: Decodable { let detail: String }

