import SwiftUI
import WidgetKit

// The morning on the Home Screen and the Lock Screen: her score for the day,
// the line of the day, the Moon, and the person today's sky moves most.
// Everything comes from GET /api/widget (docs/widget.md), with the app's own
// session from the shared Keychain. First names only, never a mood or a
// check-in: a widget is seen by whoever picks up the phone.

// ------------------------------------------------------------------ the data

struct WidgetDay: Codable {
    struct Line: Codable { let text: String }
    struct Person: Codable {
        let name: String
        let score: Double
        let delta: Double?
        let lasts: String?
        let url: String?
    }
    let date: String
    let my_score: Double?
    let band: String?
    let line: Line?
    let moon_sign: String?
    let moon_phase: String?
    let top: Person?
    let url: String?
}

enum DayState { case ok, signedOut, unavailable }

/// Scores arrive as decimals (39.8); the widget shows whole numbers.
func whole(_ v: Double?) -> String { v.map { String(Int($0.rounded())) } ?? "–" }

struct DayEntry: TimelineEntry {
    let date: Date
    let day: WidgetDay?
    let state: DayState
}

enum Feed {
    /// The server the app signed in to; the build's own setting for a session
    /// saved before the app said which (a store build: mysignapp.com either way).
    static func api(_ session: SharedSession.Session) -> String {
        session.api ?? (Bundle.main.object(forInfoDictionaryKey: "MySignAPI") as? String)
            .flatMap { $0.isEmpty ? nil : $0 } ?? "https://mysignapp.com"
    }
    private static let store = UserDefaults.standard
    private static let keptDay = "widget.day", keptTag = "widget.etag"

    static var kept: WidgetDay? {
        store.data(forKey: keptDay).flatMap { try? JSONDecoder().decode(WidgetDay.self, from: $0) }
    }

    /// The kept day, only while it is still today here. After midnight a failed
    /// fetch shows "Your day will show here soon", never yesterday's score as today's.
    static var keptToday: WidgetDay? {
        guard let day = kept else { return nil }
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.timeZone = .current
        f.dateFormat = "yyyy-MM-dd"
        return day.date == f.string(from: Date()) ? day : nil
    }

    /// Signed out: yesterday's day must not stay on the screen.
    static func forget() {
        store.removeObject(forKey: keptDay)
        store.removeObject(forKey: keptTag)
    }

    static func fetch(family: String) async -> (WidgetDay?, DayState) {
        guard let session = SharedSession.read() else {
            forget()
            return (nil, .signedOut)
        }
        let fallback = keptToday
        guard let url = URL(string: api(session) + "/api/widget") else {
            return (fallback, fallback == nil ? .unavailable : .ok)
        }
        var req = URLRequest(url: url, timeoutInterval: 15)
        req.setValue("Bearer \(session.token)", forHTTPHeaderField: "Authorization")
        req.setValue("ios-app", forHTTPHeaderField: "X-Client")
        req.setValue(family, forHTTPHeaderField: "X-Widget")
        req.setValue(TimeZone.current.identifier, forHTTPHeaderField: "X-Tz")
        if kept != nil, let tag = store.string(forKey: keptTag) {
            req.setValue(tag, forHTTPHeaderField: "If-None-Match")
        }
        req.cachePolicy = .reloadIgnoringLocalCacheData
        do {
            let (data, resp) = try await URLSession.shared.data(for: req)
            let code = (resp as? HTTPURLResponse)?.statusCode ?? 0
            if code == 304, let day = kept { return (day, .ok) }
            if code == 401 { forget(); return (nil, .signedOut) }
            guard code == 200, let day = try? JSONDecoder().decode(WidgetDay.self, from: data) else {
                return (fallback, fallback == nil ? .unavailable : .ok)
            }
            store.set(data, forKey: keptDay)
            store.set((resp as? HTTPURLResponse)?.value(forHTTPHeaderField: "ETag"), forKey: keptTag)
            return (day, .ok)
        } catch {
            return (fallback, fallback == nil ? .unavailable : .ok)
        }
    }
}

struct Provider: TimelineProvider {
    static let sample = WidgetDay(
        date: "", my_score: 72, band: "high",
        line: .init(text: "Say the thing you've been rehearsing. It lands better today."),
        moon_sign: "Leo", moon_phase: "Waxing Gibbous",
        top: .init(name: "Maya", score: 81, delta: 9, lasts: "through tomorrow", url: nil), url: "/app")

    func placeholder(in context: Context) -> DayEntry {
        DayEntry(date: Date(), day: Self.sample, state: .ok)
    }

    func getSnapshot(in context: Context, completion: @escaping (DayEntry) -> Void) {
        if context.isPreview { return completion(placeholder(in: context)) }
        Task {
            let (day, state) = await Feed.fetch(family: Self.name(context.family))
            completion(DayEntry(date: Date(), day: day, state: state))
        }
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<DayEntry>) -> Void) {
        Task {
            let (day, state) = await Feed.fetch(family: Self.name(context.family))
            let now = Date()
            // Every 45 minutes, and just after midnight so a new day shows up on time.
            let midnight = Calendar.current.nextDate(after: now, matching: DateComponents(hour: 0, minute: 2),
                                                     matchingPolicy: .nextTime) ?? now.addingTimeInterval(3600)
            let next = min(now.addingTimeInterval(state == .signedOut ? 6 * 3600 : 45 * 60), midnight)
            completion(Timeline(entries: [DayEntry(date: now, day: day, state: state)], policy: .after(next)))
        }
    }

    static func name(_ family: WidgetFamily) -> String {
        switch family {
        case .systemSmall: return "small"
        case .systemMedium: return "medium"
        case .accessoryInline: return "inline"
        case .accessoryRectangular: return "rectangular"
        case .accessoryCircular: return "circular"
        default: return "other"
        }
    }
}

// ----------------------------------------------------------------- the look

enum Palette {
    // The brand kit (2026-12-15): navy ground, parchment text, gold for
    // labels, lines and icons. Coral is the app's one button, so not here.
    static let ground = Color(red: 9 / 255, green: 11 / 255, blue: 23 / 255)
    static let ink = Color(red: 239 / 255, green: 230 / 255, blue: 210 / 255)
    static let ink2 = Color(red: 201 / 255, green: 194 / 255, blue: 174 / 255)
    static let gold = Color(red: 210 / 255, green: 174 / 255, blue: 88 / 255)
    static let goldLight = Color(red: 239 / 255, green: 201 / 255, blue: 126 / 255)
    static let sky = ground
}

/// The kit's icon (logo/my-sign-icon.svg): the four-point star and its glint,
/// drawn from the same paths in a 120-unit box. Under 120px the kit uses the
/// icon on its own, never the name typed out.
struct KitIcon: View {
    var size: CGFloat = 16
    var body: some View {
        Canvas { ctx, box in
            let k = box.width / 120
            func p(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x * k, y: y * k) }
            var star = Path()
            star.move(to: p(60, 3))
            star.addCurve(to: p(109, 60), control1: p(61.27, 52.02), control2: p(66.86, 58.52))
            star.addCurve(to: p(60, 117), control1: p(66.86, 61.48), control2: p(61.27, 67.98))
            star.addCurve(to: p(11, 60), control1: p(58.73, 67.98), control2: p(53.14, 61.48))
            star.addCurve(to: p(60, 3), control1: p(53.14, 58.52), control2: p(58.73, 52.02))
            star.closeSubpath()
            var glint = Path()
            glint.move(to: p(97, 10))
            glint.addCurve(to: p(112.5, 27), control1: p(97.4, 24.62), control2: p(99.17, 26.56))
            glint.addCurve(to: p(97, 44), control1: p(99.17, 27.44), control2: p(97.4, 29.38))
            glint.addCurve(to: p(81.5, 27), control1: p(96.6, 29.38), control2: p(94.83, 27.44))
            glint.addCurve(to: p(97, 10), control1: p(94.83, 26.56), control2: p(96.6, 24.62))
            glint.closeSubpath()
            ctx.fill(star, with: .color(Palette.gold))
            ctx.fill(glint, with: .color(Palette.goldLight.opacity(0.9)))
        }
        .frame(width: size, height: size)
        .accessibilityLabel("My Sign")
    }
}

/// "mysign://open?to=/app?p=…": the app's scene delegate hands the path to the
/// page the same way a tapped notification's is (PushCenter.route checks it).
func openURL(_ path: String?) -> URL {
    var c = URLComponents()
    c.scheme = "mysign"; c.host = "open"
    var to = path ?? "/app"
    to += (to.contains("?") ? "&" : "?") + "from=widget"     // counted as a widget open
    c.queryItems = [URLQueryItem(name: "to", value: to)]
    return c.url ?? URL(string: "mysign://open")!
}

extension View {
    @ViewBuilder func widgetGround() -> some View {
        if #available(iOS 17.0, *) {
            containerBackground(for: .widget) { Palette.sky }
        } else {
            background(Palette.sky)
        }
    }
}

struct Score: View {
    let day: WidgetDay
    var size: CGFloat = 46
    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(whole(day.my_score))
                .font(.system(size: size, weight: .regular, design: .serif))
                .foregroundColor(Palette.gold)
                .minimumScaleFactor(0.6)
            Text("your day").font(.caption).foregroundColor(Palette.ink2)
        }
    }
}

struct Message: View {
    let state: DayState
    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            KitIcon()
            Text(state == .signedOut ? "Open My Sign to see your day here." : "Your day will show here soon.")
                .font(.footnote).foregroundColor(Palette.ink)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }
}

struct SmallView: View {
    let entry: DayEntry
    var body: some View {
        if let day = entry.day {
            VStack(alignment: .leading, spacing: 0) {
                KitIcon()
                Spacer(minLength: 2)
                Score(day: day)
                Spacer(minLength: 2)
                if let moon = day.moon_sign {
                    Text("☽ Moon in \(moon)").font(.caption).foregroundColor(Palette.ink).lineLimit(1)
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
            .widgetURL(openURL(day.url))
        } else {
            Message(state: entry.state).widgetURL(openURL("/app"))
        }
    }
}

struct MediumView: View {
    let entry: DayEntry
    var body: some View {
        if let day = entry.day {
            HStack(alignment: .top, spacing: 14) {
                VStack(alignment: .leading, spacing: 0) {
                    KitIcon()
                    Spacer(minLength: 2)
                    Score(day: day, size: 40)
                    Spacer(minLength: 2)
                    if let moon = day.moon_sign {
                        Text("☽ \(moon)").font(.caption).foregroundColor(Palette.ink).lineLimit(1)
                    }
                }
                .frame(width: 78, alignment: .leading)
                VStack(alignment: .leading, spacing: 8) {
                    Text(day.line?.text ?? "")
                        .font(.system(.subheadline, design: .serif))
                        .foregroundColor(Palette.ink)
                        .lineLimit(3)
                        .minimumScaleFactor(0.85)
                    Spacer(minLength: 0)
                    if let p = day.top {
                        Link(destination: openURL(p.url)) {
                            HStack(spacing: 6) {
                                Text(p.name).fontWeight(.semibold).lineLimit(1)
                                Text(whole(p.score)).foregroundColor(Palette.gold)
                                if let d = p.delta.map({ Int($0.rounded()) }), d != 0 {
                                    Text(d > 0 ? "↑\(d)" : "↓\(-d)").foregroundColor(d > 0 ? Palette.gold : Palette.ink2)
                                }
                                if let lasts = p.lasts {
                                    Text("· \(lasts)").foregroundColor(Palette.ink2).lineLimit(1)
                                }
                            }
                            .font(.caption)
                            .foregroundColor(Palette.ink)
                        }
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
            .widgetURL(openURL(day.url))
        } else {
            Message(state: entry.state).widgetURL(openURL("/app"))
        }
    }
}

@available(iOSApplicationExtension 16.0, *)
struct LockView: View {
    @Environment(\.widgetFamily) var family
    let entry: DayEntry
    var body: some View {
        let day = entry.day
        switch family {
        case .accessoryInline:
            Text(day.map { d in "☽ \(d.moon_sign ?? "") · your day \(whole(d.my_score))" }
                 ?? "My Sign")
        case .accessoryCircular:
            if let s = day?.my_score {
                Gauge(value: s, in: 0...100) { Text("day") } currentValueLabel: { Text(whole(s)) }
                    .gaugeStyle(.accessoryCircular)
            } else {
                Text("☽").font(.title2)
            }
        default:
            VStack(alignment: .leading, spacing: 1) {
                Text(day.map { d in "My Sign · \(whole(d.my_score))" } ?? "My Sign")
                    .font(.headline).widgetAccentable()
                Text(day?.line?.text ?? (entry.state == .signedOut ? "Open My Sign to see your day." : ""))
                    .font(.caption).lineLimit(2)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
        }
    }
}

struct DayView: View {
    @Environment(\.widgetFamily) var family
    let entry: DayEntry
    var body: some View {
        Group {
            switch family {
            case .systemMedium: MediumView(entry: entry)
            case .systemSmall: SmallView(entry: entry)
            default:
                if #available(iOSApplicationExtension 16.0, *) {
                    LockView(entry: entry).widgetURL(openURL(entry.day?.url))
                } else {
                    SmallView(entry: entry)
                }
            }
        }
        .widgetGround()
    }
}

// ---------------------------------------------------------------- the widget

struct MySignDayWidget: Widget {
    var families: [WidgetFamily] {
        if #available(iOSApplicationExtension 16.0, *) {
            return [.systemSmall, .systemMedium, .accessoryInline, .accessoryRectangular, .accessoryCircular]
        }
        return [.systemSmall, .systemMedium]
    }

    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "MySignDay", provider: Provider()) { entry in
            DayView(entry: entry)
        }
        .configurationDisplayName("Your day")
        .description("Your day's score, the line of the day, and who the sky moves most.")
        .supportedFamilies(families)
    }
}

@main
struct MySignWidgets: WidgetBundle {
    var body: some Widget { MySignDayWidget() }
}
