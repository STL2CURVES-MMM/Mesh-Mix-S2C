import SwiftUI

/// Settings → Advanced: the Fusion add-in's state, with Install, Update and
/// Remove. Opt-in: nothing is copied into Fusion until one is pressed.
struct FusionAddinRow: View {
    @LocalState private var status: FusionAddin.Status = FusionAddin.current().status
    @LocalState private var message: String?
    @LocalState private var failed = false

    private var addin: FusionAddin { FusionAddin.current() }

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text("Fusion add-in").font(.system(size: 12))
                Spacer()
                Text(status.text)
                    .font(.system(size: 11))
                    .foregroundStyle(statusColor)
            }
            .help("Adds a “Mesh to Curved Solid” command to Autodesk Fusion that converts mesh bodies with this app’s engine.")
            HStack(spacing: 6) {
                switch status {
                case .notInstalled:
                    Button("Install") { act(addin.install, done: installedNote) }.buttonStyle(GhostButtonStyle())
                case .updateAvailable:
                    Button("Update") { act(addin.install, done: installedNote) }.buttonStyle(GhostButtonStyle())
                    Button("Remove") { act(addin.remove, done: "Removed. Fusion stops showing it at its next start.") }
                        .buttonStyle(GhostButtonStyle())
                case .installed:
                    Button("Remove") { act(addin.remove, done: "Removed. Fusion stops showing it at its next start.") }
                        .buttonStyle(GhostButtonStyle())
                case .fusionNotFound, .notBundled:
                    EmptyView()
                }
            }
            if let message {
                Text(message)
                    .font(.system(size: 10.5))
                    .foregroundStyle(failed ? Theme.bad : Theme.textFaint)
                    .fixedSize(horizontal: false, vertical: true)
            } else if status == .fusionNotFound {
                Text("Fusion’s add-ins folder wasn’t found on this Mac. Start Fusion once, then come back here.")
                    .font(.system(size: 10.5)).foregroundStyle(Theme.textFaint)
                    .fixedSize(horizontal: false, vertical: true)
            } else if case .updateAvailable = status {
                Text("This app has a newer add-in than the one in Fusion. It isn’t replaced until you press Update.")
                    .font(.system(size: 10.5)).foregroundStyle(Theme.textFaint)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
        .onAppear { status = addin.status }
    }

    private var installedNote: String {
        "Installed. Fusion starts it at its next start; if Fusion is open now, start it from Utilities → Add-Ins → Scripts and Add-Ins."
    }

    private var statusColor: Color {
        switch status {
        case .installed: return Theme.good
        case .updateAvailable: return Theme.warn
        default: return Theme.textDim
        }
    }

    private func act(_ work: () throws -> Void, done: String) {
        do {
            try work()
            message = done
            failed = false
        } catch {
            message = "Couldn’t change the add-in: \(error.localizedDescription)"
            failed = true
        }
        status = addin.status
    }
}
