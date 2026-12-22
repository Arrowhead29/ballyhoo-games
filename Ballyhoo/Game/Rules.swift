import Foundation
import JavaScriptCore

/// Runs the room and every game, which live in the `.js.txt` files. Use it from the main queue only.
final class Rules {
    /// The room first, then each game, in the order they sit on the shelf.
    static let scripts = ["room", "eights", "liars", "moonrise", "fictionary", "oddone", "zingers"]
    /// Each game's word lists, loaded under these names.
    static let data = ["words", "oddone", "oddtasks", "zingers", "fakes"]

    private let js: JSContext
    private let room: JSValue

    init?(scripts: [String], data: [String: String]) {
        guard let js = JSContext() else { return nil }
        js.exceptionHandler = { _, error in print("rules: \(error?.toString() ?? "unknown error")") }
        for script in scripts { js.evaluateScript(script) }
        // Everything crosses over as text, so nothing anyone types is ever run as code.
        js.evaluateScript("""
        Object.assign(Ballyhoo, {
          handleText: (key, text, now) => JSON.stringify(Ballyhoo.handle(key, JSON.parse(text), now)),
          viewText: (key, now) => JSON.stringify(Ballyhoo.view(key, now)),
          eventsText: () => JSON.stringify(Ballyhoo.events()),
          loadText: (name, text) => { Ballyhoo.load(name, JSON.parse(text)); },
          versionNow: () => Ballyhoo.version
        });
        """)
        guard let room = js.objectForKeyedSubscript("Ballyhoo"), room.isObject else { return nil }
        self.js = js
        self.room = room
        for (name, text) in data { call("loadText", name, text) }
    }

    private var now: Double { Date().timeIntervalSince1970 * 1000 }

    @discardableResult
    private func call(_ name: String, _ arguments: Any...) -> JSValue? {
        let value = room.invokeMethod(name, withArguments: arguments)
        return value?.isUndefined == false ? value : nil
    }

    var version: Int { Int(call("versionNow")?.toInt32() ?? 0) }

    /// `key` is a phone's own secret, or "host" for the app itself. Returns the answer as JSON.
    func handle(_ key: String, _ message: Data) -> Data {
        let answer = call("handleText", key, String(decoding: message, as: UTF8.self), now)?.toString()
        return Data((answer ?? #"{"ok":false,"why":""}"#).utf8)
    }

    func view(_ key: String) -> String { call("viewText", key, now)?.toString() ?? "{}" }

    func connected(_ key: String, _ on: Bool) { call("connected", key, on, now) }

    func tick() { call("tick", now) }

    /// Sounds and lines to say since the last time this was asked.
    func events() -> [[String: Any]] {
        guard let text = call("eventsText")?.toString(), text != "[]" else { return [] }
        return (try? JSONSerialization.jsonObject(with: Data(text.utf8))) as? [[String: Any]] ?? []
    }

    func save() -> String? { call("save")?.toString() }

    func restore(_ text: String) { call("restore", text, now) }
}
