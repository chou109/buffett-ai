import SwiftUI

struct WatchlistView: View {
    @EnvironmentObject private var store: BuffettStore

    var body: some View {
        NavigationStack {
            List {
                if !store.watchSymbols.isEmpty {
                    ForEach(store.watchSymbols, id: \.self) { symbol in
                        NavigationLink(symbol) { ResearchView(symbol: symbol) }
                    }
                } else {
                    ContentUnavailableView("还没有自选公司", systemImage: "star", description: Text("在研究页面保存公司后，会显示在这里。"))
                }
            }
            .listStyle(.insetGrouped)
            .scrollContentBackground(.hidden)
            .background(Color.buffettPaper.ignoresSafeArea())
            .navigationTitle("我的自选")
            .refreshable { await store.loadHome() }
        }
    }
}

struct SettingsView: View {
    @EnvironmentObject private var subscriptions: SubscriptionManager
    @Environment(\.locale) private var locale
    @State private var showingSubscription = false
    @AppStorage("appLanguage") private var appLanguage = AppLanguage.chinese.rawValue

    var body: some View {
        NavigationStack {
            List {
                Section("语言") {
                    Picker("界面语言", selection: $appLanguage) {
                        Text("中文").tag(AppLanguage.chinese.rawValue)
                        Text("English").tag(AppLanguage.english.rawValue)
                    }
                    .pickerStyle(.segmented)
                }
                if AppConfig.subscriptionsEnabled {
                    Section("订阅") {
                        HStack {
                            Label("研究订阅", systemImage: "crown")
                            Spacer()
                            Text(subscriptions.hasActiveSubscription ? "已激活" : "未订阅")
                                .foregroundStyle(subscriptions.hasActiveSubscription ? Color.buffettGreen : .secondary)
                        }
                        Button("查看订阅方案") { showingSubscription = true }
                        Button("恢复购买") { Task { await subscriptions.restorePurchases() } }
                    }
                }
                Section("关于") {
                    Link("隐私政策", destination: AppConfig.privacyPolicyURL)
                    Link("服务条款", destination: AppConfig.termsURL)
                    Link("支持与反馈", destination: AppConfig.supportURL)
                    Link("研究网站", destination: URL(string: "https://macmini.blog")!)
                    Text("Buffett AI · 研究工具版本")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            }
            .listStyle(.insetGrouped)
            .scrollContentBackground(.hidden)
            .background(Color.buffettPaper.ignoresSafeArea())
            .navigationTitle("设置")
            .sheet(isPresented: $showingSubscription) { SubscriptionView() }
            .alert("提示", isPresented: Binding(get: { subscriptions.message != nil }, set: { if !$0 { subscriptions.message = nil } })) {
                Button("知道了", role: .cancel) { subscriptions.message = nil }
            } message: {
                Text(AppLocalization.message(subscriptions.message, locale: locale) ?? "")
            }
        }
    }
}

