// Runs the app's real rules and web server on a Mac, so Tools/play.py can play whole games on it.
//   swiftc -O Ballyhoo/Game/{Rules,WebServer,GameHost}.swift Tools/hosttest/main.swift -o hosttest
//   ./hosttest Ballyhoo
import Foundation

let root = URL(fileURLWithPath: CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "Ballyhoo")
func find(_ name: String) -> URL? {
    for folder in ["Game", "Web"] {
        let url = root.appendingPathComponent(folder).appendingPathComponent(name)
        if FileManager.default.fileExists(atPath: url.path) { return url }
    }
    return nil
}
func file(_ name: String) -> Data { find(name).flatMap { try? Data(contentsOf: $0) } ?? Data() }
guard let host = GameHost(file: find) else { fatalError("Couldn't load the game's files from \(root.path)") }
let hostKey = "host-seat-0000000000000000"
host.handle("host", ["t": "hostKey", "key": hostKey])
host.extra = { request in
    switch (request.method, request.path) {
    case ("GET", "/tv"): return .init(type: "text/html; charset=utf-8", body: file("tv.html"))
    // The app's own copy of the phone page, which knows it's the host's.
    case ("GET", "/hostpage"):
        let page = String(decoding: file("phone.html"), as: UTF8.self)
            .replacingOccurrences(of: "<head>", with: "<head><script>window.KEY='\(hostKey)';window.HOST=true</script>")
        return .init(type: "text/html; charset=utf-8", body: Data(page.utf8))
    case ("GET", "/displayitalic.woff2"): return .init(type: "font/woff2", body: file("displayitalic.woff2"))
    case ("GET", "/state"): return .init(body: Data(host.rules.view(request.query["key"] ?? "host").utf8))
    case ("GET", "/room"): return .init(body: Data(#"{"qr":"","address":""}"#.utf8))
    case ("POST", "/host"):
        guard let message = (try? JSONSerialization.jsonObject(with: request.body)) as? [String: Any] else { return .init(status: 400) }
        return .init(body: host.handle("host", message))
    case ("POST", "/restart"):
        // What the app does when it comes back from the background.
        DispatchQueue.main.async { host.server.start() }
        return .init(body: Data("{}".utf8))
    default: return nil
    }
}
guard host.server.start() else { fatalError("Couldn't start the server") }
print("Ballyhoo on port \(host.server.port), address \(WebServer.localAddress() ?? "none")")
fflush(stdout)
let timer = Timer(timeInterval: 0.1, repeats: true) { _ in host.tick() }
RunLoop.main.add(timer, forMode: .common)
RunLoop.main.run()
