import Combine
import Foundation

@MainActor
final class BuffettStore: ObservableObject {
    @Published private(set) var home: HomeResponse?
    @Published private(set) var watchSymbols: [String] = []
    @Published private(set) var decisions: [SavedDecision] = []
    @Published private(set) var savedReport: ResearchReport?
    @Published private(set) var documents: [FileRecord] = []
    @Published private(set) var searchResults: [SearchMatch] = []
    @Published private(set) var research: WebResearch?
    @Published private(set) var report: ResearchReport?
    @Published private(set) var isLoading = false
    @Published private(set) var phase: String?
    @Published var errorMessage: String?

    private let api = APIClient()

    func loadHomeIfNeeded() async {
        guard home == nil else { return }
        await loadHome()
    }

    func loadHome() async {
        isLoading = true
        defer { isLoading = false }
        do {
            home = try await api.home()
            watchSymbols = home?.watch ?? []
        }
        catch { errorMessage = error.localizedDescription }
    }

    func search(_ query: String) async {
        guard !query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            searchResults = []
            return
        }
        do { searchResults = try await api.search(query) }
        catch { searchResults = [] }
    }

    func clearSearch() {
        searchResults = []
    }

    func loadResearch(_ symbol: String, includeReport: Bool) async {
        isLoading = true
        report = nil
        research = nil
        errorMessage = nil
        do {
            phase = "正在联网核对公司资料"
            research = try await api.prepareResearch(symbol)
            if includeReport {
                phase = "正在计算估值和研究结论"
                report = try await api.report(symbol)
            }
            await loadContext(symbol)
        } catch {
            errorMessage = error.localizedDescription
        }
        phase = nil
        isLoading = false
    }

    func clearError() {
        errorMessage = nil
    }

    func toggleWatch(_ symbol: String) async {
        let enabled = !watchSymbols.contains(symbol)
        do {
            let summary = try await api.toggleWatch(symbol, enabled: enabled)
            watchSymbols = summary.watch
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func saveDecision(_ report: ResearchReport, note: String) async -> Bool {
        do {
            _ = try await api.saveDecision(report, note: note)
            await loadHome()
            return true
        } catch {
            errorMessage = error.localizedDescription
            return false
        }
    }

    func recalculate(_ symbol: String, options: AnalysisOptions) async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }
        do {
            report = try await api.report(symbol, options: options)
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func loadDecisions() async {
        isLoading = true
        defer { isLoading = false }
        do {
            decisions = try await api.decisions()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func loadSavedDecision(_ id: Int) async {
        savedReport = nil
        do {
            savedReport = try await api.savedDecision(id)
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func loadContext(_ symbol: String) async {
        do {
            documents = try await api.context(symbol).documents
        } catch {
            documents = []
        }
    }

    func uploadDocument(_ fileURL: URL, symbol: String) async -> Bool {
        do {
            let file = try await api.uploadDocument(fileURL, symbol: symbol)
            documents.insert(file, at: 0)
            return true
        } catch {
            errorMessage = error.localizedDescription
            return false
        }
    }
}

