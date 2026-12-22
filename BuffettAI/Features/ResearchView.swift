import SwiftUI
import UniformTypeIdentifiers

struct ResearchView: View {
    @EnvironmentObject private var store: BuffettStore
    @EnvironmentObject private var subscriptions: SubscriptionManager
    @Environment(\.locale) private var locale
    let symbol: String
    @State private var showingSubscription = false
    @State private var tab: ResearchTab = .overview
    @State private var note = ""
    @State private var isSaving = false
    @State private var saveMessage: String?
    @State private var showingImporter = false
    @State private var uploadMessage: String?

    private enum ResearchTab: String, CaseIterable, Identifiable {
        case overview = "判断"
        case derivation = "估值推导"
        case financials = "财务数据"
        case evidence = "证据来源"
        case chat = "继续追问"

        var id: String { rawValue }
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                if let report = store.report {
                    researchTabPicker
                    switch tab {
                    case .overview:
                        ReportSummary(report: report, isWatched: store.watchSymbols.contains(symbol))
                        if let online = report.checks?.online ?? store.research {
                            OnlineEvidenceView(research: online)
                        }
                        HStack {
                            Button {
                                showingImporter = true
                            } label: {
                                Label("导入财报", systemImage: "doc.badge.plus")
                            }
                            .buttonStyle(.bordered)
                            if let uploadMessage {
                                Text(AppLocalization.message(uploadMessage, locale: locale) ?? uploadMessage)
                                    .font(.caption).foregroundStyle(Color.buffettGreen)
                            }
                        }
                        VStack(alignment: .leading, spacing: 10) {
                            Text("保存研究判断").font(.headline)
                            TextField("记录风险、假设或下次复核条件（选填）", text: $note, axis: .vertical)
                                .lineLimit(2...4)
                                .textFieldStyle(.roundedBorder)
                            Button {
                                Task {
                                    isSaving = true
                                    if await store.saveDecision(report, note: note) {
                                        saveMessage = "判断已保存"
                                        note = ""
                                    }
                                    isSaving = false
                                }
                            } label: {
                                Label(isSaving ? "保存中…" : "保存当前判断", systemImage: "bookmark")
                                    .frame(maxWidth: .infinity)
                            }
                            .buttonStyle(.borderedProminent)
                            .tint(Color.buffettGreen)
                            .disabled(isSaving)
                            if let saveMessage {
                                Text(AppLocalization.message(saveMessage, locale: locale) ?? saveMessage)
                                    .font(.caption).foregroundStyle(Color.buffettGreen)
                            }
                        }
                        .padding(16)
                        .background(.white, in: RoundedRectangle(cornerRadius: 16))
                    case .derivation:
                        ValuationDerivationView(report: report)
                    case .financials:
                        FinancialsView(report: report)
                    case .evidence:
                        EvidenceView(report: report)
                    case .chat:
                        ResearchChatView(symbol: symbol, options: report.options)
                    }
                } else if let research = store.research {
                    LimitedResearchView(
                        research: research,
                        preferredName: store.home?.items.first(where: { $0.symbol == symbol })?.displayName(isEnglish: locale.identifier.lowercased().hasPrefix("en"))
                    )
                } else if store.isLoading {
                    VStack(spacing: 14) {
                        ProgressView()
                        Text(AppLocalization.message(store.phase, locale: locale)
                             ?? (AppLocalization.isEnglish(locale: locale) ? "Preparing research data…" : "正在准备研究资料…"))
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
        .task { await store.loadResearch(symbol, includeReport: !AppConfig.subscriptionsEnabled || subscriptions.hasActiveSubscription) }
        .refreshable { await store.loadResearch(symbol, includeReport: !AppConfig.subscriptionsEnabled || subscriptions.hasActiveSubscription) }
        .onChange(of: subscriptions.hasActiveSubscription) { _, active in
            if active { Task { await store.loadResearch(symbol, includeReport: true) } }
        }
        .alert("研究暂时不可用", isPresented: Binding(
            get: { store.errorMessage != nil },
            set: { if !$0 { store.clearError() } }
        )) {
            Button("知道了", role: .cancel) { store.clearError() }
        } message: {
            Text(AppLocalization.message(store.errorMessage, locale: locale)
                 ?? (AppLocalization.isEnglish(locale: locale) ? "Please try again." : "请稍后重试。"))
        }
        .fileImporter(
            isPresented: $showingImporter,
            allowedContentTypes: [.pdf, .plainText, .commaSeparatedText],
            allowsMultipleSelection: false
        ) { result in
            guard case .success(let urls) = result, let url = urls.first else { return }
            Task {
                let accessed = url.startAccessingSecurityScopedResource()
                defer { if accessed { url.stopAccessingSecurityScopedResource() } }
                if await store.uploadDocument(url, symbol: symbol) {
                    uploadMessage = "已导入 \(url.lastPathComponent)"
                }
            }
        }
        .safeAreaInset(edge: .bottom) {
            if AppConfig.subscriptionsEnabled && !subscriptions.hasActiveSubscription {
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

    private var researchTabPicker: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 8) {
                ForEach(ResearchTab.allCases) { item in
                    Button {
                        tab = item
                    } label: {
                        Text(LocalizedStringKey(item.rawValue))
                            .font(.caption.weight(.semibold))
                            .lineLimit(1)
                            .padding(.horizontal, 12)
                            .padding(.vertical, 9)
                            .foregroundStyle(tab == item ? .white : Color.buffettGreen)
                            .background(
                                tab == item ? Color.buffettGreen : Color.white,
                                in: Capsule(style: .continuous)
                            )
                            .overlay(Capsule(style: .continuous).stroke(Color.buffettGreen.opacity(0.12)))
                    }
                    .buttonStyle(.plain)
                    .accessibilityAddTraits(tab == item ? .isSelected : [])
                }
            }
            .padding(.vertical, 2)
        }
        .scrollClipDisabled()
    }
}

struct ReportSummary: View {
    let report: ResearchReport
    let isWatched: Bool
    @EnvironmentObject private var store: BuffettStore
    @Environment(\.locale) private var locale

    private var isEnglish: Bool {
        AppLocalization.isEnglish(locale: locale)
    }

    private var companyName: String {
        if isEnglish,
           let company = report.company,
           !company.isEmpty,
           company.caseInsensitiveCompare(report.symbol) != .orderedSame {
            return company
        }
        return report.name
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack {
                VStack(alignment: .leading, spacing: 4) {
                    Text(companyName).font(.title2.weight(.bold)).foregroundStyle(Color.buffettGreen)
                    Text(report.symbol + " · " + report.currency).font(.subheadline).foregroundStyle(.secondary)
                }
                Spacer()
                Button { Task { await store.toggleWatch(report.symbol) } } label: {
                    Image(systemName: isWatched ? "star.fill" : "star")
                        .foregroundStyle(isWatched ? Color.buffettGold : .secondary)
                }
                .accessibilityLabel(isWatched ? "取消自选" : "加入自选")
            }
            if let decision = report.decision {
                VStack(alignment: .leading, spacing: 8) {
                    Text(AppLocalization.decisionTitle(decision.title, locale: locale) ?? decision.title).font(.headline)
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
            if let trend = report.trend, trend.count > 1 {
                PriceTrendChart(points: trend, currency: report.currency)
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
            Text(LocalizedStringKey(title)).font(.caption).foregroundStyle(.secondary)
            Text(value).font(.headline.monospacedDigit()).lineLimit(1).minimumScaleFactor(0.7)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

struct LimitedResearchView: View {
    let research: WebResearch
    let preferredName: String?

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(preferredName ?? research.name ?? "公司研究").font(.title2.weight(.bold))
            if let assessment = research.assessment {
                Text(assessment.title).font(.headline)
                Text(assessment.reason)
                    Text("下一步：\(assessment.check)").font(.caption).foregroundStyle(.secondary)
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
    @Environment(\.locale) private var locale

    private var isEnglish: Bool {
        AppLocalization.isEnglish(locale: locale)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Label("联网研究", systemImage: "globe.americas.fill")
                .font(.headline)
                .foregroundStyle(Color.buffettGreen)
            if let overview = research.overview {
                let end = AppLocalization.date(overview.end, locale: locale) ?? overview.end ?? ""
                Text(isEnglish
                     ? "Latest financial summary · \(end)"
                     : "最新财务摘要 · \(end)")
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
                let low = comparison.low.formatted(.number.precision(.fractionLength(1)))
                let high = comparison.high.formatted(.number.precision(.fractionLength(1)))
                Text(isEnglish ? "Management guidance: \(low)% to \(high)%" : "管理层指引：\(low)% 至 \(high)%")
                    .font(.caption)
            }
            if let industry = research.industry {
                Text(isEnglish ? "Industry: \(industry.title), sample of \(industry.count)" : "行业：\(industry.title)，样本 \(industry.count) 家")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            if let checked = research.checked {
                let formatted = AppLocalization.date(checked, locale: locale) ?? checked
                Text(isEnglish ? "Checked at \(formatted)" : "核对时间 \(formatted)")
                    .font(.caption2)
                    .foregroundStyle(.tertiary)
            }
        }
        .padding(16)
        .background(.white, in: RoundedRectangle(cornerRadius: 18))
    }
}

struct ValuationDerivationView: View {
    let report: ResearchReport
    @EnvironmentObject private var store: BuffettStore
    @Environment(\.locale) private var locale
    @State private var manualGrowth = false
    @State private var growth = 8.0
    @State private var discount = 10.0
    @State private var terminal = 2.0
    @State private var safety = 25.0
    @State private var maintenance = 100.0

    private var isEnglish: Bool {
        locale.identifier.lowercased().hasPrefix("en")
    }

    init(report: ResearchReport) {
        self.report = report
        let options = report.options ?? .init()
        _manualGrowth = State(initialValue: options.growth != nil)
        _growth = State(initialValue: options.growth ?? report.growth ?? 8)
        _discount = State(initialValue: options.discount)
        _terminal = State(initialValue: options.terminal)
        _safety = State(initialValue: options.safety)
        _maintenance = State(initialValue: options.maintenance)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            if let fair = report.fair, let buy = report.buy {
                VStack(alignment: .leading, spacing: 10) {
                    Text("参考价推导").font(.headline).foregroundStyle(Color.buffettGreen)
                    Text(isEnglish
                         ? "The reference price is the price threshold after reserving a margin of safety. It is not a quote from Warren Buffett."
                         : "参考价是内在价值预留安全边际后的价格门槛，不等于巴菲特给出的报价。")
                        .font(.subheadline).foregroundStyle(.secondary)
                    HStack(spacing: 10) {
                        MetricCard(title: "基准内在价值", value: appMoney(fair, currency: report.currency))
                        MetricCard(title: "估值参考价", value: appMoney(buy, currency: report.currency))
                    }
                    if let options = report.options {
                        let safety = appNumber(options.safety, digits: 1)
                        let discount = appNumber(options.discount, digits: 1)
                        let terminal = appNumber(options.terminal, digits: 1)
                        Text(isEnglish
                             ? "Margin of safety \(safety)% · Discount rate \(discount)% · Terminal growth \(terminal)%"
                             : "安全边际 \(safety)% · 折现率 \(discount)% · 永续增速 \(terminal)%")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                }
                .padding(16)
                .background(Color.buffettGreen.opacity(0.08), in: RoundedRectangle(cornerRadius: 16))

                if let derivation = report.derivation {
                    VStack(alignment: .leading, spacing: 10) {
                        Text("计算过程").font(.headline)
                        if let normal = report.normal, let cashPerShare = report.cashPerShare {
                            let earnings = appNumber(normal / 100, digits: 2)
                            let base = report.base ?? report.currency
                            let cash = appMoney(cashPerShare, currency: report.currency)
                            Text(isEnglish
                                 ? "Normalized owner earnings \(earnings) hundred million \(base), with cash flow per share of \(cash)."
                                 : "常态股东盈余 \(earnings) 亿 \(base)，每股现金流基数 \(cash)。")
                        }
                        if let growth = report.growth {
                            let value = appNumber(growth, digits: 1)
                            Text(isEnglish
                                 ? "First five-year growth assumption is \(value)%, then it transitions toward terminal growth."
                                 : "前五年增长假设 \(value)%，再逐步过渡到永续增长。")
                        }
                        if let pvSum = derivation.pvSum, let terminal = derivation.discountCheck?.value ?? derivation.terminalAtTen {
                            let presentValue = appNumber(pvSum, digits: 2)
                            let terminalValue = appNumber(terminal, digits: 2)
                            Text(isEnglish
                                 ? "Present value of the first ten years of cash flow is \(presentValue), with terminal value of \(terminalValue), producing the base intrinsic value."
                                 : "前十年现金流现值 \(presentValue)，终值部分 \(terminalValue)，合计得到基准内在价值。")
                        }
                        if let rawBuy = derivation.rawBuy {
                            let value = appMoney(rawBuy, currency: report.currency)
                            Text(isEnglish
                                 ? "The unrounded discounted result is \(value). The reference price is rounded down to the nearest cent."
                                 : "未取整的折价结果 \(value)，页面参考价按分向下取整。")
                        }
                    }
                    .font(.subheadline)
                    .padding(16)
                    .background(.white, in: RoundedRectangle(cornerRadius: 16))
                }

                if let scenarios = report.scenarios, !scenarios.isEmpty {
                    VStack(alignment: .leading, spacing: 10) {
                        Text("情景估值").font(.headline)
                        ForEach(scenarios) { scenario in
                            HStack {
                            Text(isEnglish ? localizedScenarioLabel(scenario.label) : (scenario.label ?? "情景"))
                                Spacer()
                                Text(appMoney(scenario.value, currency: report.currency)).monospacedDigit()
                                if let growth = scenario.growth {
                                    Text(isEnglish
                                         ? "Growth \(appNumber(growth, digits: 1))%"
                                         : "增长 \(appNumber(growth, digits: 1))%")
                                        .font(.caption).foregroundStyle(.secondary)
                                }
                            }
                            .font(.subheadline)
                        }
                    }
                    .padding(16)
                    .background(.white, in: RoundedRectangle(cornerRadius: 16))
                }

                VStack(alignment: .leading, spacing: 10) {
                    Text("调整估值假设").font(.headline)
                    Toggle(isEnglish ? "Set first five-year growth manually" : "手动指定前五年增长率", isOn: $manualGrowth)
                    if manualGrowth {
                        Stepper(isEnglish ? "Growth rate \(appNumber(growth, digits: 1))%" : "增长率 \(appNumber(growth, digits: 1))%", value: $growth, in: -8...15, step: 0.5)
                    }
                    Stepper(isEnglish ? "Discount rate \(appNumber(discount, digits: 1))%" : "折现率 \(appNumber(discount, digits: 1))%", value: $discount, in: 5...20, step: 0.5)
                    Stepper(isEnglish ? "Terminal growth \(appNumber(terminal, digits: 1))%" : "永续增长 \(appNumber(terminal, digits: 1))%", value: $terminal, in: 0...5, step: 0.5)
                    Stepper(isEnglish ? "Margin of safety \(appNumber(safety, digits: 1))%" : "安全边际 \(appNumber(safety, digits: 1))%", value: $safety, in: 0...60, step: 1)
                    Stepper(isEnglish ? "Maintenance capex ratio \(appNumber(maintenance, digits: 0))%" : "维持性资本开支比例 \(appNumber(maintenance, digits: 0))%", value: $maintenance, in: 50...100, step: 5)
                    Button("按新假设重新计算") {
                        let options = AnalysisOptions(
                            growth: manualGrowth ? growth : nil,
                            discount: discount,
                            terminal: terminal,
                            safety: safety,
                            maintenance: maintenance,
                            price: report.price
                        )
                        Task { await store.recalculate(report.symbol, options: options) }
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(Color.buffettGreen)
                    .disabled(store.isLoading)
                }
                .font(.subheadline)
                .padding(16)
                .background(.white, in: RoundedRectangle(cornerRadius: 16))
            } else {
                Text("当前资料不满足现金流折现条件，暂不提供内在价值和参考价。")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
                    .padding(16)
                    .background(.white, in: RoundedRectangle(cornerRadius: 16))
            }
        }
    }
}

struct FinancialsView: View {
    let report: ResearchReport
    @Environment(\.locale) private var locale

    private var unknownPeriod: String {
        AppLocalization.isEnglish(locale: locale) ? "Unknown period" : "未知期间"
    }

    private let fields: [(String, KeyPath<FiscalSnapshot, Double?>)] = [
        ("营业收入", \.revenue), ("净利润", \.profit), ("经营现金流", \.ocf),
        ("资本开支", \.capex), ("自由现金流", \.fcf), ("现金", \.cash),
        ("长期债务", \.debt), ("股东权益", \.equity), ("股数", \.shares)
    ]

    private var periods: [FiscalSnapshot] {
        var values = report.history ?? []
        if let current = report.current, !values.contains(where: { $0.id == current.id }) {
            values.append(current)
        }
        return values.reversed()
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("财务数据").font(.headline).foregroundStyle(Color.buffettGreen)
            Text("以下数据按后端报告返回的财报口径展示，空白表示当前报告没有匹配到该字段。")
                .font(.caption).foregroundStyle(.secondary)
            if periods.isEmpty {
                Text("当前报告没有可展示的历史财报。")
                    .foregroundStyle(.secondary)
            } else {
                ForEach(fields.indices, id: \.self) { index in
                    let title = fields[index].0
                    let keyPath = fields[index].1
                    VStack(alignment: .leading, spacing: 6) {
                        Text(LocalizedStringKey(title)).font(.subheadline.weight(.medium))
                        ForEach(periods) { period in
                            let value = period[keyPath: keyPath].map { $0 / 100 }
                            HStack {
                                Text(AppLocalization.date(period.end, locale: locale) ?? period.period ?? unknownPeriod)
                                    .font(.caption).foregroundStyle(.secondary)
                                Spacer()
                                Text(appNumber(value, digits: 2))
                                    .font(.caption.monospacedDigit())
                            }
                        }
                    }
                    .padding(12)
                    .background(.white, in: RoundedRectangle(cornerRadius: 12))
                }
            }
        }
    }
}

struct EvidenceView: View {
    let report: ResearchReport
    @Environment(\.locale) private var locale

    private var isEnglish: Bool {
        AppLocalization.isEnglish(locale: locale)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("证据来源").font(.headline).foregroundStyle(Color.buffettGreen)
            if let sources = report.sources, !sources.isEmpty {
                VStack(alignment: .leading, spacing: 10) {
                    Text("财报与数据来源").font(.subheadline.weight(.semibold))
                    ForEach(sources) { source in
                        if let urlString = source.url, let url = URL(string: urlString) {
                            Link(destination: url) {
                                VStack(alignment: .leading, spacing: 3) {
                                    let end = AppLocalization.date(source.end, locale: locale) ?? source.end ?? ""
                                    Text("\(source.form ?? (isEnglish ? "Filing" : "财报")) · \(end)")
                                        .foregroundStyle(Color.buffettGreen)
                                    Text(AppLocalization.date(source.filed, locale: locale) ?? (isEnglish ? "Filing date unknown" : "披露日期未知"))
                                        .font(.caption).foregroundStyle(.secondary)
                                }
                            }
                        }
                    }
                }
                .padding(16)
                .background(.white, in: RoundedRectangle(cornerRadius: 16))
            }
            if let methods = report.methodSources, !methods.isEmpty {
                VStack(alignment: .leading, spacing: 10) {
                    Text("方法参考").font(.subheadline.weight(.semibold))
                    ForEach(methods) { source in
                        VStack(alignment: .leading, spacing: 4) {
                            if let urlString = source.url, let url = URL(string: urlString) {
                                let title = AppLocalization.methodTitle(source.title, locale: locale)
                                    ?? (isEnglish ? "Shareholder letter" : "股东信")
                                Link("\(source.year.map(String.init) ?? "") \(isEnglish ? "·" : "年 ·") \(title)", destination: url)
                                    .foregroundStyle(Color.buffettGreen)
                            }
                            if let text = source.text, !text.isEmpty {
                                Text(text).font(.caption)
                            }
                        }
                    }
                }
                .padding(16)
                .background(.white, in: RoundedRectangle(cornerRadius: 16))
            }
            if let quote = report.quoteUrl, let url = URL(string: quote) {
                Link("查看历史行情来源", destination: url)
                    .font(.subheadline)
                    .foregroundStyle(Color.buffettGreen)
            }
        }
    }
}

struct ResearchChatView: View {
    let symbol: String
    let options: AnalysisOptions?
    @EnvironmentObject private var store: BuffettStore
    @State private var question = ""
    @State private var answers: [AskResponse] = []
    @State private var isLoading = false
    @State private var errorMessage: String?
    @State private var selectedDocument = ""
    private let api = APIClient()

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("继续追问").font(.headline).foregroundStyle(Color.buffettGreen)
            Text("问题会发送到现有研究后端，并结合当前公司的研究资料回答。")
                .font(.caption).foregroundStyle(.secondary)
            if !store.documents.isEmpty {
                Picker("关联资料", selection: $selectedDocument) {
                    Text("不关联资料").tag("")
                    ForEach(store.documents) { document in
                        Text("\(document.name) · \(document.pages) 页").tag(document.id)
                    }
                }
                .pickerStyle(.menu)
            }
            ForEach(answers) { answer in
                VStack(alignment: .leading, spacing: 8) {
                    if let caseName = answer.`case`, !caseName.isEmpty {
                        Text(caseName).font(.caption.weight(.semibold)).foregroundStyle(Color.buffettGold)
                    }
                    Text(answer.answer).font(.subheadline)
                    if let sources = answer.sources, !sources.isEmpty {
                        Text("参考资料 \(sources.count) 条").font(.caption).foregroundStyle(.secondary)
                    }
                }
                .padding(14)
                .background(.white, in: RoundedRectangle(cornerRadius: 14))
            }
            if let errorMessage {
                Text(errorMessage).font(.caption).foregroundStyle(.red)
            }
            HStack(alignment: .bottom, spacing: 8) {
                TextField("例如：估值参考价是怎么算出来的？", text: $question, axis: .vertical)
                    .lineLimit(1...4)
                    .textFieldStyle(.roundedBorder)
                Button {
                    Task { await ask() }
                } label: {
                    Image(systemName: isLoading ? "hourglass" : "arrow.up.circle.fill")
                        .font(.title2)
                }
                .disabled(isLoading || question.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                .tint(Color.buffettGreen)
            }
        }
    }

    private func ask() async {
        let text = question.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }
        isLoading = true
        errorMessage = nil
        question = ""
        do {
            answers.append(try await api.ask(text, symbol: symbol, options: options, document: selectedDocument))
        } catch {
            errorMessage = error.localizedDescription
            question = text
        }
        isLoading = false
    }
}

struct PriceTrendChart: View {
    let points: [PricePoint]
    let currency: String
    @Environment(\.locale) private var locale

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text("收盘价走势").font(.caption.weight(.semibold))
                Spacer()
                if let last = points.last {
                    Text(appMoney(last.value, currency: currency))
                        .font(.caption.monospacedDigit())
                        .foregroundStyle(.secondary)
                }
            }
            GeometryReader { proxy in
                let values = points.map(\.value)
                let minimum = values.min() ?? 0
                let maximum = values.max() ?? 1
                let range = max(maximum - minimum, 0.0001)
                Path { path in
                    for (index, point) in points.enumerated() {
                        let x = proxy.size.width * CGFloat(index) / CGFloat(max(points.count - 1, 1))
                        let y = proxy.size.height * (1 - CGFloat((point.value - minimum) / range))
                        if index == 0 { path.move(to: CGPoint(x: x, y: y)) }
                        else { path.addLine(to: CGPoint(x: x, y: y)) }
                    }
                }
                .stroke(Color.buffettGreen, style: StrokeStyle(lineWidth: 2.5, lineCap: .round, lineJoin: .round))
                .background {
                    RoundedRectangle(cornerRadius: 8)
                        .fill(Color.buffettGreen.opacity(0.04))
                }
            }
            .frame(height: 120)
            if let first = points.first, let last = points.last {
                HStack {
                    Text(AppLocalization.date(first.date, locale: locale) ?? first.date)
                        .font(.caption2).foregroundStyle(.tertiary)
                    Spacer()
                    Text(AppLocalization.date(last.date, locale: locale) ?? last.date)
                        .font(.caption2).foregroundStyle(.tertiary)
                }
            }
        }
        .padding(12)
        .background(Color.buffettPaper, in: RoundedRectangle(cornerRadius: 12))
    }
}

private func appNumber(_ value: Double?, digits: Int = 2) -> String {
    guard let value else { return "—" }
    return value.formatted(.number.precision(.fractionLength(digits)))
}

private func appMoney(_ value: Double?, currency: String) -> String {
    guard let value else { return "—" }
    let symbol = currency == "USD" ? "$" : currency + " "
    return symbol + appNumber(value)
}

private func localizedScenarioLabel(_ label: String?) -> String {
    switch label {
    case "保守": return "Conservative"
    case "基准": return "Base"
    case "乐观": return "Optimistic"
    default: return label ?? "Scenario"
    }
}

