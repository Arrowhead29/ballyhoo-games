import AVFoundation

/// Every sound in the room, and the voice that reads the table out loud. They all play from this
/// phone, never from the TV's page, because a web page nobody has touched stays silent on a real
/// iPhone. Screen Mirroring carries them to the TV.
///
/// It all runs on a queue of its own: waking up audio and looking through the voices can each take
/// seconds, and the game has to keep moving.
final class Booth: @unchecked Sendable {
    private let queue = DispatchQueue(label: "booth", qos: .userInitiated)
    private var players: [String: AVAudioPlayer] = [:]
    private var voice: AVSpeechSynthesizer?
    private var chosen: AVSpeechSynthesisVoice?
    private var ready = false
    /// Goes up when the game moves on, so anything still waiting from before gets dropped.
    private var cue = 0

    static let names = ["open", "join", "tick", "tap", "win", "deal", "flick", "eight", "draw", "pass", "shuffle", "last", "out",
                        "rattle", "settle", "bid", "liar", "lift", "lose", "night", "dawn", "gong", "banish", "word", "fooled", "real", "scores"]

    /// Gets everything ready before the first sound is needed.
    func warmUp() { queue.async { self.prepare() } }

    func play(_ events: [[String: Any]]) {
        for event in events {
            if event["cut"] != nil {
                queue.async { self.cue += 1 }
                continue
            }
            let wait = (event["after"] as? Double ?? 0) / 1000
            let sound = event["sound"] as? String
            let line = event["say"] as? String
            let time = DispatchTime.now() + wait
            queue.async {
                let cue = self.cue
                self.queue.asyncAfter(deadline: time) {
                    guard cue == self.cue else { return }
                    if let sound { self.play(sound) }
                    if let line { self.say(line) }
                }
            }
        }
    }

    // MARK: On the queue

    private func prepare() {
        guard !ready else { return }
        ready = true
        // Plays with the phone on silent, and over anyone's music rather than stopping it.
        try? AVAudioSession.sharedInstance().setCategory(.playback, options: .mixWithOthers)
        try? AVAudioSession.sharedInstance().setActive(true)
        for name in Self.names {
            guard let file = Bundle.main.url(forResource: name, withExtension: "m4a") else { continue }
            players[name] = try? AVAudioPlayer(contentsOf: file)
            players[name]?.prepareToPlay()
        }
        chosen = Self.bestVoice()
        voice = AVSpeechSynthesizer()
    }

    private func play(_ name: String) {
        guard AppSettings.sounds else { return }
        prepare()
        guard let player = players[name] else { return }
        player.currentTime = 0
        player.play()
    }

    private func say(_ line: String) {
        guard AppSettings.narrator else { return }
        prepare()
        if voice?.isSpeaking == true { voice?.stopSpeaking(at: .immediate) }
        let words = AVSpeechUtterance(string: line)
        words.voice = chosen
        words.rate = AVSpeechUtteranceDefaultSpeechRate * 0.98
        words.pitchMultiplier = 1.0
        voice?.speak(words)
    }

    /// The best English voice on this phone. Better ones can be downloaded in Settings, under
    /// Accessibility, and get picked up by themselves.
    private static func bestVoice() -> AVSpeechSynthesisVoice? {
        let better = AVSpeechSynthesisVoice.speechVoices()
            .filter { $0.language.hasPrefix("en") && $0.quality != .default && !$0.voiceTraits.contains(.isNoveltyVoice) }
            .max { a, b in
                (a.quality.rawValue, a.language == "en-US" ? 1 : 0) < (b.quality.rawValue, b.language == "en-US" ? 1 : 0)
            }
        return better ?? AVSpeechSynthesisVoice(language: "en-US")
    }
}
