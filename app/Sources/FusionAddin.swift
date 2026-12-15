import Foundation

/// The Mesh Mix-S2C add-in for Autodesk Fusion (fusion_addin/MeshMixS2C in
/// the repository, MIT-licensed), bundled in the app at
/// Contents/Resources/fusion_addin/MeshMixS2C.
///
/// Installing copies that folder into the user's Fusion add-ins folder, where
/// Fusion finds it at its next start (or at once from Utilities → Add-Ins →
/// Scripts and Add-Ins). Nothing happens unless the user presses Install,
/// Update or Remove in Settings → Advanced: it is the user's Fusion.
struct FusionAddin {
    static let folderName = "MeshMixS2C"
    static let manifestName = "MeshMixS2C.manifest"

    enum Status: Equatable {
        case fusionNotFound
        case notInstalled
        case installed(version: String)
        case updateAvailable(installed: String, bundled: String)
        case notBundled            // a development build without the add-in folder

        var text: String {
            switch self {
            case .fusionNotFound: return "Fusion not found"
            case .notInstalled: return "Not installed"
            case .installed(let v): return "Installed (version \(v))"
            case .updateAvailable(let i, let b): return "Update available (\(i) → \(b))"
            case .notBundled: return "Not included in this build"
            }
        }
    }

    /// Fusion's add-ins folder (…/API/AddIns), or nil when Fusion isn't found.
    let addinsFolder: URL?
    /// The add-in folder inside the app, or nil when this build has none.
    let bundled: URL?

    var installedFolder: URL? { addinsFolder?.appendingPathComponent(Self.folderName, isDirectory: true) }

    /// The real places, for the app.
    static func current() -> FusionAddin {
        let env = ProcessInfo.processInfo.environment
        // MMM_FUSION_ADDINS points at a stand-in folder (tests, never the real one)
        let addins = env["MMM_FUSION_ADDINS"].map { URL(fileURLWithPath: $0, isDirectory: true) } ?? findAddinsFolder()
        return FusionAddin(addinsFolder: addins, bundled: bundledFolder())
    }

    static func bundledFolder() -> URL? {
        guard let res = Bundle.main.resourceURL else { return nil }
        let url = res.appendingPathComponent("fusion_addin/\(folderName)", isDirectory: true)
        return FileManager.default.fileExists(atPath: url.appendingPathComponent(manifestName).path) ? url : nil
    }

    /// Where each edition of Fusion keeps its per-user data on macOS, likeliest first:
    /// the download edition ("Autodesk Fusion 360", and "Autodesk Fusion" as newer help
    /// pages write it) and the sandboxed Mac App Store edition.
    static func candidateDataFolders(home: URL = FileManager.default.homeDirectoryForCurrentUser) -> [URL] {
        let support = "Library/Application Support/Autodesk"
        let mas = "Library/Containers/com.autodesk.mas.fusion360/Data/\(support)"
        return [
            home.appendingPathComponent("\(support)/Autodesk Fusion 360", isDirectory: true),
            home.appendingPathComponent("\(support)/Autodesk Fusion", isDirectory: true),
            home.appendingPathComponent("\(mas)/Autodesk Fusion 360", isDirectory: true),
            home.appendingPathComponent("\(mas)/Autodesk Fusion", isDirectory: true),
        ]
    }

    /// The add-ins folder of the first Fusion found: one whose data folder has an
    /// API folder (Fusion makes it at its first start). The AddIns folder inside
    /// it may not exist yet; Install makes it.
    static func findAddinsFolder(home: URL = FileManager.default.homeDirectoryForCurrentUser) -> URL? {
        let fm = FileManager.default
        let found = candidateDataFolders(home: home).map { $0.appendingPathComponent("API", isDirectory: true) }
            .filter { var d: ObjCBool = false; return fm.fileExists(atPath: $0.path, isDirectory: &d) && d.boolValue }
        // prefer one that already has an AddIns folder
        let api = found.first { fm.fileExists(atPath: $0.appendingPathComponent("AddIns").path) } ?? found.first
        return api?.appendingPathComponent("AddIns", isDirectory: true)
    }

    /// The "version" of an add-in folder's manifest, or nil.
    static func version(of folder: URL) -> String? {
        guard let data = try? Data(contentsOf: folder.appendingPathComponent(manifestName)),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return nil }
        return json["version"] as? String
    }

    /// True when version a is older than b (3.0.0 < 3.0.1 < 3.1; "3.0.1-beta2" counts as 3.0.1).
    static func isOlder(_ a: String, than b: String) -> Bool {
        func nums(_ s: String) -> [Int] {
            var out: [Int] = []
            for piece in s.split(separator: ".") {
                let digits = piece.prefix { $0.isNumber }
                guard let n = Int(digits) else { break }
                out.append(n)
            }
            return out
        }
        let x = nums(a), y = nums(b)
        for i in 0..<max(x.count, y.count) {
            let p = i < x.count ? x[i] : 0, q = i < y.count ? y[i] : 0
            if p != q { return p < q }
        }
        return false
    }

    var status: Status {
        guard let folder = installedFolder else { return .fusionNotFound }
        guard let bundled else { return .notBundled }
        guard FileManager.default.fileExists(atPath: folder.appendingPathComponent(Self.manifestName).path) else {
            return .notInstalled
        }
        let have = Self.version(of: folder) ?? "unknown"
        let ours = Self.version(of: bundled) ?? "unknown"
        if Self.version(of: folder) == nil || Self.isOlder(have, than: ours) {
            return .updateAvailable(installed: have, bundled: ours)
        }
        return .installed(version: have)
    }

    enum Failure: LocalizedError {
        case noFusion, notBundled, notOurs(String)
        var errorDescription: String? {
            switch self {
            case .noFusion: return "Fusion's add-ins folder wasn't found."
            case .notBundled: return "This build of the app doesn't include the Fusion add-in."
            case .notOurs(let p): return "\(p) isn't the Mesh Mix-S2C add-in, so it was left alone."
            }
        }
    }

    /// Installs, or replaces an installed copy (Install and Update). The new copy is
    /// put beside the old one first and swapped in, so a failed copy leaves the old
    /// one working.
    func install() throws {
        guard let addinsFolder, let target = installedFolder else { throw Failure.noFusion }
        guard let bundled else { throw Failure.notBundled }
        let fm = FileManager.default
        try fm.createDirectory(at: addinsFolder, withIntermediateDirectories: true)
        let staging = addinsFolder.appendingPathComponent(".\(Self.folderName)-installing-\(UUID().uuidString)", isDirectory: true)
        try fm.copyItem(at: bundled, to: staging)
        defer { try? fm.removeItem(at: staging) }
        if fm.fileExists(atPath: target.path) {
            try checkOurs(target)
            _ = try fm.replaceItemAt(target, withItemAt: staging)
        } else {
            try fm.moveItem(at: staging, to: target)
        }
    }

    /// Deletes our MeshMixS2C folder only, nothing else in the add-ins folder.
    func remove() throws {
        guard let target = installedFolder else { throw Failure.noFusion }
        let fm = FileManager.default
        guard fm.fileExists(atPath: target.path) else { return }
        try checkOurs(target)
        try fm.removeItem(at: target)
    }

    /// A MeshMixS2C folder is overwritten or deleted only when its manifest's id is
    /// readable and is our add-in's id. One whose manifest is another id, missing or
    /// unreadable is someone else's, or can't be shown to be ours: left alone.
    private func checkOurs(_ folder: URL) throws {
        let id = { (f: URL) -> String? in
            guard let data = try? Data(contentsOf: f.appendingPathComponent(Self.manifestName)),
                  let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return nil }
            return json["id"] as? String
        }
        guard let theirs = id(folder), let ours = bundled.flatMap(id), theirs == ours else {
            throw Failure.notOurs(folder.path)
        }
    }

    /// Install, update and remove of the add-in into a temporary folder standing
    /// in for Fusion's add-ins folder (never the real one): the app's self-test
    /// report entry ("ok", "steps", "problems", "bundled_version").
    static func selfTest(bundled: URL?) -> [String: Any] {
        let fm = FileManager.default
        let root = fm.temporaryDirectory.appendingPathComponent("mmm-fusion-selftest-\(UUID().uuidString)", isDirectory: true)
        defer { try? fm.removeItem(at: root) }
        let addins = root.appendingPathComponent("API/AddIns", isDirectory: true)
        var steps: [String: Any] = [:]
        var problems: [String] = []
        func check(_ name: String, _ ok: Bool, _ detail: String = "") {
            steps[name] = ok
            if !ok { problems.append("\(name) \(detail)") }
        }
        guard let bundled else {
            return ["ok": false, "problems": ["the app has no bundled add-in (Contents/Resources/fusion_addin)"]]
        }
        let ours = FusionAddin.version(of: bundled) ?? ""
        let a = FusionAddin(addinsFolder: addins, bundled: bundled)
        check("not-found", FusionAddin(addinsFolder: nil, bundled: bundled).status == .fusionNotFound)
        check("not-installed", a.status == .notInstalled, "\(a.status)")
        // someone else's add-in beside ours must survive everything
        let other = addins.appendingPathComponent("SomeoneElse", isDirectory: true)
        try? fm.createDirectory(at: other, withIntermediateDirectories: true)
        try? Data("{}".utf8).write(to: other.appendingPathComponent("SomeoneElse.manifest"))
        do {
            try a.install()
            check("installed", a.status == .installed(version: ours), "\(a.status)")
            let files = (try? fm.contentsOfDirectory(atPath: a.installedFolder!.path)) ?? []
            check("files", ["MeshMixS2C.manifest", "MeshMixS2C.py", "s2c_engine.py", "LICENSE", "resources"]
                    .allSatisfy(files.contains), "\(files)")
            // an older copy in Fusion: offered as an update, not replaced by itself
            let manifest = a.installedFolder!.appendingPathComponent(FusionAddin.manifestName)
            let old = try String(contentsOf: manifest, encoding: .utf8)
                .replacingOccurrences(of: "\"version\": \"\(ours)\"", with: "\"version\": \"0.0.1\"")
            try old.write(to: manifest, atomically: true, encoding: .utf8)
            check("update-available", a.status == .updateAvailable(installed: "0.0.1", bundled: ours), "\(a.status)")
            check("not-replaced-by-itself", FusionAddin.version(of: a.installedFolder!) == "0.0.1")
            try a.install()
            check("updated", a.status == .installed(version: ours), "\(a.status)")
            try a.remove()
            check("removed", a.status == .notInstalled && !fm.fileExists(atPath: a.installedFolder!.path), "\(a.status)")
            check("others-kept", fm.fileExists(atPath: other.appendingPathComponent("SomeoneElse.manifest").path))
            // a MeshMixS2C folder that isn't ours (another id) is never touched
            try fm.createDirectory(at: a.installedFolder!, withIntermediateDirectories: true)
            try Data("{\"id\": \"not-ours\", \"version\": \"9.9.9\"}".utf8).write(to: manifest)
            check("foreign-install-refused", (try? a.install()) == nil)
            check("foreign-remove-refused", (try? a.remove()) == nil && fm.fileExists(atPath: manifest.path))
            // nor is one whose manifest is missing: it can't be shown to be ours
            try fm.removeItem(at: manifest)
            let stray = a.installedFolder!.appendingPathComponent("notes.txt")
            try Data("someone's file".utf8).write(to: stray)
            check("unmarked-install-refused", (try? a.install()) == nil && fm.fileExists(atPath: stray.path))
            check("unmarked-remove-refused", (try? a.remove()) == nil && fm.fileExists(atPath: stray.path))
            check("versions", FusionAddin.isOlder("3.0.0", than: "3.0.1") && FusionAddin.isOlder("3.0.9", than: "3.1")
                    && !FusionAddin.isOlder("3.0.1-beta2", than: "3.0.1") && !FusionAddin.isOlder("3.1", than: "3.0.9"))
        } catch {
            problems.append("error: \(error.localizedDescription)")
        }
        return ["ok": problems.isEmpty, "steps": steps, "problems": problems, "bundled_version": ours]
    }
}
