import SwiftUI

struct ScheduleView: View {
    @EnvironmentObject private var store: AppStore

    @State private var time: Date = Calendar.current.date(
        bySettingHour: 6,
        minute: 30,
        second: 0,
        of: Date()
    ) ?? Date()
    @State private var action: Schedule.Action = .on
    @State private var weekdays: Set<Int> = Schedule.everyDay
    @State private var brightness: Double = 60
    @State private var ct: Double = 4000
    @State private var fade: Double = 3
    @State private var label = ""

    private let monthNames = [
        "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
        "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
    ]

    var body: some View {
        VStack(spacing: 12) {
            addCard
            listCard
            notificationsCard
            noteCard
        }
    }

    // MARK: - Tambah

    private var addCard: some View {
        Card("Tambah jadwal", subtitle: "Alarm harian: lampu menyala atau padam sendiri") {
            HStack {
                Text("Jam")
                    .font(.subheadline)
                    .foregroundStyle(Theme.fg)
                Spacer()
                DatePicker("", selection: $time, displayedComponents: .hourAndMinute)
                    .labelsHidden()
            }

            Picker("Aksi", selection: $action) {
                Text("Nyalakan").tag(Schedule.Action.on)
                Text("Padamkan").tag(Schedule.Action.off)
            }
            .pickerStyle(.segmented)

            VStack(alignment: .leading, spacing: 6) {
                Text("Hari")
                    .font(.caption)
                    .foregroundStyle(Theme.muted)
                HStack(spacing: 4) {
                    ForEach(1...7, id: \.self) { day in
                        Button {
                            toggle(day)
                        } label: {
                            Text(Schedule.weekdayLabels[day - 1])
                                .font(.caption2.weight(.semibold))
                                .foregroundStyle(weekdays.contains(day) ? Color.black.opacity(0.85) : Theme.muted)
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 7)
                                .background(weekdays.contains(day) ? Theme.accent : Theme.panel2)
                                .clipShape(RoundedRectangle(cornerRadius: 7, style: .continuous))
                        }
                        .buttonStyle(.plain)
                    }
                }
                HStack(spacing: 6) {
                    preset("Setiap hari", Schedule.everyDay)
                    preset("Hari kerja", Schedule.workdays)
                    preset("Akhir pekan", Schedule.weekend)
                }
            }

            if action == .on {
                sliderRow("Kecerahan", value: "\(Int(brightness))%", binding: $brightness, range: 1...100, step: 1)
                sliderRow("Suhu", value: "\(Int(ct)) K", binding: $ct, range: 1700...6500, step: 100)
            }

            HStack {
                Text("Transisi")
                    .font(.subheadline)
                    .foregroundStyle(Theme.fg)
                Spacer()
                Text(String(format: "%.0f detik", fade))
                    .font(.caption)
                    .foregroundStyle(Theme.muted)
                Stepper("", value: $fade, in: 0...30, step: 1)
                    .labelsHidden()
            }

            TextField("Nama (opsional), mis. Bangun", text: $label)
                .textInputAutocapitalization(.words)
                .fieldStyle()

            Button("Tambah jadwal") {
                let parts = Calendar.current.dateComponents([.hour, .minute], from: time)
                store.addSchedule(
                    hour: parts.hour ?? 6,
                    minute: parts.minute ?? 30,
                    action: action,
                    weekdays: weekdays,
                    brightness: Int(brightness),
                    ct: Int(ct),
                    fadeSeconds: fade,
                    label: label
                )
                label = ""
            }
            .buttonStyle(PrimaryButtonStyle())
            .disabled(weekdays.isEmpty)
            .opacity(weekdays.isEmpty ? 0.5 : 1)
        }
    }

    // MARK: - Daftar

    private var listCard: some View {
        Card("Daftar jadwal", subtitle: "Berjalan selama app terbuka atau saat dibuka kembali") {
            if store.schedules.isEmpty {
                Text("Belum ada jadwal. Atur jam di atas lalu klik Tambah jadwal.")
                    .font(.caption)
                    .foregroundStyle(Theme.muted)
            } else {
                ForEach(store.schedules) { item in
                    VStack(alignment: .leading, spacing: 8) {
                        HStack(alignment: .top) {
                            VStack(alignment: .leading, spacing: 3) {
                                Text(item.summary)
                                    .font(.subheadline.weight(.semibold))
                                    .foregroundStyle(item.enabled ? Theme.fg : Theme.muted)
                                Text(item.enabled ? nextText(item) : "nonaktif · \(item.detail)")
                                    .font(.caption2)
                                    .foregroundStyle(Theme.muted)
                            }
                            Spacer()
                            Text(item.clock)
                                .font(.system(.subheadline, design: .monospaced).weight(.bold))
                                .foregroundStyle(item.enabled ? Theme.accent : Theme.muted)
                        }

                        HStack(spacing: 8) {
                            smallButton("Jalankan") {
                                store.runScheduleNow(item)
                            }
                            smallButton(item.enabled ? "Nonaktifkan" : "Aktifkan") {
                                store.toggleSchedule(item.id)
                            }
                            smallButton("Hapus", tint: Theme.red) {
                                store.deleteSchedule(item.id)
                            }
                        }
                        .opacity(store.isConnected ? 1 : 0.55)
                        .disabled(!store.isConnected)
                    }
                    .padding(12)
                    .background(Theme.panel2)
                    .clipShape(RoundedRectangle(cornerRadius: 10, style: .continuous))

                    if item.id != store.schedules.last?.id {
                        Divider().overlay(Theme.border)
                    }
                }
            }
        }
    }

    // MARK: - Notifikasi

    private var notificationsCard: some View {
        Card("Notifikasi alarm", subtitle: "Pengingat tetap muncul walau app ditutup") {
            Toggle(isOn: Binding(
                get: { store.alarmNotifications },
                set: { value in
                    Task { await store.setAlarmNotifications(value) }
                }
            )) {
                Text("Kirim notifikasi saat jadwal jatuh tempo")
                    .font(.subheadline)
                    .foregroundStyle(Theme.fg)
            }
            .tint(Theme.accent)

            Text(
                "iOS menangguhkan app di background, jadi lampu hanya diubah saat app aktif. Notifikasi memastikan Anda tetap diingatkan; buka app (atau tekan Jalankan) untuk mengeksekusi jadwal."
            )
            .font(.caption2)
            .foregroundStyle(Theme.muted)
        }
    }

    private var noteCard: some View {
        Card("Catatan") {
            Text(
                "Jadwal disimpan di iPhone dan dihitung memakai jam perangkat. Firmware lampu hanya mendukung hitung mundur mati, bukan jadwal nyala, jadi jadwal ini dijalankan oleh app — bukan oleh lampu."
            )
            .font(.caption)
            .foregroundStyle(Theme.muted)
        }
    }

    // MARK: - Helper

    private func toggle(_ day: Int) {
        if weekdays.contains(day) {
            weekdays.remove(day)
        } else {
            weekdays.insert(day)
        }
    }

    private func preset(_ title: String, _ days: Set<Int>) -> some View {
        Button(title) {
            weekdays = days
        }
        .font(.caption2.weight(.semibold))
        .foregroundStyle(Theme.muted)
        .padding(.horizontal, 8)
        .padding(.vertical, 5)
        .background(Theme.panel2)
        .clipShape(RoundedRectangle(cornerRadius: 6, style: .continuous))
        .buttonStyle(.plain)
    }

    private func sliderRow(
        _ title: String,
        value: String,
        binding: Binding<Double>,
        range: ClosedRange<Double>,
        step: Double
    ) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            HStack {
                Text(title)
                    .font(.caption)
                    .foregroundStyle(Theme.muted)
                Spacer()
                Text(value)
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(Theme.fg)
            }
            Slider(value: binding, in: range, step: step)
                .tint(Theme.accent)
        }
    }

    private func smallButton(_ title: String, tint: Color = Theme.fg, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Text(title)
                .font(.caption2.weight(.semibold))
                .foregroundStyle(tint)
                .padding(.horizontal, 10)
                .padding(.vertical, 7)
                .background(Theme.panel)
                .clipShape(RoundedRectangle(cornerRadius: 7, style: .continuous))
                .overlay(
                    RoundedRectangle(cornerRadius: 7, style: .continuous)
                        .stroke(Theme.border, lineWidth: 1)
                )
        }
        .buttonStyle(.plain)
    }

    private func nextText(_ item: Schedule) -> String {
        let calendar = Calendar.current
        guard let next = item.nextFire(calendar: calendar) else { return "tidak ada jadwal berikutnya" }
        let weekday = Schedule.weekdayLabels[calendar.component(.weekday, from: next) - 1]
        let day = calendar.component(.day, from: next)
        let month = monthNames[calendar.component(.month, from: next) - 1]
        let hour = calendar.component(.hour, from: next)
        let minute = calendar.component(.minute, from: next)
        let clock = String(format: "%02d:%02d", hour, minute)
        let date = String(format: "%02d %@", day, month)
        return "berikutnya \(weekday) \(date) \(clock)"
    }
}
