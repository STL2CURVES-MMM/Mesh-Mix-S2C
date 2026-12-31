import AppKit
import SwiftUI

/// The Check for Updates window.
struct UpdateView: View {
    @EnvironmentObject var updater: Updater
    @EnvironmentObject var model: AppModel
    @EnvironmentObject var settings: Settings

    @LocalState private var showCredits = false

    private var state: Updater.State { updater.state }

    var body: some View {
        VStack(alignment: .leading, spacing: Theme.edge) {
            HStack(alignment: .top, spacing: Theme.edge) {
                Image(systemName: state == .failed ? "exclamationmark.triangle" : "arrow.down.circle")
                    .font(.system(size: 28, weight: .light))
                    .foregroundStyle(state == .failed ? Theme.warn : settings.accent.color)
                VStack(alignment: .leading, spacing: 4) {
                    Text(title)
                        .font(.system(size: 16, weight: .bold))
                        .fixedSize(horizontal: false, vertical: true)
                    Text(text)
                        .font(.system(size: 12))
                        .foregroundStyle(Theme.textDim)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
            if let r = updater.release, !r.notes.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
               [.available, .downloading, .ready, .failed].contains(state) {
                ScrollView {
                    Text(Self.formatted(r.notes))
                        .font(.system(size: 12))
                        .textSelection(.enabled)
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
                .frame(height: 140)
                .card()
            }
            if state == .downloading {
                ProgressView(value: updater.progress)
                    .tint(settings.accent.color)
            }
            HStack(spacing: 8) {
                Button("Credits") { showCredits = true }
                    .buttonStyle(GhostButtonStyle())
                    .help("Who makes Mesh Mix-S2C, and its supporters")
                if updater.release != nil || state == .failed {
                    Button("Open Download Page") {
                        NSWorkspace.shared.open(updater.release?.pageURL ?? Updater.releasesPage)
                    }
                    .buttonStyle(GhostButtonStyle())
                }
                Spacer()
                Button("Close") { updater.showWindow = false }
                    .buttonStyle(GhostButtonStyle())
                    .keyboardShortcut(.cancelAction)
                if updater.release == nil && (state == .current || state == .failed) {
                    Button("Check Again") { updater.check() }
                        .buttonStyle(GhostButtonStyle())
                }
                if state == .downloading {
                    Button("Stop Download") { updater.cancelDownload() }
                        .buttonStyle(GhostButtonStyle())
                }
                if updater.release != nil && [.available, .failed, .ready].contains(state) && updater.installProblem == nil {
                    Button {
                        if state == .ready { installNow() } else { updater.download() }
                    } label: {
                        Text(state == .failed ? "Try Again" : "Install and Restart").padding(.horizontal, 8)
                    }
                    .buttonStyle(AccentButtonStyle(accent: settings.accent.color))
                    .fixedSize()
                    .keyboardShortcut(.defaultAction)
                }
            }
        }
        .padding(Theme.edge)
        .frame(width: 480)
        .background(Theme.panel)
        .foregroundStyle(Theme.text)
        .tint(settings.accent.color)
        .preferredColorScheme(settings.theme.scheme)
        .sheet(isPresented: $showCredits) {
            CreditsView().environmentObject(settings)
        }
        .onChange(of: updater.state) { _, new in
            if new == .ready { installNow() }
        }
    }

    private var title: String {
        switch state {
        case .idle, .checking: return "Checking for updates…"
        case .current: return "You're up to date"
        case .available: return "Version \(updater.release?.version ?? "") is available"
        case .downloading: return "Downloading version \(updater.release?.version ?? "")…"
        case .ready: return "Version \(updater.release?.version ?? "") is ready to install"
        case .installing: return "Installing version \(updater.release?.version ?? "")…"
        case .failed: return updater.release == nil ? "Couldn't check for updates" : "The update didn't work"
        }
    }

    private var text: String {
        let current = Updater.currentVersion
        switch state {
        case .idle, .checking: return "You have version \(current)."
        case .current: return "Version \(current) is the newest version of Mesh Mix-S2C for macOS."
        case .available:
            if let p = updater.installProblem { return "You have version \(current). \(p)" }
            return "You have version \(current). Install and Restart downloads it, checks it, installs it and opens the app again."
        case .downloading:
            let size = (updater.release?.size ?? 0) > 0 ? String(format: " (%.0f MB)", Double(updater.release!.size) / 1e6) : ""
            return "\(Int(updater.progress * 100))%\(size). The app restarts by itself when it's installed."
        case .ready: return "The app will close, install the update and open again."
        case .installing: return "The app closes now and opens again when the update is installed."
        case .failed: return updater.error
        }
    }

    /// Asks about running conversions and converted files that weren't exported (the app restarts for the update), then installs
    /// and quits.
    private func installNow() {
        if !model.confirmLeaving("Install the update", stay: "Not Now", go: "Install Anyway") { return }
        if updater.install() {
            updater.showWindow = false
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { NSApp.terminate(nil) }
        }
    }
}

extension UpdateView {
    /// Release notes are Markdown (they're written for the GitHub release
    /// page): show bold, italics, code and links, with headings as plain
    /// lines and the line breaks kept.
    static func formatted(_ notes: String) -> AttributedString {
        let lines = notes.components(separatedBy: "\n").map { line -> String in
            guard line.hasPrefix("#") else { return line }
            return String(line.drop(while: { $0 == "#" }).drop(while: { $0 == " " }))
        }
        let text = lines.joined(separator: "\n")
        let options = AttributedString.MarkdownParsingOptions(interpretedSyntax: .inlineOnlyPreservingWhitespace)
        return (try? AttributedString(markdown: text, options: options)) ?? AttributedString(text)
    }
}
