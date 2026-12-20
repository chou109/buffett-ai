import SwiftUI

struct ResearchView: View {
    @EnvironmentObject private var store: BuffettStore
    @EnvironmentObject private var subscriptions: SubscriptionManager
    let symbol: String
    @State private var showingSubscription = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                if let report = store.report {
                    ReportSummary(report: report)
                    if let online = report.checks?.online ?? store.research {
                        OnlineEvidenceView(research: online)
                    }
                } else if let research = store.research {
                    LimitedResearchView(research: research)
                } else if store.isLoading {
                    VStack(spacing: 14) {
                        ProgressView()
                        Text(store.phase ?? "正在准备研究资料…")
                            .foregroundStyle(.secondary)
                    }
                    .frame(maxWidth: .infinity, minHeight: 240)
                } else {
                    ContentUnavailableView("暂时没有研究结果", systemImage: "doc.text.magnifyingglass", description: Text("请稍后重试。"))
                }
            }
            .padding(20)
        }
        .background(Color.buffettPaper.ignoresSafeArea())
        .navigationTitle(symbol)
        .navigationBarTitleDisplayMode(.inline)
        .task { await store.loadResearch(symbol, includeReport: subscriptions.hasActiveSubscription) }
        .refreshable { await store.loadResearch(symbol, includeReport: subscriptions.hasActiveSubscription) }
        .onChange(of: subscriptions.hasActiveSubscription) { _, active in
            if active { Task { await store.loadResearch(symbol, includeReport: true) } }
        }
        .alert("研究暂时不可用", isPresented: Binding(
            get: { store.errorMessage != nil },
            set: { if !$0 { store.clearError() } }
        )) {
            Button("知道了", role: .cancel) { store.clearError() }
        } message: {
            Text(store.errorMessage ?? "请稍后重试。")
        }
        .safeAreaInset(edge: .bottom) {
            if !subscriptions.hasActiveSubscription {
                Button { showingSubscription = true } label: {
                    Label("订阅后解锁深度研究", systemImage: "crown.fill")
                        .frame(maxWidth: .infinity)
                }
                .buttonStyle(.borderedProminent)
                .tint(Color.buffettGreen)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
                .background(.thinMaterial)
            }
        }
        .sheet(isPresented: $showingSubscription) { SubscriptionView() }
    }
}

struct ReportSummary: View {
    let report: ResearchReport

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(report.name).font(.title2.weight(.bold)).foregroundStyle(Color.buffettGreen)
            Text(report.symbol + " · " + report.currency).font(.subheadline).foregroundStyle(.secondary)
            if let decision = report.decision {
                VStack(alignment: .leading, spacing: 8) {
                    Text(decision.title).font(.headline)
                    Text(decision.reason).font(.subheadline)
                    Text(decision.trigger).font(.caption).foregroundStyle(.secondary)
                }
                .padding(14)
                .background(Color.buffettGreen.opacity(0.08), in: RoundedRectangle(cornerRadius: 14))
            }
            HStack(spacing: 10) {
                MetricCard(title: "当前价格", value: money(report.price, currency: report.currency))
                MetricCard(title: "内在价值", value: money(report.fair, currency: report.currency))
                MetricCard(title: "参考价", value: money(report.buy, currency: report.currency))
            }
            if let risk = report.risk, !risk.isEmpty {
                Label(risk, systemImage: "exclamationmark.triangle")
                    .font(.caption)
                    .foregroundStyle(.orange)
            }
        }
        .padding(16)
        .background(.white, in: RoundedRectangle(cornerRadius: 18))
    }

    private func money(_ value: Double?, currency: String) -> String {
        guard let value else { return "—" }
        let symbol = currency == "USD" ? "$" : currency + " "
        return symbol + value.formatted(.number.precision(.fractionLength(2)))
    }
}

struct MetricCard: View {
    let title: String
    let value: String

    var body: some View {
        VStack(alignment: .leading, spacing: 5) {
            Text(title).font(.caption).foregroundStyle(.secondary)
            Text(value).font(.headline.monospacedDigit()).lineLimit(1).minimumScaleFactor(0.7)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

struct LimitedResearchView: View {
    let research: WebResearch

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(research.name ?? "公司研究").font(.title2.weight(.bold))
            if let assessment = research.assessment {
                Text(assessment.title).font(.headline)
                Text(assessment.reason)
                Text("下一步：" + assessment.check).font(.caption).foregroundStyle(.secondary)
            }
            if let gaps = research.gaps, !gaps.isEmpty {
                VStack(alignment: .leading, spacing: 7) {
                    Text("资料缺口").font(.headline)
                    ForEach(gaps, id: \.self) { Text("• " + $0).font(.caption) }
                }
            }
        }
        .padding(16)
        .background(.white, in: RoundedRectangle(cornerRadius: 18))
    }
}

struct OnlineEvidenceView: View {
    let research: WebResearch

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Label("联网研究", systemImage: "globe.americas.fill")
                .font(.headline)
                .foregroundStyle(Color.buffettGreen)
            if let overview = research.overview {
                Text("最新财务摘要 · \(overview.end ?? "")")
                    .font(.subheadline.weight(.medium))
                ForEach(overview.rows ?? []) { row in
                    HStack {
                        Text(row.label)
                        Spacer()
                        Text(row.value.formatted(.number.precision(.fractionLength(2))))
                            .monospacedDigit()
                    }
                    .font(.caption)
                }
            }
            if let comparison = research.comparison {
                Text("管理层指引：\(comparison.low.formatted(.number.precision(.fractionLength(1))))% 至 \(comparison.high.formatted(.number.precision(.fractionLength(1))))%")
                    .font(.caption)
            }
            if let industry = research.industry {
                Text("行业：\(industry.title)，样本 \(industry.count) 家")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            if let checked = research.checked {
                Text("核对时间 \(checked)").font(.caption2).foregroundStyle(.tertiary)
            }
        }
        .padding(16)
        .background(.white, in: RoundedRectangle(cornerRadius: 18))
    }
}

