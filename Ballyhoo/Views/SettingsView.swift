import SwiftUI

struct SettingsView: View {
    @Environment(\.dismiss) private var dismiss
    @AppStorage(AppSettings.soundsKey) private var sounds = true
    @AppStorage(AppSettings.narratorKey) private var narrator = true
    @AppStorage(AppSettings.hapticsKey) private var haptics = true

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    Toggle(isOn: $sounds) {
                        Label { Text("Sounds") } icon: { SettingsIcon(symbol: "speaker.wave.2.fill", color: .orange) }
                    }
                    Toggle(isOn: $narrator) {
                        Label { Text("Narrator") } icon: { SettingsIcon(symbol: "person.wave.2.fill", color: .indigo) }
                    }
                    Toggle(isOn: $haptics) {
                        Label { Text("Haptics") } icon: { SettingsIcon(symbol: "hand.tap.fill", color: .pink) }
                    }
                } footer: {
                    Text("Sounds and the narrator play from this phone and reach the TV through Screen Mirroring.")
                }
                Section("Putting it on the TV") {
                    Text("Open Control Center, tap Screen Mirroring and pick your TV. Friends join by scanning the code on the TV. They need to be on the same Wi-Fi as this phone. Guest networks that keep devices apart won\u{2019}t work, but this phone\u{2019}s own hotspot will.")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                }
                Section {
                    LabeledContent("Version", value: AppInfo.version)
                } footer: {
                    Text("Fictionary\u{2019}s words and definitions come from Webster\u{2019}s Revised Unabridged Dictionary (1913), which is in the public domain. Fonts: Fraunces and Figtree, under the SIL Open Font License.")
                }
            }
            .navigationTitle("Settings")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                }
            }
        }
        .preferredColorScheme(.dark)
    }
}
