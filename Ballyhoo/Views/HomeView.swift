import SwiftUI

/// The host's phone: the same page everyone plays on, with the host's controls switched on.
/// The page lays itself out for the Duo, one pane either side of the fold when it's open.
struct HomeView: View {
    @Environment(\.scenePhase) private var scenePhase
    @State private var wasAway = false
    private var show: Show { .shared }

    var body: some View {
        WebScreen(page: .phone)
            .ignoresSafeArea()
            .background(Color(red: 0.08, green: 0.05, blue: 0.04).ignoresSafeArea())
            .preferredColorScheme(.dark)
            .sheet(isPresented: Binding(get: { show.showsSettings }, set: { show.showsSettings = $0 })) { SettingsView() }
            .onAppear {
                show.open()
                Haptics.shared.prepare()
            }
            .onChange(of: scenePhase) { _, phase in
                // Opening Control Center to pick the TV only makes the app inactive, and the game goes on.
                if phase == .background {
                    wasAway = true
                    show.close()
                } else if phase == .active, wasAway {
                    wasAway = false
                    show.open()
                }
            }
    }
}
