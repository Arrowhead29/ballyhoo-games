import CoreImage.CIFilterBuiltins
import Observation
import SwiftUI
import UIKit

/// The little the app's own screens need to know, as `room.js.txt` describes it for "host".
struct RoomState: Decodable, Equatable {
    var phase = "lobby"
    var paused = false
    var game = "eights"
    // Newer fields are optional, so a missing one can't stop the whole view from reading.
    var tv: Bool?
}

/// Runs the whole night: the games, the page friends join on, the TV and the sound.
@MainActor
@Observable
final class Show {
    static let shared = Show()

    private(set) var room = RoomState()
    /// Like 192.168.1.20:8080. Nil when there's no Wi-Fi.
    private(set) var address: String?
    private(set) var qrCode: UIImage?
    var showsSettings = false

    @ObservationIgnored private var host: GameHost?
    @ObservationIgnored private let booth = Booth()
    @ObservationIgnored private var timer: Timer?
    @ObservationIgnored private var lastTV = false
    @ObservationIgnored private var ticks = 0
    /// This phone's own seat, kept between launches.
    @ObservationIgnored private let seat: String = {
        if let seat = UserDefaults.standard.string(forKey: "seat") { return seat }
        let seat = UUID().uuidString
        UserDefaults.standard.set(seat, forKey: "seat")
        return seat
    }()

    private init() {
        guard let host = GameHost(file: { Bundle.main.url(forResource: $0, withExtension: nil) }) else {
            assertionFailure("The game's files are missing")
            return
        }
        self.host = host
        host.changed = { [weak self] in MainActor.assumeIsolated { self?.refresh() } }
        host.happened = { [weak self] events in MainActor.assumeIsolated { self?.booth.play(events) } }
        #if DEBUG
        TestDoors.open(on: host)
        #endif
        Pages.shared.phoneKey = seat
        Pages.shared.act = { [weak self] message in self?.act(message) ?? Data() }
        Pages.shared.boss = { [weak self] message in self?.run(message) ?? Data() }
        Pages.shared.current = { [weak self] page in self?.view(for: page) ?? "{}" }
        Pages.shared.openSettings = { [weak self] in self?.showsSettings = true }
    }

    // MARK: Opening and closing

    /// Opens the room. Safe to call again whenever the app comes back to the front.
    func open() {
        guard let host else { return }
        if timer == nil {
            if let saved = try? String(contentsOf: Self.saveFile, encoding: .utf8) { host.rules.restore(saved) }
            run(["t": "hostKey", "key": seat])
            host.rules.connected(seat, true)
            TVDisplay.shared.show { WebScreen(page: .tv).ignoresSafeArea() }
            // Both take a moment the first time, so get them going before the game needs them.
            booth.warmUp()
            Pages.shared.warmUp()
            let timer = Timer(timeInterval: 0.1, repeats: true) { [weak self] _ in MainActor.assumeIsolated { self?.tick() } }
            RunLoop.main.add(timer, forMode: .common)
            self.timer = timer
        }
        host.server.start()
        UIApplication.shared.isIdleTimerDisabled = true
        findAddress()
        refresh()
    }

    func close() { save() }

    private func tick() {
        host?.tick()
        ticks += 1
        if ticks % 20 == 0 { findAddress() }
        if TVDisplay.shared.isConnected != lastTV {
            lastTV.toggle()
            run(["t": "tv", "on": lastTV])
        }
    }

    private func refresh() {
        guard let host, let state = try? JSONDecoder().decode(RoomState.self, from: Data(host.rules.view("host").utf8)) else { return }
        if state != room { room = state }
        Pages.shared.push()
        save()
    }

    private func view(for page: Pages.Page) -> String { host?.rules.view(page == .tv ? "tv" : seat) ?? "{}" }

    private static let saveFile = URL.applicationSupportDirectory.appending(path: "room.json")

    /// If iOS closes the app mid-game, it opens again where it was, paused.
    private func save() {
        guard let text = host?.rules.save() else { return }
        let file = Self.saveFile
        DispatchQueue.global(qos: .utility).async {
            try? FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
            try? text.write(to: file, atomically: true, encoding: .utf8)
        }
    }

    private func findAddress() {
        let found = WebServer.localAddress().map { "\($0):\(host?.server.port ?? 8080)" }
        guard found != address || (found != nil && qrCode == nil) else { return }
        address = found
        qrCode = found.flatMap { Self.qrCode("http://\($0)/") }
        Pages.shared.setRoom(qrCode: qrCode?.pngData(), address: found)
    }

    private static func qrCode(_ text: String) -> UIImage? {
        let filter = CIFilter.qrCodeGenerator()
        filter.message = Data(text.utf8)
        filter.correctionLevel = "M"
        guard let code = filter.outputImage?.transformed(by: CGAffineTransform(scaleX: 12, y: 12)),
              let image = CIContext().createCGImage(code, from: code.extent) else { return nil }
        return UIImage(cgImage: image)
    }

    // MARK: What this phone can do

    /// As the host: pick a game, start, pause and so on.
    @discardableResult
    func run(_ message: [String: Any]) -> Data { host?.handle("host", message) ?? Data() }

    /// As one of the players.
    @discardableResult
    func act(_ message: [String: Any]) -> Data { host?.handle(seat, message) ?? Data() }
}
