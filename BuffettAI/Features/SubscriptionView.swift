import StoreKit
import SwiftUI

struct SubscriptionView: View {
    @EnvironmentObject private var subscriptions: SubscriptionManager
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            VStack(alignment: .leading, spacing: 18) {
                Text("解锁完整研究能力")
                    .font(.system(size: 30, weight: .bold, design: .serif))
                    .foregroundStyle(Color.buffettGreen)
                Text("订阅用于支持持续更新的财报研究、估值推导和资料追问。")
                    .foregroundStyle(.secondary)
                VStack(alignment: .leading, spacing: 10) {
                    Label("最新财报和管理层指引", systemImage: "doc.text.magnifyingglass")
                    Label("估值推导和安全边际", systemImage: "chart.line.uptrend.xyaxis")
                    Label("研究记录和跨设备恢复", systemImage: "arrow.clockwise.icloud")
                }
                .font(.subheadline)
                if subscriptions.isLoading && subscriptions.products.isEmpty {
                    ProgressView("正在读取订阅方案…")
                        .frame(maxWidth: .infinity, alignment: .center)
                } else if subscriptions.products.isEmpty {
                    Text("正式商品尚未在 App Store Connect 配置。当前仅可使用本地 StoreKit 测试。")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                } else {
                    ForEach(subscriptions.products, id: \.id) { product in
                        Button { Task { await subscriptions.purchase(product) } } label: {
                            HStack {
                                VStack(alignment: .leading) {
                                    Text(product.displayName).font(.headline)
                                    Text(product.description).font(.caption).foregroundStyle(.secondary)
                                }
                                Spacer()
                                Text(product.displayPrice).font(.headline)
                            }
                            .padding(14)
                            .background(Color.buffettGreen.opacity(0.08), in: RoundedRectangle(cornerRadius: 14))
                        }
                        .foregroundStyle(.primary)
                    }
                }
                Spacer()
                Text("订阅由 Apple 处理。购买前请查看完整价格和续费说明。研究内容仅供信息参考。")
                    .font(.caption2)
                    .foregroundStyle(.tertiary)
            }
            .padding(22)
            .navigationTitle("订阅")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .topBarTrailing) { Button("完成") { dismiss() } } }
        }
    }
}

