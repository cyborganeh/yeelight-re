import Foundation

/// Satu jadwal (alarm) lokal: nyalakan atau padamkan lampu pada jam tertentu.
///
/// Disimpan di aplikasi, bukan di firmware: bulb hanya mendukung hitung mundur
/// mati (`cron_add` tipe 0), bukan jadwal nyala.
struct Schedule: Identifiable, Codable, Equatable {
    enum Action: String, Codable {
        case on
        case off

        var title: String {
            self == .on ? "Nyalakan" : "Padamkan"
        }
    }

    /// Perintah JSON-RPC yang dijalankan saat jadwal terpicu.
    struct Command {
        let method: String
        let params: [Any]
    }

    var id: UUID
    var hour: Int
    var minute: Int
    var action: Action
    /// Hari dalam format `Calendar`: 1 = Minggu … 7 = Sabtu.
    var weekdays: Set<Int>
    var brightness: Int
    var ct: Int
    var fadeMs: Int
    var enabled: Bool
    var label: String
    /// Tanggal terakhir dijalankan ("yyyy-MM-dd") agar tidak dobel dalam sehari.
    var lastRun: String

    static let weekdayLabels = ["Min", "Sen", "Sel", "Rab", "Kam", "Jum", "Sab"]
    static let workdays: Set<Int> = [2, 3, 4, 5, 6]
    static let weekend: Set<Int> = [1, 7]
    static let everyDay: Set<Int> = Set(1...7)

    init(
        id: UUID = UUID(),
        hour: Int,
        minute: Int,
        action: Action = .on,
        weekdays: Set<Int> = Schedule.everyDay,
        brightness: Int = 60,
        ct: Int = 4000,
        fadeMs: Int = 3000,
        enabled: Bool = true,
        label: String = "",
        lastRun: String = ""
    ) {
        self.id = id
        self.hour = min(max(hour, 0), 23)
        self.minute = min(max(minute, 0), 59)
        self.action = action
        self.weekdays = weekdays.isEmpty ? Schedule.everyDay : weekdays.filter { (1...7).contains($0) }
        self.brightness = min(max(brightness, 1), 100)
        self.ct = min(max(ct, 1700), 6500)
        self.fadeMs = min(max(fadeMs, 0), 60_000)
        self.enabled = enabled
        self.label = String(label.prefix(40))
        self.lastRun = lastRun
    }

    // MARK: - Codable (validasi ulang saat data lama/rusak dibaca)

    private enum CodingKeys: String, CodingKey {
        case id, hour, minute, action, weekdays, brightness, ct, fadeMs, enabled, label, lastRun
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        self.init(
            id: try container.decodeIfPresent(UUID.self, forKey: .id) ?? UUID(),
            hour: try container.decodeIfPresent(Int.self, forKey: .hour) ?? 6,
            minute: try container.decodeIfPresent(Int.self, forKey: .minute) ?? 30,
            action: try container.decodeIfPresent(Action.self, forKey: .action) ?? .on,
            weekdays: try container.decodeIfPresent(Set<Int>.self, forKey: .weekdays) ?? Schedule.everyDay,
            brightness: try container.decodeIfPresent(Int.self, forKey: .brightness) ?? 60,
            ct: try container.decodeIfPresent(Int.self, forKey: .ct) ?? 4000,
            fadeMs: try container.decodeIfPresent(Int.self, forKey: .fadeMs) ?? 3000,
            enabled: try container.decodeIfPresent(Bool.self, forKey: .enabled) ?? true,
            label: try container.decodeIfPresent(String.self, forKey: .label) ?? "",
            lastRun: try container.decodeIfPresent(String.self, forKey: .lastRun) ?? ""
        )
    }

    // MARK: - Tampilan

    var clock: String {
        String(format: "%02d:%02d", hour, minute)
    }

    var daysText: String {
        if weekdays == Schedule.everyDay { return "setiap hari" }
        if weekdays == Schedule.workdays { return "hari kerja" }
        if weekdays == Schedule.weekend { return "akhir pekan" }
        return weekdays.sorted().map { Schedule.weekdayLabels[$0 - 1] }.joined(separator: ", ")
    }

    var summary: String {
        let body: String
        if action == .off {
            body = "padamkan lampu"
        } else {
            body = "nyalakan \(brightness)% · \(ct) K"
        }
        let prefix = label.isEmpty ? "" : "\(label): "
        return "\(prefix)\(clock) \(daysText) · \(body)"
    }

    var detail: String {
        let fade = String(format: "%.1f", Double(fadeMs) / 1000)
        return "transisi \(fade) detik"
    }

    // MARK: - Waktu

    static func dayKey(_ date: Date = Date(), calendar: Calendar = .current) -> String {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = calendar.timeZone
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter.string(from: date)
    }

    func nextFire(after now: Date = Date(), calendar: Calendar = .current) -> Date? {
        guard enabled else { return nil }
        let today = calendar.startOfDay(for: now)
        for offset in 0...7 {
            guard let day = calendar.date(byAdding: .day, value: offset, to: today) else { continue }
            let weekday = calendar.component(.weekday, from: day)
            guard weekdays.contains(weekday) else { continue }
            guard let candidate = calendar.date(
                bySettingHour: hour,
                minute: minute,
                second: 0,
                of: day
            ) else { continue }
            if candidate > now { return candidate }
        }
        return nil
    }

    func isDue(at now: Date = Date(), grace: TimeInterval = 120, calendar: Calendar = .current) -> Bool {
        guard enabled else { return false }
        guard weekdays.contains(calendar.component(.weekday, from: now)) else { return false }
        guard lastRun != Schedule.dayKey(now, calendar: calendar) else { return false }
        guard let scheduled = calendar.date(
            bySettingHour: hour,
            minute: minute,
            second: 0,
            of: now
        ) else { return false }
        let delta = now.timeIntervalSince(scheduled)
        return delta >= 0 && delta <= grace
    }

    // MARK: - Perintah

    func commands() -> [Command] {
        if action == .off {
            return [Command(method: "set_power", params: ["off", "smooth", fadeMs])]
        }
        return [
            Command(method: "set_power", params: ["on", "smooth", fadeMs]),
            Command(method: "set_bright", params: [brightness, "smooth", fadeMs]),
            Command(method: "set_ct_abx", params: [ct, "smooth", fadeMs]),
        ]
    }
}
