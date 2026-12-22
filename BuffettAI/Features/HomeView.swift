import SwiftUI

struct HomeView: View {
    @EnvironmentObject private var store: BuffettStore
    @Environment(\.locale) private var locale
    @State private var query = ""
    @State private var showingSubscription = false

    private var isEnglish: Bool {
        AppLocalization.isEnglish(locale: locale)
    }

    private var filteredItems: [CompanySummary] {
        guard !query.isEmpty else { return store.home?.items ?? [] }
        let value = query.lowercased()
        return (store.home?.items ?? []).filter {
            $0.symbol.lowercased().contains(value) || $0.displayName.lowercased().contains(value)
        }
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 16) {
                    hero
                    searchBox
                    if store.isLoading && store.home == nil {
                        ProgressView("正在读取研究首页…")
                            .frame(maxWidth: .infinity, alignment: .center)
                    } else {
                        companyList
                    }
                }
                .padding(.horizontal, 16)
                .padding(.vertical, 14)
            }
            .background(Color.buffettPaper.ignoresSafeArea())
            .scrollIndicators(.hidden)
            .navigationTitle(isEnglish ? "Research" : "研究首页")
            .toolbar {
                if AppConfig.subscriptionsEnabled {
                    ToolbarItem(placement: .topBarTrailing) {
                        Button { showingSubscription = true } label: {
                            Image(systemName: "crown")
                        }
                        .accessibilityLabel("查看订阅")
                    }
                }
            }
            .sheet(isPresented: $showingSubscription) { SubscriptionView() }
            .task { await store.loadHomeIfNeeded() }
            .refreshable { await store.loadHome() }
            .navigationDestination(for: String.self) { symbol in
                ResearchView(symbol: symbol)
            }
            .alert("提示", isPresented: Binding(get: { store.errorMessage != nil }, set: { if !$0 { store.clearError() } })) {
                Button("知道了", role: .cancel) { store.clearError() }
            } message: {
                Text(AppLocalization.message(store.errorMessage, locale: locale) ?? "")
            }
        }
    }

    private var hero: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("VALUE INVESTING")
                .font(.caption.weight(.semibold))
                .tracking(2)
                .foregroundStyle(Color.buffettGold)
            Text("把公司看懂，再谈价格")
                .font(.system(size: 30, weight: .bold, design: .serif))
                .foregroundStyle(Color.buffettGreen)
            Text("公开资料、估值推导和长期经营证据，集中在一份研究报告里。")
                .font(.subheadline)
                .foregroundStyle(.secondary)
        }
        .padding(18)
        .background(.white, in: RoundedRectangle(cornerRadius: 22, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).stroke(Color.black.opacity(0.04)))
        .shadow(color: .black.opacity(0.04), radius: 12, y: 5)
    }

    private var searchBox: some View {
        HStack(spacing: 10) {
            Image(systemName: "magnifyingglass")
                .foregroundStyle(.secondary)
            TextField("输入公司名称或股票代码", text: $query)
                .textInputAutocapitalization(.characters)
                .submitLabel(.search)
                .onSubmit { Task { await store.search(query) } }
            if !query.isEmpty {
                Button { query = ""; store.clearSearch() } label: {
                    Image(systemName: "xmark.circle.fill")
                        .foregroundStyle(.secondary)
                }
            }
        }
        .padding(14)
        .background(.white, in: RoundedRectangle(cornerRadius: 14))
        .overlay(RoundedRectangle(cornerRadius: 14).stroke(Color.black.opacity(0.06)))
        .shadow(color: .black.opacity(0.035), radius: 8, y: 3)
    }

    private var companyList: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("常用公司").font(.headline)
                Spacer()
                if let date = AppLocalization.date(store.home?.date, locale: locale) {
                    Text(date).font(.caption).foregroundStyle(.secondary)
                }
            }
            if !store.searchResults.isEmpty {
                ForEach(store.searchResults) { match in
                    NavigationLink(value: match.symbol) {
                        CompanyRow(
                            symbol: match.symbol,
                            name: store.home?.items.first(where: { $0.symbol == match.symbol })?.displayName(isEnglish: isEnglish) ?? match.company,
                            verdict: nil
                        )
                    }
                }
            }
            ForEach(filteredItems) { item in
                NavigationLink(value: item.symbol) {
                    CompanyRow(symbol: item.symbol, name: item.displayName(isEnglish: isEnglish), verdict: item.verdict)
                }
            }
        }
    }
}

struct CompanyRow: View {
    let symbol: String
    let name: String
    let verdict: String?
    @Environment(\.locale) private var locale

    var body: some View {
        HStack(spacing: 12) {
            RoundedRectangle(cornerRadius: 10)
                .fill(Color.buffettGreen.opacity(0.1))
                .frame(width: 42, height: 42)
                .overlay(Text(String(name.prefix(1))).font(.headline).foregroundStyle(Color.buffettGreen))
            VStack(alignment: .leading, spacing: 3) {
                Text(name).font(.body.weight(.medium))
                Text(symbol).font(.caption).foregroundStyle(.secondary)
            }
            Spacer()
            if let verdict = AppLocalization.verdict(verdict, locale: locale) {
                Text(verdict).font(.caption).foregroundStyle(.secondary).lineLimit(1)
            }
            Image(systemName: "chevron.right").font(.caption).foregroundStyle(.tertiary)
        }
        .padding(12)
        .background(.white, in: RoundedRectangle(cornerRadius: 14))
        .overlay(RoundedRectangle(cornerRadius: 14).stroke(Color.black.opacity(0.035)))
        .shadow(color: .black.opacity(0.035), radius: 7, y: 3)
    }
}

