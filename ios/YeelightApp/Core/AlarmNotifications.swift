import Foundation
import UserNotifications

/// Notifikasi lokal untuk jadwal. iOS membatasi eksekusi app di background,
/// jadi alarm dikirim sebagai notifikasi; aksi lampu berjalan saat app aktif
/// (atau langsung dari tombol "Jalankan" di tab Jadwal).
enum AlarmNotifications {
    static let identifierPrefix = "yeelight.schedule."
    static let enabledKey = "yeelight.alarmNotifications"

    static var isEnabled: Bool {
        UserDefaults.standard.bool(forKey: enabledKey)
    }

    static func requestAuthorization() async -> Bool {
        let center = UNUserNotificationCenter.current()
        let settings = await center.notificationSettings()
        switch settings.authorizationStatus {
        case .authorized, .provisional, .ephemeral:
            return true
        case .denied:
            return false
        default:
            return (try? await center.requestAuthorization(options: [.alert, .sound])) ?? false
        }
    }

    /// Ganti semua notifikasi jadwal dengan daftar terbaru.
    static func reschedule(_ schedules: [Schedule], enabled: Bool) {
        let center = UNUserNotificationCenter.current()
        center.getPendingNotificationRequests { pending in
            let stale = pending
                .map(\.identifier)
                .filter { $0.hasPrefix(identifierPrefix) }
            center.removePendingNotificationRequests(withIdentifiers: stale)
            guard enabled else { return }

            for item in schedules where item.enabled {
                for weekday in item.weekdays.sorted() {
                    var components = DateComponents()
                    components.hour = item.hour
                    components.minute = item.minute
                    components.weekday = weekday
                    let trigger = UNCalendarNotificationTrigger(
                        dateMatching: components,
                        repeats: true
                    )
                    let content = UNMutableNotificationContent()
                    content.title = item.label.isEmpty ? "Alarm lampu" : item.label
                    content.body = item.action == .on
                        ? "\(item.clock) · nyalakan \(item.brightness)% · \(item.ct) K"
                        : "\(item.clock) · padamkan lampu"
                    content.sound = .default
                    let request = UNNotificationRequest(
                        identifier: "\(identifierPrefix)\(item.id.uuidString).\(weekday)",
                        content: content,
                        trigger: trigger
                    )
                    center.add(request)
                }
            }
        }
    }
}
