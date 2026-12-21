import SwiftUI

struct HistoryView: View {
    @EnvironmentObject private var store: BuffettStore
    @Environment(\.locale) private var locale

    private var isEnglish: Bool {
        AppLocalization.isEnglish(locale: locale)
    }

    var body: some View {
        NavigationStack {
            Group {
                if store.decisions.isEmpty && store.isLoading {
                    ProgressView("正在读取研究记录…")
                } else if store.decisions.isEmpty {
                    ContentUnavailableView(
                        "还没有保存判断",
                        systemImage: "bookmark",
                        description: Text("在公司研究页面保存判断后，会在这里形成历史记录。")
                    )
                } else {
                    List(store.decisions) { decision in
                        NavigationLink {
                            SavedReportView(decision: decision)
                        } label: {
                            VStack(alignment: .leading, spacing: 5) {
                                HStack {
                                    Text(decision.snapshot?.displayName(isEnglish: isEnglish) ?? decision.ticker)
                                        .font(.headline)
                                    Spacer()
                                    Text(AppLocalization.date(decision.asof, locale: locale) ?? decision.asof)
                                        .font(.caption)
                                        .foregroundStyle(.secondary)
                                }
                                Text(decision.ticker)
                                    .font(.caption)
                                    .foregroundStyle(.secondary)
                                if let why = decision.why, !why.isEmpty {
                                    Text(why)
                                        .font(.subheadline)
                                        .lineLimit(2)
                                }
                                if !decision.note.isEmpty {
                                    Text(decision.note)
                                        .font(.caption)
                                        .foregroundStyle(.secondary)
                                        .lineLimit(2)
                                }
                            }
                            .padding(.vertical, 4)
                        }
                    }
                    .listStyle(.insetGrouped)
                }
            }
            .background(Color.buffettPaper.ignoresSafeArea())
            .scrollContentBackground(.hidden)
            .navigationTitle("研究记录")
            .refreshable { await store.loadDecisions() }
            .task { await store.loadDecisions() }
            .alert("提示", isPresented: Binding(
                get: { store.errorMessage != nil },
                set: { if !$0 { store.clearError() } }
            )) {
                Button("知道了", role: .cancel) { store.clearError() }
            } message: {
                Text(AppLocalization.message(store.errorMessage, locale: locale)
                     ?? (isEnglish ? "Please try again." : "请稍后重试。"))
            }
        }
    }
}

struct SavedReportView: View {
    let decision: SavedDecision
    @EnvironmentObject private var store: BuffettStore
    @Environment(\.locale) private var locale

    var body: some View {
        ScrollView {
            if let report = store.savedReport {
                VStack(alignment: .leading, spacing: 16) {
                    Text(AppLocalization.isEnglish(locale: locale)
                         ? "Historical report · As of \(AppLocalization.date(decision.asof, locale: locale) ?? decision.asof)"
                         : "历史报告 · 截止 \(AppLocalization.date(decision.asof, locale: locale) ?? decision.asof)")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                    ReportSummary(report: report, isWatched: store.watchSymbols.contains(report.symbol))
                    ValuationDerivationView(report: report)
                    FinancialsView(report: report)
                    EvidenceView(report: report)
                }
                .padding(20)
            } else {
                ProgressView("正在读取历史报告…")
                    .frame(maxWidth: .infinity, minHeight: 240)
            }
        }
        .background(Color.buffettPaper.ignoresSafeArea())
        .navigationTitle(decision.ticker)
        .navigationBarTitleDisplayMode(.inline)
        .task { await store.loadSavedDecision(decision.id) }
    }
}
