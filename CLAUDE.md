# Ballyhoo

Card games, dice, hidden roles and party games for the whole living room. The TV is the table and every phone is a private hand.

Native Swift (SwiftUI, with UIKit where it's needed), iOS 17 and later, no third-party packages. Made from Kyle's app-starter repo. It's called **Ballyhoo Games** in App Store Connect and **Ballyhoo** under the icon.

## Layout

- `Ballyhoo/App/`: the app's entry point, `AppInfo` and `AppSettings` (sounds, narrator, haptics).
- `Ballyhoo/Kit/`: shared pieces that come with every app.
  - `Style.swift`: glass panels, button styles, settings icons.
  - `Keyboard.swift`: `.keyboardDismissButton()`. Put it in every NavigationStack with a text field, sheets included.
  - `Haptics.swift`: `Haptics.shared.play(.click)`.
  - `Duo.swift`: `DuoPanes` for two panes either side of the fold, and `.onDuoHinge`.
  - `TVDisplay.swift`: `TVDisplay.shared.show { … }` puts any view on a connected TV.
- `Ballyhoo/Game/`: the rules, in plain JavaScript with no idea about screens or networks. The app runs them with JavaScriptCore and `Tools/` runs them with Node, so whole games can be tested without a Mac. They're `.txt` because Xcode may leave `.js` files out of the app.
  - `room.js.txt` is the room: joining, seats, colors, which game is up, the room's vote on the next game, teaching, pausing, tonight's wins, and the clock every game runs on. Each game adds itself with `Ballyhoo.add()`.
  - `eights.js.txt`, `liars.js.txt`, `moonrise.js.txt`, `fictionary.js.txt`, `oddone.js.txt`, `zingers.js.txt`: one game each. A game has `start`, `tick`, `view`, `act` and optionally `skip`, `options`, `teach`, `late`, and `bots: true` with a `bot(c, g, id)` that makes one move for a computer player.
  - `oddone.json`: Odd One Out's 36 categories of 16 words each. `oddtasks.json`: its action rounds' tasks (hands up, point, fingers, faces). Our own lists, with no brand names.
  - `zingers.json`: Zingers' prompts, and the ready-made answers computer players use and "Stuck? Get an idea" hands out. `fakes.json`: made-up definitions in an old dictionary's voice, by part of speech, for computer players in Fictionary. All our own.
  - A new script or data file goes in `Rules.scripts` or `Rules.data`, `Tools/dev.mjs`, `Tools/sim.mjs` and the file check in `ios.yml`.
  - `words.json`: Fictionary's 304 words and their real definitions, from Webster's Revised Unabridged Dictionary (1913), which is in the public domain. They're the dictionary's own words, cut to the first sense, with the transcription's typos fixed.
  - `Rules.swift` runs the rules, `WebServer.swift` is the Wi-Fi server (Draft Night's, unchanged), and `GameHost.swift` ties the two together. None of them know about the app, so `Tools/hosttest` can run them on a Mac.
  - `Show.swift` adds everything else: the TV, sound, QR code, saving. `Pages.swift` hosts the two web pages the app shows itself.
- `Ballyhoo/Web/`: `tv.html` is the table and `phone.html` is what everyone plays on, the host included. Each is one file with no libraries. Fonts are Fraunces (`display.woff2`) and Figtree (`text.woff2`), both under the SIL Open Font License.
- `Ballyhoo/Audio/`: the sounds and `Booth.swift`, which plays them and the narrator. `Tools/sounds.py` makes every sound from scratch.
- `Ballyhoo/Views/`: `HomeView` is the host's copy of the phone page, full screen. `SettingsView` opens from the gear on the host's page.
- `Config/Info.plist`: only what the build settings can't hold.

The Xcode project picks up new files in `Ballyhoo/` by itself, so never edit the project file to add one.

An app that talks to other devices on the Wi-Fi needs `NSLocalNetworkUsageDescription` in `Config/Info.plist`, plus `NSBonjourServices` for anything it finds by Bonjour. An app that uses the camera, microphone or similar needs that permission's text too, or iOS closes it.

## What Kyle wants it to be

- **One app with many games, played together in the living room.** The TV is the table everyone looks at. Each phone is a private hand: cards, dice under a cup, a secret role, a written answer. The more people, the better (up to 12).
- **Play feels physical.** Hold the screen to see your cards, slide to pick one, flick it up to play it on the TV. Hold the cup to peek at your dice. Hold the card to see your role.
- **The app does the work:** shuffles, deals, enforces the rules, keeps score and teaches each game the first time it comes up that night.
- **Only classic games nobody owns, or our own originals.** No names or art from Uno, Catan, Jackbox, Balderdash, Ultimate Werewolf or any other brand. Moonrise is our own take on Werewolf, set in the village of Brambleby.
- His group is adults who already play Werewolf or Mafia and word or drawing games. So far: Crazy Eights, Liar's Dice, Moonrise, Fictionary, Odd One Out and Zingers. Later: Spades, Euchre, Hearts, dominoes, and maybe our own takes on a percentage-guessing game (polling the room, not survey data) and a headline game where your answers end up in fake posts.
- Premium and clean, like a game you'd pay for, with lively, playful energy. Cards and tables must look great on a big TV. The mockups he approved are the reference: https://claude.ai/artifact/RJ6MYq4giw67BptwEDbvJ6

## How a night works

- The host opens Ballyhoo and mirrors to the TV. Friends scan the QR code, type a name and pick a color. The host plays from their own phone too, or taps "Just run the table".
- The host picks a game and its options, or puts every game that fits the crowd to a **room vote** (`poll`). The first time a game comes up that night, the TV and phones teach it in a few steps (`teach`), and the host can skip that.
- After a game, everyone's **wins tonight** carry over, and the host taps Play again or picks another. Same seats, nobody scans again.
- **Computer players** (`bot` in the room): the host adds them between games, for testing alone or filling out a small table. They play Crazy Eights, Liar's Dice, Fictionary and Zingers, at a human pace (`bots()` in the room). Moonrise and Odd One Out are played out loud in person, so they sit those out, and a game won't start if that leaves too few people. Computer players never count as away, can't be claimed, and vote nowhere but in their game.
- **Latecomers** can scan any time. Crazy Eights deals them in at the next hand, Fictionary at the next word, and Odd One Out and Zingers at the next round (`late` and `c.latecomers()`). Liar's Dice and Moonrise wait for the next game.
- **A phone that goes away** gets a "Phone away" badge. After `AWAY_MS` on its turn, the game makes a safe move for it, so nobody waits. Someone on a new browser taps their name to take their seat back, but only once the old page is gone.
- **The game clock stands still while paused** (`clock()` in the room). If iOS closes the app, it opens where it was, paused.

## The games

- **Crazy Eights:** match the top card's number or suit, or play an eight and pick the suit. Can't go? Draw one card, then play or pass. 7 cards each for two players, 5 otherwise, and two decks above 5 players. Going out scores the cards everyone else holds: eights 50, faces 10, aces 1. One hand by default, or 3 or 5 hands for the most points.
- **Liar's Dice:** everyone rolls under a cup and bids on how many of one face are on the whole table. Raise to more dice, or the same number of a bigger face, or call Liar. Whoever's wrong loses a die. Ones are wild and can't be bid on, unless the host turns that off. 5 dice each by default, or 3 for a quick game.
- **Moonrise:** wolves (1 below 7 players, 2 below 12, then 3), a seer, a healer from 6 players, the rest villagers. Night: wolves take someone, the seer checks someone, the healer protects someone. Day: talk, then vote someone out, or no one. Most of the village tapping Ready starts the vote early. The village wins when the wolves are gone; the wolves win once they match the rest.
- **Fictionary:** a real, ridiculous word; everyone writes a fake definition; the real one is mixed in; everyone votes. Finding the real one scores 2, and each vote your fake gets scores 1. Someone who knows the word can swap it, twice a round. Every definition is tidied the same way (capital, closing period) so nothing gives the real one away.

- **Odd One Out:** the TV shows a category and 16 words. Everyone's phone has the secret word except one player's. Going around the room, each player says one hinting word out loud and taps Done. Then everyone talks it over and votes. Each vote on the odd one out scores 1. The odd one out scores 3 for getting away with it, or 2 for being caught but guessing the word. 5 rounds by default, and nobody is the odd one out twice running.
  - **Action rounds** (`play`: words and actions by default, which alternates, or words only, or actions only): everyone's card has a task (raise your hand if, point at whoever, hold up fingers, make a face) except the odd one out's, who only knows the kind. The TV counts three and everyone does it at once, then the TV shows the task and the room talks and votes. No guess at the end. The task never shows on the TV or the odd one out's phone before the count is done.
- **Zingers:** our own take on head-to-head answer games. Each player gets two prompts a round, and each prompt goes to two players. Everyone else votes for the funnier answer without knowing who wrote it. The matchup's 1000 points (2000 in round 2) split by the share of votes, plus 250 (500) for taking every vote, a Zinger. The same answer from both is a Jinx and scores nothing; no answer forfeits. Then a final where everyone answers one prompt and each vote is worth 500. Two rounds and a final by default.

## Privacy at the table

- Hands, dice and roles stay face-down until a finger is on them. "Keep my hand showing" is there for anyone who wants it.
- **In Odd One Out, the odd one out's screen looks like everyone else's** until the card is held. The card says either the word or "Odd one out", in the same layout.
- **In Moonrise, every role's screen looks the same.** Everyone picks from the same list of names (anyone alive but themselves) and the prompt never says what the pick does. Only the held role card says. A wolf who picks another wolf just doesn't count. Never give a role its own color, wording or list.
- The TV never shows anything private. Friends' phones make no sound.

## Things that bite

- **The iPhone plays every sound.** A web page nobody has touched stays silent on a real iPhone, so `tv.html` and `phone.html` never make any. The rules send events and `Booth.swift` plays them natively, with the playback category so silent mode doesn't mute them. Screen Mirroring carries them to the TV. (Monster Feeder learned this the hard way. If sound ever has to come from a web page, follow its rules: start only on a finger lifting, with a silent clip looping underneath.)
- **Sizing text must use whole numbers, and `fit()` needs a box with a fixed width.** A box that shrinks to its text never fits and drops to the smallest size. Fraunces' tall letters reach past their line, so `fit()` lets that much spill.
- **Dice and anything else sized in % padding** take it from the parent's width, not their own. Give them padding in px.
- **Newer fields in the host's view are optional in `RoomState`.** Swift's decoding fails on a missing key, and then the app stops updating.
- **Lists in `phone.html` redraw only when they change** (`draw`). Rebuilding a button under someone's finger loses the tap.
- **Nothing slow on the main thread.** The rules, the server's answers and the clock all run there. `Booth` has its own queue.
- **The server uses plain sockets on purpose.** iOS asks for local network permission when an app reaches out, not when phones connect to it, so nobody sees a prompt. iOS also breaks the socket while the app is asleep, so `Show.open()` starts it again on the same port.
- **Friends' phones would dim.** Keeping a screen on needs https, which a phone on Wi-Fi can't offer. `stayAwake()` plays a tiny video with a silent sound track instead. It may pause music on that phone. Don't mute it or mark it as looping, or it stops working.
- Wi-Fi that keeps devices apart (hotels, some guest networks) can't work. The iPhone's own hotspot can.
- Seat colors live in `PAINT` in `room.js.txt`. The third value is the ink for initials on that color; keep it readable.

## Trying it

- `node Tools/dev.mjs` runs it on a computer: phones at `localhost:8080`, the host's phone at `/hostpage`, the TV at `/tv`.
- `node Tools/sim.mjs 25` plays quick games of every game against the rules with random moves, dropouts, a late joiner, a room vote and a restart from the save.
- `python3 Tools/play.py eights 4 --shots folder` plays a whole game with real browsers: everyone joins (one tries a taken name), the host picks the game, someone reloads, someone comes back in a new browser and takes their seat, and someone arrives late. One Crazy Eights player holds, slides and flicks. Use `liars`, `moonrise`, `fictionary`, `oddone` or `zingers` for the others, `--wide` for an open Duo, `--bots 3` to add computer players first (`eights 1 --bots 3` is one person against three), and `--shots` to look at every screen.
- Every push plays every game in WebKit against the app's real server, on a Mac runner.

## Building and shipping

There's no Mac. Everything compiles on GitHub's `xcode-27` runners.

- **Every push to main** compiles the app unsigned (`.github/workflows/ios.yml`). Follow it with `gh run watch <id> --exit-status`, and read a failure with `gh run view <id> --log-failed`.
- **TestFlight** builds run from the **app-starter** repo, which holds the signing secrets. Attach it with push access too, then:

  ```
  gh workflow run ship.yml -R Arrowhead29/app-starter --ref main -f repo=ballyhoo-games
  ```

- The first Ship for a new app registers `app.ballyhoo.ios` and stops, because only Kyle can make the app's record in App Store Connect. The run's summary has the steps. After that, every run ships.
- The repo has to stay public: the `xcode-27` runners are free for public repos, and Ship can't read a private one.

## Working with Kyle

- Keep answers terse and direct.
- **Commit and ship without asking.** Kyle has given standing permission: push to main, wait for the compile to pass, then run Ship. Don't stop to ask first, and don't report build numbers.
- He tests on a real **iPhone Duo** and an iPad Pro. Say plainly what hasn't been tried on a device.
- Look up unfamiliar hardware and new iOS APIs rather than guessing.
- Secrets live only in app-starter's GitHub secrets, and Kyle sets them himself. Never ask for their values in chat.
- Never accept Apple's or anyone else's agreements or terms on his behalf.
- No running costs: no servers or paid services unless he says so.

## Design

- Clean and Apple-like. Premium, but not overdone, with the lively energy the name promises: carnival red and marigold over each game's own table (green felt, a walnut bar top, Brambleby at night, an oxblood library).
- It has to work well on both Duo screens. The cover screen is about 466×678pt; the open inner screen is about 951×669pt with the fold down the middle. Nothing important sits on the fold: from 820px wide, `phone.html` splits into two panes with a gap down the middle.
- Held sideways, the Duo keeps the time and battery in a column down the right edge, so respect the right-hand safe area.
