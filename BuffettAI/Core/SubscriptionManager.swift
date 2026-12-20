import Combine
import Foundation
import StoreKit

@MainActor
final class SubscriptionManager: ObservableObject {
    @Published private(set) var products: [Product] = []
    @Published private(set) var purchasedProductIDs: Set<String> = []
    @Published private(set) var isLoading = false
    @Published var message: String?

    private var updatesTask: Task<Void, Never>?

    init() {
        updatesTask = listenForTransactions()
    }

    deinit {
        updatesTask?.cancel()
    }

    var hasActiveSubscription: Bool { !purchasedProductIDs.isDisjoint(with: AppConfig.productIDs) }

    func loadProducts() async {
        guard products.isEmpty else { return }
        isLoading = true
        defer { isLoading = false }
        do {
            products = try await Product.products(for: AppConfig.productIDs).sorted { $0.price < $1.price }
            await updateEntitlements()
        } catch {
            message = "订阅商品暂时不可用，请稍后重试。"
        }
    }

    func purchase(_ product: Product) async {
        isLoading = true
        defer { isLoading = false }
        do {
            let result = try await product.purchase()
            switch result {
            case .success(let verification):
                let transaction = try checkVerified(verification)
                await transaction.finish()
                await updateEntitlements()
            case .userCancelled:
                break
            case .pending:
                message = "购买正在等待确认。"
            @unknown default:
                message = "购买结果无法识别。"
            }
        } catch {
            message = "购买未完成，请稍后重试。"
        }
    }

    func restorePurchases() async {
        isLoading = true
        defer { isLoading = false }
        do {
            try await AppStore.sync()
            await updateEntitlements()
        } catch {
            message = "恢复购买失败，请确认已登录同一 Apple 账户。"
        }
    }

    private func listenForTransactions() -> Task<Void, Never> {
        // 当前 App 先用 StoreKit 2 读取本机权益。正式上线后，权益还必须由服务器
        // 校验交易并同步到账号，不能只信任客户端状态。
        Task { [weak self] in
            for await result in Transaction.updates {
                guard let self else { return }
                if let transaction = try? await self.checkVerified(result) {
                    await transaction.finish()
                    await self.updateEntitlements()
                }
            }
        }
    }

    private func updateEntitlements() async {
        var active = Set<String>()
        for await result in Transaction.currentEntitlements {
            if let transaction = try? checkVerified(result), transaction.revocationDate == nil {
                active.insert(transaction.productID)
            }
        }
        purchasedProductIDs = active
    }

    private func checkVerified<T>(_ result: VerificationResult<T>) throws -> T {
        switch result {
        case .verified(let signed): return signed
        case .unverified: throw SubscriptionError.failedVerification
        }
    }
}

private enum SubscriptionError: Error {
    case failedVerification
}

