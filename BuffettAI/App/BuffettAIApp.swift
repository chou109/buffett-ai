import SwiftUI

@main
struct BuffettAIApp: App {
    @StateObject private var store = BuffettStore()
    @StateObject private var subscriptions = SubscriptionManager()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(store)
                .environmentObject(subscriptions)
                .task {
                    await subscriptions.loadProducts()
                    await store.loadHomeIfNeeded()
                }
        }
    }
}

