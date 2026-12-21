import SwiftUI

struct ContentView: View {
    @AppStorage("appLanguage") private var appLanguage = AppLanguage.chinese.rawValue

    var body: some View {
        TabView {
            HomeView()
                .tabItem { Label("研究", systemImage: "chart.line.uptrend.xyaxis") }

            HistoryView()
                .tabItem { Label("记录", systemImage: "clock.arrow.circlepath") }

            WatchlistView()
                .tabItem { Label("自选", systemImage: "star") }

            SettingsView()
                .tabItem { Label("设置", systemImage: "gearshape") }
        }
        .tint(Color.buffettGreen)
        .environment(\.locale, Locale(identifier: appLanguage))
        .toolbarBackground(Color.buffettPaper, for: .tabBar)
        .toolbarBackground(.visible, for: .tabBar)
    }
}

extension Color {
    static let buffettGreen = Color(red: 0.05, green: 0.30, blue: 0.24)
    static let buffettGold = Color(red: 0.65, green: 0.47, blue: 0.22)
    static let buffettPaper = Color(red: 0.97, green: 0.96, blue: 0.92)
}

#Preview {
    ContentView()
        .environmentObject(BuffettStore())
        .environmentObject(SubscriptionManager())
}

