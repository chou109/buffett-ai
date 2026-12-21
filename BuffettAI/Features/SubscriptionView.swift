import StoreKit
import SwiftUI

struct SubscriptionView: View {
    @EnvironmentObject private var subscriptions: SubscriptionManager
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale

    private var isEnglish: Bool { locale.identifier.lowercased().hasPrefix("en") }

    private func productName(_ product: Product) -> String {
        guard isEnglish else { return product.id == AppConfig.monthlyProductID ? "研究订阅月度" : "研究订阅年度" }
        return product.id == AppConfig.monthlyProductID ? "Monthly Research Subscription" : "Annual Research Subscription"
    }

    private func productDescription(_ product: Product) -> String {
        guard isEnglish else { return "财报研究、估值推导和研究追问" }
        return "Financial research, valuation and follow-up questions"
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("解锁完整研究能力")
                            .font(.system(size: 30, weight: .bold, design: .serif))
                            .foregroundStyle(Color.buffettGreen)
                        Text("订阅用于支持持续更新的财报研究、估值推导和资料追问。")
                            .foregroundStyle(.secondary)
                    }
                    .padding(.top, 6)

                    VStack(alignment: .leading, spacing: 12) {
                        Label("最新财报和管理层指引", systemImage: "doc.text.magnifyingglass")
                        Label("估值推导和安全边际", systemImage: "chart.line.uptrend.xyaxis")
                        Label("研究记录和跨设备恢复", systemImage: "arrow.clockwise.icloud")
                    }
                    .font(.subheadline)
                    .padding(16)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(Color.buffettGreen.opacity(0.07), in: RoundedRectangle(cornerRadius: 18, style: .continuous))

                    if subscriptions.isLoading && subscriptions.products.isEmpty {
                        ProgressView("正在读取订阅方案…")
                            .frame(maxWidth: .infinity, minHeight: 120, alignment: .center)
                    } else if subscriptions.products.isEmpty {
                        Text("正式商品尚未在 App Store Connect 配置。当前仅可使用本地 StoreKit 测试。")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                            .padding(.vertical, 20)
                    } else {
                        VStack(spacing: 12) {
                            ForEach(subscriptions.products, id: \.id) { product in
                                Button { Task { await subscriptions.purchase(product) } } label: {
                                    HStack(spacing: 12) {
                                        VStack(alignment: .leading, spacing: 5) {
                                            Text(productName(product)).font(.headline)
                                            Text(productDescription(product))
                                                .font(.caption)
                                                .foregroundStyle(.secondary)
                                                .lineLimit(2)
                                        }
                                        Spacer(minLength: 8)
                                        Text(product.displayPrice)
                                            .font(.headline.monospacedDigit())
                                    }
                                    .padding(16)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                                    .background(.white, in: RoundedRectangle(cornerRadius: 18, style: .continuous))
                                    .overlay(RoundedRectangle(cornerRadius: 18, style: .continuous).stroke(Color.buffettGreen.opacity(0.12)))
                                    .shadow(color: .black.opacity(0.04), radius: 8, y: 4)
                                }
                                .foregroundStyle(.primary)
                            }
                        }
                    }

                    Text("订阅由 Apple 处理。购买前请查看完整价格和续费说明。研究内容仅供信息参考。")
                        .font(.caption2)
                        .foregroundStyle(.tertiary)
                        .padding(.top, 4)
                }
                .padding(.horizontal, 20)
                .padding(.bottom, 24)
            }
            .background(Color.buffettPaper.ignoresSafeArea())
            .scrollIndicators(.hidden)
            .navigationTitle("订阅")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .topBarTrailing) { Button("完成") { dismiss() } } }
        }
    }
}

