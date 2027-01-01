import AppKit
import Combine
import Foundation
import SwiftUI
import UniformTypeIdentifiers

/// The two presets (5.0.0, Duvdivan's decision of 2026-12-29). Auto is gone: on 11 of 11 mechanical parts CAD gave the
/// same file as Auto, so CAD is the start, and a stored "auto" reads as CAD. (The engine's command line still has
/// "auto", which picks one of the two for each part; the app doesn't offer it.)
enum Preset: String, CaseIterable, Identifiable, Codable {
    case cad, smooth

    var id: String { rawValue }

    var title: String {
        switch self {
        case .cad: return "CAD"
        case .smooth: return "Smooth"
        }
    }

    var subtitle: String {
        switch self {
        case .cad: return "For mechanical parts: flat faces, holes, cylinders and fillets you can edit"
        case .smooth: return "For sculpted shapes and scans: smooth surfaces that follow the shape"
        }
    }

    var icon: String {
        switch self {
        case .cad: return "cube.transparent"
        case .smooth: return "drop.fill"
        }
    }

    /// What the speed/quality slider changes for this preset, in plain words.
    var qualityHint: String {
        switch self {
        case .cad: return "Higher quality makes the faces follow the mesh more closely and adds detail to curved freeform areas, but takes longer."
        case .smooth: return "Higher quality uses more surfaces, so finer details are kept, but takes longer and makes bigger files."
        }
    }
}

enum OutputMode: String, CaseIterable, Identifiable {
    case subfolder, sameFolder, custom
    var id: String { rawValue }
    var title: String {
        switch self {
        case .subfolder: return "Subfolder next to the original"
        case .sameFolder: return "Same folder as the original"
        case .custom: return "A folder I choose"
        }
    }
}

enum PlateLayout: String, CaseIterable, Identifiable {
    case parts, plate
    var id: String { rawValue }
    var title: String {
        switch self {
        case .parts: return "One of each part"
        case .plate: return "Whole build plate"
        }
    }
    var help: String {
        switch self {
        case .parts: return "Each different part once, in its original orientation (copies on the plate are skipped)."
        case .plate: return "Every object exactly where it sits on the slicer's build plate."
        }
    }
}

/// What the app asks of the engine's mesh repair: always "auto" since 5.0.0. The Mesh repair setting is gone (Duvdivan's
/// decision of 2026-12-29): it never governed the engine's own repair. The engine mends what is broken, and the
/// Mesh view says what was mended.
let engineRepair = "auto"

enum OutputUnit: String, CaseIterable, Identifiable {
    case mm, cm, m, `in`
    var id: String { rawValue }
    var title: String {
        switch self {
        case .mm: return "Millimeters"
        case .cm: return "Centimeters"
        case .m: return "Meters"
        case .in: return "Inches"
        }
    }
}

/// A number as people write it, to so many figures: 5,000 and 0.00005, never 5e+03 or 5e-05 (as `plain` in the Windows
/// and Linux app).
func plainNumber(_ v: Double, _ figures: Int = 3) -> String {
    guard v.isFinite, v != 0, let r = Double(String(format: "%.\(figures)g", v)) else { return "0" }
    let f = NumberFormatter()
    f.locale = Locale(identifier: "en_US")
    f.numberStyle = .decimal
    f.usesGroupingSeparator = true
    let whole = Int(log10(abs(r)).rounded(.down))
    f.maximumFractionDigits = max(0, figures - 1 - whole)
    return f.string(from: NSNumber(value: r)) ?? String(r)
}

/// A length given in millimeters: in meters from one meter up.
func lengthText(_ mm: Double) -> String {
    mm >= 1000 ? "\(plainNumber(mm / 1000, 4)) m" : "\(plainNumber(mm, 4)) mm"
}

/// User settings, persisted in UserDefaults.
final class Settings: ObservableObject {
    private let d = Settings.store()

    /// The scripted self-test gets its own throwaway store so it never
    /// changes the user's settings.
    private static func store() -> UserDefaults {
        let suite = "com.manifold.meshmix.selftest"
        if ProcessInfo.processInfo.environment["MMM_SELFTEST"] != nil, let s = UserDefaults(suiteName: suite) {
            s.removePersistentDomain(forName: suite)
            return s
        }
        return .standard
    }

    @Published var preset: Preset { didSet { d.set(preset.rawValue, forKey: "preset") } }
    @Published var quality: Double { didSet { d.set(quality, forKey: "quality") } }
    /// With the Auto preset, pick the quality for each file (moving the
    /// slider turns it off: then every file uses the slider's quality)
    @Published var autoQuality: Bool { didSet { d.set(autoQuality, forKey: "autoQuality") } }
    @Published var removeDebris: Bool { didSet { d.set(removeDebris, forKey: "removeDebris") } }
    @Published var unit: OutputUnit { didSet { d.set(unit.rawValue, forKey: "unit") } }
    @Published var useCustomTolerance: Bool { didSet { d.set(useCustomTolerance, forKey: "useCustomTolerance") } }
    @Published var customTolerance: Double { didSet { d.set(customTolerance, forKey: "customTolerance") } }
    @Published var maxFaces: Int { didSet { d.set(maxFaces, forKey: "maxFaces") } }
    @Published var outputMode: OutputMode { didSet { d.set(outputMode.rawValue, forKey: "outputMode") } }
    @Published var subfolderName: String { didSet { d.set(subfolderName, forKey: "subfolderName") } }
    @Published var outputFolder: String { didSet { d.set(outputFolder, forKey: "outputFolder") } }
    @Published var plateLayout: PlateLayout { didSet { d.set(plateLayout.rawValue, forKey: "plateLayout") } }
    @Published var replaceExisting: Bool { didSet { d.set(replaceExisting, forKey: "replaceExisting") } }
    @Published var parallelJobs: Int { didSet { d.set(parallelJobs, forKey: "parallelJobs") } }
    /// Dark (the default), Light, Original (1.6.0's look) or Match system.
    @Published var theme: ThemeChoice { didSet { d.set(theme.rawValue, forKey: "theme") } }
    @Published var accent: AccentChoice { didSet { d.set(accent.rawValue, forKey: "accent") } }
    @Published var convertOnDrop: Bool { didSet { d.set(convertOnDrop, forKey: "convertOnDrop") } }
    @Published var revealWhenDone: Bool { didSet { d.set(revealWhenDone, forKey: "revealWhenDone") } }
    /// The 3D view: scrolling up zooms out instead of in (as in Fusion and some other CAD programs)
    @Published var reverseZoom: Bool { didSet { d.set(reverseZoom, forKey: "reverseZoom") } }
    /// 3MF projects: one STEP file per part (like "Split to parts" in a slicer)
    @Published var splitParts: Bool { didSet { d.set(splitParts, forKey: "splitParts") } }
    /// STEP view: give every CAD face its own color (off = one color, like a CAD program)
    @Published var colorFaces: Bool {
        didSet {
            d.set(colorFaces, forKey: "colorFaces")
            if colorFaces && colorByType { colorByType = false }
        }
    }
    /// STEP view: give every CAD face the color of its kind of surface (flat, cylinder, fillet, thread, ...), with a
    /// legend. One or the other: switching one on switches the other off.
    @Published var colorByType: Bool {
        didSet {
            d.set(colorByType, forKey: "colorByType")
            if colorByType && colorFaces { colorFaces = false }
        }
    }
    /// The two switches above as the one choice they make
    var coloring: FaceColoring {
        get { colorByType ? .byKind : (colorFaces ? .own : .one) }
        set {
            colorFaces = newValue == .own
            colorByType = newValue == .byKind
        }
    }
    /// Look for a newer version once when the app opens (installing always needs a click)
    @Published var checkUpdates: Bool { didSet { d.set(checkUpdates, forKey: "checkUpdates") } }
    /// The folder the last Add Files window picked from, where the next one opens
    /// (asked for by a user, 2026-11-01). Not shown anywhere, so not published.
    var lastOpenFolder: String {
        get { d.string(forKey: "lastOpenFolder") ?? "" }
        set { d.set(newValue, forKey: "lastOpenFolder") }
    }

    init() {
        preset = Preset(rawValue: d.string(forKey: "preset") ?? "") ?? .cad  // (a stored "auto" becomes CAD)
        quality = d.object(forKey: "quality") as? Double ?? 0.7
        autoQuality = d.object(forKey: "autoQuality") as? Bool ?? true
        removeDebris = d.object(forKey: "removeDebris") as? Bool ?? true
        unit = OutputUnit(rawValue: d.string(forKey: "unit") ?? "") ?? .mm
        useCustomTolerance = d.object(forKey: "useCustomTolerance") as? Bool ?? false
        customTolerance = d.object(forKey: "customTolerance") as? Double ?? 0.05
        maxFaces = d.object(forKey: "maxFaces") as? Int ?? 0
        outputMode = OutputMode(rawValue: d.string(forKey: "outputMode") ?? "") ?? .subfolder
        subfolderName = d.string(forKey: "subfolderName") ?? "STEP Files"
        outputFolder = d.string(forKey: "outputFolder") ?? ""
        plateLayout = PlateLayout(rawValue: d.string(forKey: "plateLayout") ?? "") ?? .parts
        replaceExisting = d.object(forKey: "replaceExisting") as? Bool ?? false
        parallelJobs = d.object(forKey: "parallelJobs") as? Int ?? 2
        theme = ThemeChoice(rawValue: d.string(forKey: "theme") ?? "") ?? .dark
        // (Matte blue since 2.0: only an accent someone chose was ever stored, so
        // that one is kept, and one never chosen becomes Matte blue)
        accent = AccentChoice(rawValue: d.string(forKey: "accent") ?? "") ?? .matte
        convertOnDrop = d.object(forKey: "convertOnDrop") as? Bool ?? false
        revealWhenDone = d.object(forKey: "revealWhenDone") as? Bool ?? false
        reverseZoom = d.object(forKey: "reverseZoom") as? Bool ?? false
        splitParts = d.object(forKey: "splitParts") as? Bool ?? true
        colorFaces = d.object(forKey: "colorFaces") as? Bool ?? false
        colorByType = d.object(forKey: "colorByType") as? Bool ?? false
        checkUpdates = d.object(forKey: "checkUpdates") as? Bool ?? true
    }

    /// Auto quality (with the Auto preset): each file gets a quality from its
    /// triangle count. Small meshes are quick even near the top of the
    /// slider; very big ones get a faster setting, so they don't take hours
    /// or make huge STEP files. (triangles below, quality)
    static let autoQualitySteps: [(Int, Double)] = [(50_000, 0.9), (300_000, 0.8), (1_000_000, 0.7), (3_000_000, 0.6)]
    static let autoQualityBiggest = 0.5

    /// The quality Auto picks for a mesh with this many triangles.
    static func pickedQuality(triangles: Int) -> Double {
        for (limit, q) in autoQualitySteps where triangles < limit { return q }
        return autoQualityBiggest
    }

    /// Whether the quality comes from each file's size rather than the slider: always, except
    /// with Smooth. For CAD and Auto the slider only loosened the fit tolerance; the
    /// owners took it away there (2026-11-01). Smooth keeps it for its surface detail.
    var autoQualityOn: Bool { preset != .smooth }

    /// The quality a file with this many triangles is converted at (preset: the file's own, else the chosen one).
    func quality(for triangles: Int?, preset p: Preset? = nil) -> Double {
        if (p ?? preset) != .smooth { return Settings.pickedQuality(triangles: max(triangles ?? 1, 1)) }
        return quality
    }
}

/// The settings a conversion run used, kept with the job (for bug reports).
struct RunSettings {
    let preset: Preset
    /// The quality the file was converted at (Auto quality picks one per file)
    let quality: Double
    let autoQuality: Bool
    let unit: OutputUnit
    /// The unit a custom tolerance was typed in: the Units setting's (the file's own unit may differ when the app asked)
    let toleranceUnit: OutputUnit
    let plateLayout: PlateLayout
    let removeDebris: Bool
    let useCustomTolerance: Bool
    let customTolerance: Double
    let maxFaces: Int

    /// The settings now, for a file with this many triangles (and the unit it is read in, when it has its own).
    init(_ s: Settings, triangles: Int?, unit fileUnit: OutputUnit? = nil, preset filePreset: Preset? = nil) {
        preset = filePreset ?? s.preset
        quality = s.quality(for: triangles, preset: preset)
        autoQuality = s.autoQuality
        unit = fileUnit ?? s.unit
        toleranceUnit = s.unit
        plateLayout = s.plateLayout
        removeDebris = s.removeDebris
        useCustomTolerance = s.useCustomTolerance
        customTolerance = s.customTolerance
        maxFaces = s.maxFaces
    }
}

enum JobStatus: Equatable {
    case inspecting, ready, queued, converting, done, failed, cancelled

    var title: String {
        switch self {
        case .inspecting: return "Reading"
        case .ready: return "Ready"
        case .queued: return "Waiting"
        case .converting: return "Converting"
        case .done: return "Done"
        case .failed: return "Failed"
        case .cancelled: return "Stopped"
        }
    }

    var isBusy: Bool { self == .inspecting || self == .converting }
}

struct ConversionResult {
    var preset: String
    /// The methods behind "mixed" (cad, smooth, faceted), when the
    /// engine names them
    var presets: [String] = []

    /// What the engine saved when neither CAD faces nor smooth surfaces
    /// followed a mesh closely enough: its own flat triangles (not a preset
    /// anyone picks).
    static let facetedTitle = "Flat faces"
    static let facetedTip = "Saved as flat faces, exactly like the mesh: neither CAD faces nor smooth surfaces followed it closely enough, so the mesh's own triangles were kept as a valid solid. This isn't a preset you pick; Smooth with the slider further toward Better may give real surfaces."

    /// The methods behind the reported preset: the engine's list when it
    /// sends one, else CAD and Smooth for "mixed" (what older engines meant).
    var usedKinds: Set<String> {
        if !presets.isEmpty { return Set(presets.map(Self.alias)) }
        if preset == "mixed" { return ["cad", "smooth"] }
        return preset.isEmpty ? [] : [Self.alias(preset)]
    }

    /// Result kinds that are another preset's faces: stl2curves' own sewn
    /// faces are CAD.
    static func alias(_ kind: String) -> String { kind == "stl2curves" ? "cad" : kind }

    /// Some or all of it was saved as the mesh's own flat triangles.
    var faceted: Bool { usedKinds.contains("faceted") }

    static func title(of kind: String) -> String {
        if kind == "faceted" { return facetedTitle }
        return Preset(rawValue: alias(kind))?.title ?? kind.capitalized
    }

    /// Display name of the preset the engine actually used ("mixed" when
    /// the parts of a file used different methods).
    var presetTitle: String {
        if preset == "mixed" {
            let names = ["cad", "smooth", "faceted"].filter { usedKinds.contains($0) }.map(Self.title(of:))
            return names.isEmpty ? "Mixed" : names.joined(separator: " + ")
        }
        return Self.title(of: preset)
    }
    var valid: Bool?
    var solids: Int
    var shells: Int
    var faces: Int
    var fileSize: Int
    var seconds: Double
    var volume: Double
    var meshVolume: Double
    var tolerance: Double
    /// The saved STEP file was opened again and checked
    var checked = false
    var checks: [CheckIssue] = []
    /// Repair steps the engine took because the first check found problems
    var repaired: [String] = []

    /// How closely the shape follows the mesh (nil: not measured)
    var fidelity: Fidelity?

    /// When no method made a shape that follows the mesh, the engine saves
    /// the closest one and offers a valid one too: the user picks which to export
    var alternative: AlternativeVersion?
    var useAlternative = false
    /// The version the user picked (this one unless they picked the alternative)
    var chosen: ConversionResult { useAlternative ? alternative?.result ?? self : self }
    /// The STEP file to export for the version the user picked
    func chosenFile(_ url: URL?) -> URL? { useAlternative ? alternative?.output ?? url : url }
    /// The STEP preview of the version the user picked
    func chosenPreview(_ url: URL?) -> URL? { useAlternative && alternative != nil ? alternative?.preview : url }
    /// The alternative's files (to delete with the result)
    var extraFiles: [URL] { alternative.map { [$0.output] + ($0.preview.map { [$0] } ?? []) } ?? [] }

    var hasErrors: Bool { checks.contains { $0.isError } }
    /// The shape doesn't follow the mesh everywhere
    var offMesh: Bool { fidelity.map { !$0.ok } ?? false }
    var hasIssues: Bool { !checks.isEmpty || valid == false || offMesh }
}

/// A valid second version of a conversion (see ConversionResult.alternative).
final class AlternativeVersion {
    let result: ConversionResult
    let output: URL
    let preview: URL?
    init(result: ConversionResult, output: URL, preview: URL?) {
        self.result = result
        self.output = output
        self.preview = preview
    }
}

/// How closely the STEP shape follows the mesh (engine/mmm/fidelity.py).
struct Fidelity {
    var ok = true
    var tolerance = 0.0
    /// Share of the surface within twice the tolerance
    var within2 = 1.0
    var p99 = 0.0
    var largestGap = 0.0
    /// Share of the surface facing another way than the mesh
    var wrongWay = 0.0
    /// Judged as a noisy scan (its noise is allowed for)
    var scan = false
    /// The first check was close, so it was checked again
    var rechecked = false
    /// Why the engine calls the result poor although the figures look close, in its own words
    /// (`face_words`: a face standing off the mesh, or a mesh repair that moved the surface)
    var reasons: [String] = []

    /// The engine's limit for wrongWay (engine/mmm/fidelity.py, Verdict)
    static let wrongWayMax = 0.005

    init?(event value: Any?) {
        guard let d = value as? [String: Any] else { return nil }
        ok = (d["ok"] as? Bool) != false
        tolerance = d["tolerance"] as? Double ?? 0
        within2 = d["within2"] as? Double ?? 1
        p99 = d["p99"] as? Double ?? 0
        largestGap = d["max"] as? Double ?? 0
        wrongWay = d["wrong_way"] as? Double ?? 0
        scan = (d["mesh_kind"] as? String) == "scan"
        rechecked = (d["rechecked"] as? Bool) == true
        var words: [Any] = d["face_words"] as? [Any] ?? []
        if let w = d["face_words"] as? String { words = [w] }
        reasons = words.compactMap { $0 as? String }
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .map { $0.hasSuffix(".") ? String($0.dropLast()) : $0 }
            .filter { !$0.isEmpty }
    }

    /// The mesh's own repair moved its surface, so the figures compare the shape with the mended mesh.
    var repairMoved: Bool { reasons.contains { $0.contains("mending the mesh moved") } }

    /// What to say after the figures when the result isn't ok: the engine's reasons if it gave any.
    var trouble: String {
        if ok { return "" }
        if !reasons.isEmpty { return " But " + reasons.joined(separator: "; ") + ". Check that spot before relying on the file." }
        return " It doesn't follow the mesh closely everywhere."
    }

    func summary(unit: String) -> String {
        guard tolerance > 0 else { return "the details weren't reported" }
        // rounded down, so a result that fails never shows 100.0%
        let share = (1000 * Swift.min(Swift.max(within2, 0), 1) + 1e-6).rounded(.down) / 10
        let limit = 2 * tolerance
        // (a share the engine rounded up to all of it, beside a gap that is larger, reads as a contradiction)
        let part = share >= 100 && largestGap > limit ? "Nearly all" : String(format: "%.1f", share) + "%"
        // (a gap of 3.4e-11 mm is the arithmetic's own)
        let nothing = tolerance / 100
        let tiny = largestGap > 0 && largestGap < nothing
        let gap = tiny ? "less than \(plainNumber(nothing, 1))" : plainNumber(largestGap, 2)
        let mesh = repairMoved ? "mended mesh" : "mesh"
        var text = "\(part) of the surface is within \(plainNumber(limit, 2)) \(unit) of the \(mesh); "
        text += "the largest gap is \(gap) \(unit)"
        if wrongWay > Self.wrongWayMax {
            text += "; \(String(format: "%.1f", 100 * wrongWay))% of it faces another way than the mesh (wrinkles or dents)"
        }
        if scan { text += " (the mesh is a noisy scan, so its noise is allowed for)" }
        if rechecked { text += " (checked twice, as the first check was close)" }
        return text
    }
}

extension Job {
    /// Files that state their unit: a 3MF's reader turns its numbers into millimeters, a glTF's are meters by its standard
    /// (read as millimeters, a box of 40 mm was saved 0.04 mm long).
    static let statedUnit: [String: OutputUnit] = ["3mf": .mm, "glb": .m, "gltf": .m]

    /// The unit this job's result is in: the one the file states, else the one the last conversion used.
    func resultUnit(_ settings: Settings) -> String {
        if let stated = Job.statedUnit[ext] { return stated.rawValue }
        return (runSettings?.unit ?? settings.unit).rawValue
    }

    /// The preset this one file was given, when it isn't the chosen one (else nil).
    func ownPreset(_ s: Settings) -> Preset? { presetChoice == s.preset ? nil : presetChoice }

}

/// A line of the conversion log. own: one of the engine's own figures, for whoever reads a report, not a sentence for the user.
struct LogLine {
    let text: String
    let own: Bool
}

/// One problem found when the saved STEP file was checked.
struct CheckIssue: Hashable {
    let code: String
    let level: String
    let message: String
    var isError: Bool { level == "error" }
}

/// One thing the mesh check found, and what it did about it.
struct MeshIssue: Hashable {
    let code: String
    let count: Int
    /// fixed / not_fixed / action / note
    let status: String
    let problem: String
    let result: String
    /// The 3MF part it is in ("" for the whole file)
    let part: String

    /// The problem with a capital first letter, to start a sentence.
    var problemCapitalized: String { problem.prefix(1).uppercased() + String(problem.dropFirst()) }
}

/// The engine's mesh check: what it found and fixed, and whether a second
/// check of the fixed mesh found it ready for conversion.
struct MeshCheck {
    /// ok / fixed / action / problems
    var status = "ok"
    var issues: [MeshIssue] = []
    /// nil when the engine didn't report it
    var ready: Bool?
    var problems: [String] = []
    /// What a CAD conversion mended, in its own words ("1 hole filled"), or nil when this isn't such a report;
    /// and the farthest its mending moved the surface (distance in the file's unit, and where)
    var repairs: [String]?
    var moved: (distance: Double, at: [Double])?

    static func statusOf(_ issues: [MeshIssue]) -> String {
        let st = Set(issues.map(\.status))
        return st.contains("not_fixed") ? "problems" : st.contains("action") ? "action" : st.contains("fixed") ? "fixed" : "ok"
    }

    /// This report as the Mesh view shows it after converting. A CAD conversion mends the mesh itself and reports only
    /// what it did: the rows say that, in place of what the check before it had fixed; what that check only noted or
    /// couldn't fix stays, and so do merged pieces (their row has the button that takes it back). (As
    /// `MeshCheck.after_converting` in the Windows and Linux app: before this the view read the issues only and said "Mesh
    /// is clean" after a hole was filled.)
    func afterConverting(before: MeshCheck?, unit: String) -> MeshCheck {
        guard let repairs, issues.isEmpty else { return self }
        var out = self
        var rows = repairs.map { MeshIssue(code: "mended", count: 0, status: "fixed", problem: $0, result: "Mended before converting.", part: "") }
        if let m = moved {
            rows.append(MeshIssue(code: "moved", count: 0, status: "note",
                                  problem: "Mending moved the surface by up to \(plainNumber(m.distance, 2)) \(unit)",
                                  result: "Near (" + m.at.map { String(format: "%.1f", $0) }.joined(separator: ", ") + ").", part: ""))
        }
        if let before { rows += before.issues.filter { $0.status != "fixed" || ["overlaps", "touching_parts"].contains($0.code) } }
        out.issues = rows
        out.status = Self.statusOf(rows)
        return out
    }

    static let titles = ["ok": "Mesh is clean", "fixed": "Mesh fixed",
                         "action": "Your choice needed", "problems": "Mesh has problems"]

    var title: String { Self.titles[status] ?? "Mesh checked" }

    /// Overlapping pieces the user can choose to merge.
    var hasOverlaps: Bool { issues.contains { $0.code == "overlaps" && $0.status == "action" } }

    var fixedAnything: Bool { issues.contains { $0.status == "fixed" } }

    /// The user chose to keep touching parts separate: the engine reports
    /// that as a note (the same words as engine/mmm/meshcheck.py).
    mutating func keptPartsSeparate() {
        issues = issues.map { i in
            guard i.code == "touching_parts" else { return i }
            return MeshIssue(code: i.code, count: i.count, status: "note", problem: i.problem,
                             result: "Kept as separate parts, as you chose. Use “Merge Touching Parts” to join them into one solid.",
                             part: i.part)
        }
        status = Self.statusOf(issues)
    }

    /// The engine's "mesh_check" JSON (nil when it isn't there).
    init?(event value: Any?) {
        guard let d = value as? [String: Any] else { return nil }
        if let s = d["status"] as? String, !s.isEmpty { status = s }
        for case let i as [String: Any] in (d["issues"] as? [Any] ?? []) {
            issues.append(MeshIssue(code: i["code"] as? String ?? "",
                                    count: i["count"] as? Int ?? 0,
                                    status: i["status"] as? String ?? "note",
                                    problem: i["problem"] as? String ?? "",
                                    result: i["result"] as? String ?? "",
                                    part: i["part"] as? String ?? ""))
        }
        if let v = d["verified"] as? [String: Any] {
            ready = v["ready"] as? Bool
            problems = (v["problems"] as? [Any] ?? []).compactMap { $0 as? String }
        }
        if let r = d["repairs"] as? [Any] {
            repairs = r.compactMap { $0 as? String }.filter { !$0.trimmingCharacters(in: .whitespaces).isEmpty }
        }
        if let r = d["repair_moved"] as? [String: Any], let dist = (r["distance"] as? NSNumber)?.doubleValue, dist > 0,
           let at = r["at"] as? [Any], at.count == 3 {
            moved = (dist, at.map { ($0 as? NSNumber)?.doubleValue ?? 0 })
        }
    }
}

extension ConversionResult {
    init(event ev: [String: Any]) {
        self.init(
            preset: ev["preset"] as? String ?? "",
            valid: ev["valid"] as? Bool,
            solids: ev["solids"] as? Int ?? 0,
            shells: ev["shells"] as? Int ?? 0,
            faces: ev["faces"] as? Int ?? 0,
            fileSize: ev["file_size"] as? Int ?? 0,
            seconds: ev["seconds"] as? Double ?? 0,
            volume: ev["volume"] as? Double ?? 0,
            meshVolume: ev["mesh_volume"] as? Double ?? 0,
            tolerance: ev["tolerance"] as? Double ?? 0
        )
        presets = (ev["presets"] as? [Any] ?? []).compactMap { $0 as? String }
        checked = ev["checked"] as? Bool ?? false
        repaired = ev["repaired"] as? [String] ?? []
        fidelity = Fidelity(event: ev["fidelity"])
        checks = (ev["checks"] as? [[String: Any]] ?? []).map {
            CheckIssue(code: $0["code"] as? String ?? "", level: $0["level"] as? String ?? "warning",
                       message: $0["message"] as? String ?? "")
        }
        if var alt = ev["alternative"] as? [String: Any], let o = alt["output"] as? String,
           FileManager.default.fileExists(atPath: o) {
            alt.removeValue(forKey: "alternative")
            var a = ConversionResult(event: alt)
            a.preset = preset
            a.presets = presets
            a.seconds = seconds
            a.meshVolume = meshVolume
            a.tolerance = tolerance
            let pv = (alt["preview"] as? String).flatMap { FileManager.default.fileExists(atPath: $0) ? URL(fileURLWithPath: $0) : nil }
            alternative = AlternativeVersion(result: a, output: URL(fileURLWithPath: o), preview: pv)
        }
    }
}

/// One part of a 3MF project (a separate STL in the slicer).
struct JobPart: Identifiable {
    let index: Int
    let name: String
    let triangles: Int
    let bboxSize: [Double]?
    var inputPreview: URL?
    var outputPreview: URL?
    /// The converted STEP file, kept in the app's temporary folder until it is exported
    var outputURL: URL?
    /// Where the user exported it
    var exportedURL: URL?
    var result: ConversionResult?
    var id: Int { index }
}

/// The heads-up for very detailed conversions. At the top of the quality
/// slider the engine keeps the fine detail of dense meshes
/// (engine/mmm/smooth.py, fine_cage_budget): the number of surfaces grows
/// with the mesh, which makes much bigger STEP files and longer conversions.
/// The numbers mirror the engine's (and desktop/mmm_app/detail.py).
enum FineDetail {
    static let start = 0.85
    static let trianglesPerCageVertex = 43.0
    static let maxCage = 60000.0
    static let kbPerPatch = 0.65        // STEP file size per surface patch (measured)
    static let normalPatches = 16000    // about the most one piece gets without fine detail
    static let warnRatio = 3

    /// Surface patches for one piece of this many triangles (0 = fine detail off).
    static func patches(triangles: Int, quality: Double) -> Int {
        let q = min(max(quality, 0), 1)
        guard q > start, triangles > 0 else { return 0 }
        let c = pow(10.0, (q - 1) / (1 - start)) / trianglesPerCageVertex
        return 4 * Int(min(maxCage, Double(triangles) * c))
    }

    /// Megabytes when this file will be far bigger and slower than usual (an
    /// upper bound: CAD-like parts and small pieces don't use fine detail).
    static func estimateMB(triangles: Int?, quality: Double, preset: Preset, maxFaces: Int) -> Double? {
        guard let t = triangles, preset != .cad, maxFaces == 0 else { return nil }
        let n = patches(triangles: t, quality: quality)
        guard n >= warnRatio * normalPatches else { return nil }
        return Double(n) * kbPerPatch / 1000
    }

    /// quality: each job's quality (Auto quality picks one per file).
    static func warning(jobs: [Job], quality: (Job) -> Double, preset: Preset, maxFaces: Int) -> String? {
        var hits: [(mb: Double, job: Job)] = []
        for j in jobs {
            if let mb = estimateMB(triangles: j.triangles, quality: quality(j), preset: preset, maxFaces: maxFaces) {
                hits.append((mb: mb, job: j))
            }
        }
        hits.sort { $0.mb > $1.mb }
        guard let top = hits.first, let t = top.job.triangles else { return nil }
        let mb = top.mb, job = top.job
        let millions = Double(t) / 1e6
        let tris = millions >= 1 ? "\(millions.formatted(.number.precision(.fractionLength(1)))) million" : t.formatted()
        let size = Int(mb.rounded()).formatted()
        var text = "Best quality keeps the fine surface detail of dense meshes. “\(job.fileName)” has \(tris) triangles, "
        text += "so its STEP file can grow to about \(size) MB, several times the usual size, and converting it takes a lot longer."
        let others = hits.count - 1
        if others > 0 { text += " \(others) more file\(others == 1 ? " is" : "s are") very dense too." }
        return text + " Move the slider a little to the left for a smaller, faster file."
    }
}

final class Job: ObservableObject, Identifiable {
    let id = UUID()
    let url: URL
    @Published var status: JobStatus = .inspecting
    @Published var stage: String = ""
    @Published var progress: Double = 0
    @Published var triangles: Int?
    @Published var bodies: Int?
    @Published var openShells: Int?
    @Published var parts: Int?
    /// false when the file could not even be read (it is read again before anything else)
    @Published var readable = true
    @Published var bboxSize: [Double]?
    @Published var result: ConversionResult?
    @Published var error: String?
    /// Why it went wrong, in plain words, and the technical details for a
    /// bug report (from the engine's error event)
    @Published var errorReason: String?
    @Published var errorDetails: String?
    /// What the mesh check found, and whether overlapping pieces are merged
    /// into one solid (the user's choice, per file)
    @Published var meshCheck: MeshCheck?
    @Published var mergeOverlaps = false
    @Published var mergeError: String?
    /// 3MF parts that touch each other (the part names of each group), and
    /// what to do with them: nil (not asked yet), "split" or "merge"
    @Published var touching: [[String]] = []
    @Published var touchingChoice: String?
    /// The unit this one file was made in, when the app had to ask (nil: the Units setting)
    @Published var unitChoice: OutputUnit?
    /// The file's extension, lowercased
    var ext: String { url.pathExtension.lowercased() }
    /// The engine took it for a sculpted shape when it was read (nil: not known yet), and the hint was sent away
    @Published var sculpted: Bool?
    @Published var hintDismissed = false
    /// The preset of this one file, when the user took the hint (nil: the chosen one)
    @Published var presetChoice: Preset?
    /// The engine still judging which preset suits the file, after it was read
    var hintTask: EngineTask?
    /// Stopped to be converted again with another preset
    var startAgain = false

    /// The unit the file's numbers are in: the one its kind states, else its own answer, if the app had to ask, else the
    /// Units setting.
    func unit(_ s: Settings) -> OutputUnit { Job.statedUnit[ext] ?? unitChoice ?? s.unit }

    /// The preset it is converted with: its own, if the user took the hint for a sculpted shape, else the chosen one.
    func preset(_ s: Settings) -> Preset { presetChoice ?? s.preset }
    /// Convert as soon as it has been read again (the choice came first)
    var convertAfterRead = false
    /// The settings of the last conversion run
    var runSettings: RunSettings?
    /// Where "Save Fixed Mesh" last saved this file's fixed mesh
    @Published var savedFixedMesh: URL?
    /// The fixed mesh is being saved right now
    @Published var savingFixedMesh = false
    /// Read again after a change (no automatic conversion then)
    var reinspecting = false
    /// Size of the file in bytes (for bug reports)
    var fileSize: Int?
    @Published var warnings: [String] = []
    @Published var log: [LogLine] = []
    @Published var inputPreview: URL?
    @Published var outputPreview: URL?
    /// The converted STEP file, kept in the app's temporary folder until it is exported
    @Published var outputURL: URL?
    /// Where the user exported it
    @Published var exportedURL: URL?
    @Published var usedPreset: Preset?
    /// Parts of a 3MF project (empty for plain mesh files)
    @Published var partList: [JobPart] = []
    /// Save each part as its own STEP file
    @Published var split = true
    /// What the user set for this file (nil: it follows the setting)
    var splitChoice: Bool?
    /// Selected tab when the parts are split
    @Published var selectedPart = 0
    var task: EngineTask?
    var startedAt: Date?

    init(url: URL) { self.url = url }

    var canSplit: Bool { partList.count > 1 }
    var isSplit: Bool { split && partList.count > 1 }
    var currentPart: JobPart? {
        isSplit && partList.indices.contains(selectedPart) ? partList[selectedPart] : nil
    }
    /// The converted STEP files waiting in the temporary folder (part index for split 3MFs)
    var resultFiles: [(source: URL, part: Int?)] {
        if isSplit {
            return partList.indices.compactMap { i in
                partList[i].outputURL.map { (partList[i].result?.chosenFile($0) ?? $0, i) }
            }
        }
        return outputURL.map { [(result?.chosenFile($0) ?? $0, nil)] } ?? []
    }
    /// Every STEP file the user exported from this job
    var exportedFiles: [URL] {
        isSplit ? partList.compactMap { $0.exportedURL } : (exportedURL.map { [$0] } ?? [])
    }
    var isExported: Bool { !exportedFiles.isEmpty }
    /// Converted, but not saved anywhere yet
    var needsExport: Bool { status == .done && !resultFiles.isEmpty && !isExported }

    /// Drops the results of a previous conversion and returns the temporary
    /// files to delete (exported files stay where they are).
    func clearResults() -> [URL] {
        var old: [URL] = result?.extraFiles ?? []
        if let o = outputPreview { old.append(o) }
        if let o = outputURL { old.append(o) }
        for i in partList.indices {
            old += partList[i].result?.extraFiles ?? []
            if let o = partList[i].outputPreview { old.append(o) }
            if let o = partList[i].outputURL { old.append(o) }
            partList[i].outputPreview = nil
            partList[i].outputURL = nil
            partList[i].exportedURL = nil
            partList[i].result = nil
        }
        result = nil
        outputPreview = nil
        outputURL = nil
        exportedURL = nil
        return old
    }

    var name: String { url.deletingPathExtension().lastPathComponent }

    var canConvert: Bool {
        readable && (status == .ready || status == .failed || status == .cancelled)
    }
    var fileName: String { url.lastPathComponent }
}

final class AppModel: ObservableObject {
    @Published var jobs: [Job] = []
    @Published var selection: UUID?
    @Published var engineMissing = false
    /// Open export window
    @Published var exportRequest: ExportRequest?
    let settings: Settings
    /// Views that depend on job states (Stop all, Convert N files, …) observe
    /// the model, so job status changes are forwarded to it.
    private var jobWatchers: [UUID: AnyCancellable] = [:]

    private func watch(_ job: Job) {
        jobWatchers[job.id] = job.$status
            .merge(with: job.$readable.map { _ in job.status })
            .merge(with: job.$exportedURL.map { _ in job.status })
            .dropFirst()
            .receive(on: DispatchQueue.main)
            .sink { [weak self] _ in self?.objectWillChange.send() }
    }
    private let previewDir: URL
    /// Engines saving a fixed mesh ("Save Fixed Mesh")
    private var fixTasks: [EngineTask] = []
    /// Files waiting to be asked about their touching parts (one at a time)
    private var touchWaiting: [Job] = []
    /// Files waiting to be asked which unit they were made in
    private var unitWaiting: [Job] = []
    /// Kinds of file that don't state their unit
    static let noUnit: Set<String> = ["stl", "obj", "ply", "off"]
    /// The largest side up to which such a file is asked about, in its own units (as `ASK_UNIT_BELOW` in the
    /// Windows and Linux app: counted on 2026-12-29, of 2,111 parts surely in millimeters 6 are 1 to 10 units
    /// across; of 30 designs drawn and saved in inches 24 would be)
    static let askUnitBelow = 10.0
    static let millimeters: [OutputUnit: Double] = [.mm: 1, .cm: 10, .m: 1000, .in: 25.4]
    private var stampCount = 0

    /// A new part for temporary file names every time (the preview cache
    /// goes by file name).
    private func nextStamp() -> String {
        stampCount += 1
        return "\(Int(Date().timeIntervalSince1970))-\(stampCount)"
    }

    static let acceptedExtensions: Set<String> = ["stl", "obj", "ply", "off", "3mf", "glb", "gltf"]

    init(settings: Settings) {
        self.settings = settings
        previewDir = FileManager.default.temporaryDirectory.appendingPathComponent("ManifoldMeshMix-\(ProcessInfo.processInfo.processIdentifier)")
        try? FileManager.default.createDirectory(at: previewDir, withIntermediateDirectories: true)
        engineMissing = EngineLocator.command() == nil
        DispatchQueue.global(qos: .utility).async { Self.removeStalePreviewDirs() }
    }

    // MARK: preview files (3D previews live in a temporary folder)

    /// Deletes this session's preview folder (called when the app quits).
    func cleanUpPreviews() {
        try? FileManager.default.removeItem(at: previewDir)
    }

    private func discardPreviews(_ urls: [URL?]) {
        for case let u? in urls { try? FileManager.default.removeItem(at: u) }
    }

    /// Preview folders of earlier sessions that didn't quit normally.
    private static func removeStalePreviewDirs() {
        let fm = FileManager.default
        guard let items = try? fm.contentsOfDirectory(at: fm.temporaryDirectory, includingPropertiesForKeys: nil) else { return }
        let prefix = "ManifoldMeshMix-"
        for u in items where u.lastPathComponent.hasPrefix(prefix) {
            guard let pid = Int32(u.lastPathComponent.dropFirst(prefix.count)) else { continue }
            if pid != ProcessInfo.processInfo.processIdentifier && kill(pid, 0) != 0 {
                try? fm.removeItem(at: u)
            }
        }
    }

    var selectedJob: Job? { jobs.first { $0.id == selection } }

    var convertibleCount: Int {
        jobs.filter { [.ready, .failed, .cancelled, .done].contains($0.status) }.count
    }

    var pendingCount: Int { jobs.filter { $0.canConvert }.count }

    var runningCount: Int { jobs.filter { $0.status == .converting }.count }

    // MARK: adding files

    /// A line on what was given and not added, under the drop area ("" for none), and how long it stays, in seconds
    @Published var note = ""
    static let noteSeconds = 15.0
    private var noteCount = 0

    private func say(_ text: String) {
        note = text
        noteCount += 1
        let n = noteCount
        DispatchQueue.main.asyncAfter(deadline: .now() + Self.noteSeconds) { [weak self] in
            guard let self, self.noteCount == n else { return }
            self.note = ""
        }
    }

    /// What became of the files that were given and not added, in one line ("" when all were): the drop area lit up for a
    /// STEP file or a ZIP as if it took them, and then nothing happened.
    private static func leftOut(other: [URL], empty: [URL], listed: [Job]) -> String {
        let kinds = "STL, 3MF, OBJ or PLY"
        var out: [String] = []
        if let u = other.first {
            out.append(other.count == 1 ? "“\(u.lastPathComponent)” was left out: it isn't a mesh file (\(kinds))."
                                        : "\(other.count) files were left out: they aren't mesh files (\(kinds)).")
        }
        if let u = empty.first {
            out.append(empty.count == 1 ? "No mesh files (\(kinds)) in “\(u.lastPathComponent)”."
                                        : "No mesh files (\(kinds)) in \(empty.count) of the folders.")
        }
        if let j = listed.first {
            out.append(listed.count == 1 ? "“\(j.fileName)” is on the list already."
                                         : "\(listed.count) files are on the list already.")
        }
        return out.joined(separator: " ")
    }

    func add(urls: [URL]) {
        var files: [URL] = []
        var other: [URL] = []       // no meshes
        var empty: [URL] = []       // folders without any
        var listed: [Job] = []      // on the list already
        let before = jobs
        let fm = FileManager.default
        for u in urls {
            var isDir: ObjCBool = false
            if fm.fileExists(atPath: u.path, isDirectory: &isDir), isDir.boolValue {
                let had = files.count
                if let en = fm.enumerator(at: u, includingPropertiesForKeys: nil, options: [.skipsHiddenFiles]) {
                    for case let f as URL in en where Self.acceptedExtensions.contains(f.pathExtension.lowercased()) {
                        files.append(f)
                    }
                }
                if files.count == had { empty.append(u) }
            } else if Self.acceptedExtensions.contains(u.pathExtension.lowercased()) {
                files.append(u)
            } else {
                other.append(u)
            }
        }
        var firstNew: Job?
        for f in files {
            if let have = jobs.first(where: { $0.url.standardizedFileURL == f.standardizedFileURL && $0.status != .done }) {
                if before.contains(where: { $0 === have }) && !listed.contains(where: { $0 === have }) {
                    listed.append(have)
                    readAnew(have)      // (one that couldn't be read then: adding it again asks for another try)
                }
                continue
            }
            let job = Job(url: f)
            job.fileSize = (try? f.resourceValues(forKeys: [.fileSizeKey]))?.fileSize
            watch(job)
            jobs.append(job)
            if firstNew == nil { firstNew = job }
            inspect(job)
        }
        if let j = firstNew ?? listed.first { selection = j.id }
        say(Self.leftOut(other: other, empty: empty, listed: listed))
    }

    /// Try again, for a file that couldn't be read: it may have been mended or put back, or the Mac was short of memory then.
    func readAnew(_ job: Job) {
        guard !job.readable, job.status == .failed else { return }
        job.readable = true
        reread(job)
        job.reinspecting = false        // (its first real reading: it converts by itself if that is set)
    }

    func openPanel() {
        let p = NSOpenPanel()
        p.allowsMultipleSelection = true
        p.canChooseDirectories = true
        p.canChooseFiles = true
        p.allowedContentTypes = Self.acceptedExtensions.compactMap { UTType(filenameExtension: $0) }
        p.message = "Choose mesh files (STL, 3MF, OBJ, PLY) or folders to convert"
        // start where the last pick was made, while that folder still exists
        var isDir: ObjCBool = false
        let last = settings.lastOpenFolder
        if !last.isEmpty, FileManager.default.fileExists(atPath: last, isDirectory: &isDir), isDir.boolValue {
            p.directoryURL = URL(fileURLWithPath: last, isDirectory: true)
        }
        if p.runModal() == .OK {
            // (the folder the pick sits in: for a chosen folder, the one around it)
            if let first = p.urls.first { settings.lastOpenFolder = first.deletingLastPathComponent().path }
            add(urls: p.urls)
        }
    }

    @discardableResult
    func chooseOutputFolder() -> Bool {
        let p = NSOpenPanel()
        p.canChooseDirectories = true
        p.canChooseFiles = false
        p.canCreateDirectories = true
        p.prompt = "Use Folder"
        p.message = "Choose the folder to export STEP files to"
        if p.runModal() == .OK, let u = p.url {
            settings.outputFolder = u.path
            settings.outputMode = .custom
            return true
        }
        return false
    }

    // MARK: inspect

    private func inspect(_ job: Job) {
        // a new name every time: the preview cache goes by file name, and
        // merging overlapping pieces reads the file again
        let stamp = nextStamp()
        let prev = previewDir.appendingPathComponent("\(job.id.uuidString)-in-\(stamp).mmmp")
        let partDir = previewDir.appendingPathComponent("\(job.id.uuidString)-parts-\(stamp)", isDirectory: true)
        let s = settings
        var args = ["inspect", job.url.path, "--json", "--preview", prev.path, "--part-previews", partDir.path,
                    "--repair", engineRepair, "--layout", s.plateLayout.rawValue,
                    "--touching-parts", job.touchingChoice ?? "ask", "--suits"]
        if !s.removeDebris { args.append("--keep-debris") }
        if job.mergeOverlaps { args.append("--merge-overlaps") }
        guard let t = EngineTask(arguments: args) else {
            job.status = .failed
            job.error = AppModel.engineMissingMessage
            job.readable = false        // (not read yet: trying again reads it first)
            engineMissing = true
            return
        }
        if engineMissing { engineMissing = false }
        job.task = t
        job.stage = ""
        job.progress = 0
        // With --suits the engine goes on for a moment after the result, judging which preset suits the file (its
        // "suits" event). The file counts as read at the result: the task then only waits for that answer.
        var finishedReading = false
        var readEnded: (Int32) -> Void = { _ in }
        t.onEvent = { [weak self, weak job] ev in
            guard let self, let job else { return }
            if finishedReading {
                if ev["event"] as? String == "suits", job.hintTask === t {
                    job.sculpted = (ev["preset"] as? String) == "smooth"
                }
                return
            }
            if ev["event"] as? String == "stage" {
                // what the mesh check is doing right now
                job.stage = ev["stage"] as? String ?? ""
                if let p = ev["progress"] as? Double { job.progress = Swift.max(job.progress, p) }
            } else if ev["event"] as? String == "progress" {
                if let p = ev["progress"] as? Double { job.progress = Swift.max(job.progress, p) }
            } else if ev["event"] as? String == "result" {
                job.triangles = ev["triangles"] as? Int ?? ev["input_triangles"] as? Int
                job.bodies = ev["bodies"] as? Int
                job.openShells = ev["open_shells"] as? Int
                job.parts = ev["parts"] as? Int
                if let bb = ev["bbox"] as? [[Double]], bb.count == 2 {
                    job.bboxSize = zip(bb[1], bb[0]).map { $0 - $1 }
                }
                job.meshCheck = MeshCheck(event: ev["mesh_check"])
                // (the unit's note too, also when the file is read again: it was lost then)
                self.sayUnit(job)
                // groups of 3MF parts that touch each other (their names)
                job.touching = (ev["touching"] as? [[String: Any]] ?? []).compactMap { g in
                    (g["names"] as? [Any]).map { $0.map { "\($0)" } }
                }
                if let list = ev["part_list"] as? [[String: Any]], list.count > 1 {
                    job.partList = list.enumerated().map { k, e in
                        var size: [Double]?
                        if let bb = e["bbox"] as? [[Double]], bb.count == 2 { size = zip(bb[1], bb[0]).map { $0 - $1 } }
                        return JobPart(index: e["index"] as? Int ?? k,
                                       name: e["name"] as? String ?? "Part \(k + 1)",
                                       triangles: e["triangles"] as? Int ?? 0,
                                       bboxSize: size,
                                       inputPreview: (e["preview"] as? String).map { URL(fileURLWithPath: $0) })
                    }
                    job.split = (job.splitChoice ?? self.settings.splitParts) && self.splitAvailable
                    job.selectedPart = 0
                }
                if !t.cancelled && self.jobs.contains(where: { $0 === job }) {
                    finishedReading = true
                    job.hintTask = t
                    readEnded(0)
                    // (each holds its mesh in memory: a hint less, not a slower app)
                    let judging = self.jobs.filter { $0.hintTask != nil }
                    if judging.count > Self.judgingLimit, let oldest = judging.first { Self.stopJudging(oldest) }
                }
            } else if ev["event"] as? String == "error" {
                AppModel.takeError(job, ev)
            }
        }
        t.onExit = { [weak self, weak job] status, _ in
            guard let self else { return }
            if finishedReading {
                // read long ago; however its judging ended
                if let job, job.hintTask === t { job.hintTask = nil }
                return
            }
            readEnded(status)
        }
        readEnded = { [weak self, weak job] status in
            guard let self else { return }
            guard let job, self.jobs.contains(where: { $0 === job }) else {
                // removed from the list while it was being read
                self.discardPreviews([prev, partDir])
                return
            }
            job.task = nil
            job.stage = ""
            job.progress = 0
            if status == 0 && !t.cancelled {
                job.inputPreview = prev
                job.status = .ready
                if !job.touching.isEmpty && job.touchingChoice == nil {
                    // ask whether to keep the touching parts separate (then convert)
                    self.askTouching(job)
                } else if self.unitIsOdd(job) && job.unitChoice == nil {
                    // ask which unit it was made in (then convert)
                    self.askUnit(job)
                } else if job.convertAfterRead
                            || (self.settings.convertOnDrop && job.mergeError == nil && !job.reinspecting) {
                    // not converted on its own after a merge failed or when read again
                    self.enqueue(job)
                }
                job.convertAfterRead = false
                job.reinspecting = false
            } else if job.mergeOverlaps && !t.cancelled {
                // merging went wrong: read the file again the usual way
                job.mergeOverlaps = false
                job.mergeError = job.error ?? "The overlapping pieces couldn't be merged."
                job.error = nil
                job.errorReason = nil
                job.errorDetails = nil
                self.discardPreviews([prev, partDir])
                job.status = .inspecting
                self.inspect(job)
            } else {
                job.reinspecting = false
                job.convertAfterRead = false
                job.status = .failed
                job.readable = false
                if job.error == nil {
                    if t.signaled && status == SIGKILL {
                        job.error = "macOS stopped reading this file, most likely because it is too big for the free memory. Close other apps and try again."
                    } else if status != 0 {
                        // (a file that is damaged is told by the engine itself: this is the engine ending without a word)
                        job.error = "This file couldn't be read: the converter stopped unexpectedly. Try again; if it happens again, the file may be damaged."
                    } else {
                        job.error = "This file couldn't be read. It may be damaged, or not a 3D mesh."
                    }
                }
            }
        }
        do { try t.start() } catch {
            job.task = nil
            job.reinspecting = false
            job.convertAfterRead = false
            job.status = .failed
            job.readable = false
            job.error = "The converter couldn't start (\(error.localizedDescription)). Try reinstalling Mesh Mix-S2C."
        }
    }

    /// Joins the pieces of the file that overlap each other into one solid
    /// (or keeps them separate again). The file is read and checked again,
    /// and a finished file goes back to Ready.
    func setMergeOverlaps(_ job: Job, _ on: Bool) {
        guard job.mergeOverlaps != on, job.readable, !job.status.isBusy, job.status != .queued else { return }
        if job.needsExport && !confirmDiscard(count: 1, action: "Change") { return }
        job.mergeOverlaps = on
        job.mergeError = nil
        reread(job)
    }

    /// Asks (one file at a time) whether parts that touch each other stay
    /// separate or are merged into one solid.
    private func askTouching(_ job: Job) {
        touchWaiting.append(job)
        if touchWaiting.count == 1 {
            DispatchQueue.main.async { [weak self] in self?.askNextTouching() }
        }
    }

    private func askNextTouching() {
        // files read while the question is open join the queue
        while let job = touchWaiting.first {
            if jobs.contains(where: { $0 === job }) && job.touchingChoice == nil && job.status == .ready {
                let choice = SelfTest.isActive ? "split" : askTouchingAlert(job)
                setTouchingChoice(job, choice, convert: settings.convertOnDrop)
            }
            touchWaiting.removeFirst()
        }
    }

    /// The unit a file's numbers are in: the one its kind states, else its own answer, if the app had to ask, else the Units
    /// setting.
    func fileUnit(_ job: Job) -> OutputUnit { job.unit(settings) }

    /// Whether the mesh check found the model so small that millimeters are unlikely, in a file that doesn't state its
    /// unit, while Units is still at millimeters (someone who changed it has answered already). The answer is a label:
    /// the engine finds the same faces whatever it is, and writes the STEP in that unit.
    func unitIsOdd(_ job: Job) -> Bool {
        guard Self.noUnit.contains(job.ext), settings.unit == .mm, job.meshCheck != nil, let size = job.bboxSize?.max() else { return false }
        return size > 0 && size <= Self.askUnitBelow
    }

    /// Whether the Mesh view offers "Change Unit…": for a file the app asks about, and for one that has an answer.
    func unitCanChange(_ job: Job) -> Bool { unitIsOdd(job) || job.unitChoice != nil }

    private func askUnit(_ job: Job) {
        unitWaiting.append(job)
        if unitWaiting.count == 1 {
            DispatchQueue.main.async { [weak self] in self?.askNextUnit() }
        }
    }

    private func askNextUnit() {
        while let job = unitWaiting.first {
            if jobs.contains(where: { $0 === job }) && job.unitChoice == nil && job.status == .ready && unitIsOdd(job) {
                // (all as small that are ready and unanswered are asked about once)
                let same = [job] + jobs.filter { $0 !== job && $0.status == .ready && $0.unitChoice == nil && unitIsOdd($0) }
                let choice = SelfTest.isActive ? settings.unit : askUnitAlert(same)
                for j in same { setUnitChoice(j, choice, convert: settings.convertOnDrop) }
            }
            unitWaiting.removeFirst()
        }
    }

    /// Models so small that millimeters are unlikely: which unit were they made in? One answer for all of them.
    private func askUnitAlert(_ group: [Job]) -> OutputUnit {
        guard let job = group.first, let size = job.bboxSize?.max() else { return settings.unit }
        let more = group.count - 1
        let n = String(format: "%.3g", size)
        let a = NSAlert()
        a.messageText = "“\(job.fileName)” is \(n) units across"
        a.informativeText = "Is that \(n) mm, \(n) inches (\(String(format: "%.3g", size * 25.4)) mm) or \(n) meters "
            + "(\(String(format: "%.4g", size * 1000)) mm)? The file doesn't say.\n\n"
            + (more > 0 ? "\(more) more file\(more > 1 ? "s" : "") just added \(more > 1 ? "are" : "is") as small: the answer counts for all of them. "
                        : "The answer counts for this file alone. ")
            + "You can change it later in the Mesh view."
        // the first button is the default (Return)
        a.addButton(withTitle: "Millimeters")
        a.addButton(withTitle: "Inches")
        a.addButton(withTitle: "Meters")
        switch a.runModal() {
        case .alertSecondButtonReturn: return .in
        case .alertThirdButtonReturn: return .m
        default: return .mm
        }
    }

    /// The Mesh view's "Change Unit…".
    func askUnitAgain(_ job: Job) {
        guard job.bboxSize != nil, !job.status.isBusy, job.status != .queued else { return }
        setUnitChoice(job, askUnitAlert([job]))
    }

    /// The unit this one file was made in; every other file keeps the Units setting. A finished file goes back to Ready.
    func setUnitChoice(_ job: Job, _ unit: OutputUnit, convert: Bool = false) {
        guard !job.status.isBusy, job.status != .queued else { return }
        let before = fileUnit(job)
        if job.status == .done && unit != before {
            if job.needsExport && !confirmDiscard(count: 1, action: "Change") { return }
            discardPreviews(job.clearResults())
            job.status = .ready
            job.stage = ""
        }
        job.unitChoice = unit
        sayUnit(job)
        if convert { enqueue(job) }
    }

    /// The Units setting was changed: it counts for every file not converted yet, also for those the app had asked
    /// about. (An answer that stayed on made a part in inches 25.4 times too small.)
    func unitsChanged() {
        for j in jobs {
            j.unitChoice = nil
            sayUnit(j)
        }
    }

    /// How many files may hold their mesh while the engine judges which preset suits them (as INSPECT_LIMIT)
    static let judgingLimit = 3

    /// Whether to say that Smooth may suit this file better: the engine takes it for a sculpted shape, it is (or is
    /// about to be) converted with CAD, and the hint hasn't been sent away.
    func hintSmooth(_ job: Job) -> Bool {
        job.sculpted == true && !job.hintDismissed && job.preset(settings) == .cad
            && [.ready, .queued, .converting, .cancelled, .failed].contains(job.status)
    }

    /// Gives one file a preset of its own (nil: the chosen one again). A running conversion is stopped and started
    /// again with it: a sculpture on CAD can run for hours. A finished file is converted again (asked first, when its result
    /// isn't exported).
    func setPresetChoice(_ job: Job, _ preset: Preset?) {
        if job.status == .done {
            if job.needsExport && !confirmDiscard(count: 1, action: "Convert") { return }
            job.presetChoice = preset
            discardPreviews(job.clearResults())
            enqueue(job)
            return
        }
        job.presetChoice = preset
        if job.status == .converting {
            job.startAgain = true
            cancel(job)
        }
    }

    func dismissHint(_ job: Job) { job.hintDismissed = true }

    private static func stopJudging(_ job: Job) {
        let t = job.hintTask
        job.hintTask = nil
        job.sculpted = nil
        t?.cancel()
    }

    /// The mesh check's note on the size speaks of the largest side, as the question does (the check measures the
    /// diagonal), and says what was answered (the check never hears of it).
    private func sayUnit(_ job: Job) {
        guard var mc = job.meshCheck, let size = job.bboxSize?.max() else { return }
        let u = fileUnit(job)
        let across = lengthText(size * (Self.millimeters[u] ?? 1)) + " across"
        // (every row changed here is a note: the check's status stays as it is)
        if Job.statedUnit[job.ext] != nil {
            mc.issues = Self.withSize(mc.issues, problem: "The model is \(across)", result: "That is by the unit the file states.")
        } else if size <= 0 || size > Self.askUnitBelow {
            mc.issues = Self.withSize(mc.issues, problem: "The model is \(plainNumber(size)) units across", result: sizeAdvice(job, size))
        } else {
            let note = MeshIssue(code: "scale", count: 0, status: "note", problem: "The model is \(plainNumber(size)) units across",
                                 result: "Read as \(u.title.lowercased()): \(across).", part: "")
            mc.issues = mc.issues.filter { $0.code != "scale" } + [note]
        }
        job.meshCheck = mc
    }

    /// The rows with the note on the size, if there is one, in these words.
    private static func withSize(_ issues: [MeshIssue], problem: String, result: String) -> [MeshIssue] {
        issues.map { i in
            i.code == "scale" ? MeshIssue(code: i.code, count: i.count, status: i.status, problem: problem, result: result, part: i.part) : i
        }
    }

    /// For a very large model. (The check says to change Units if it was made in a smaller unit than millimeters: the app
    /// offers none.)
    private func sizeAdvice(_ job: Job, _ size: Double) -> String {
        let u = fileUnit(job)
        let across = lengthText(size * (Self.millimeters[u] ?? 1))
        return "Read as \(u.title.lowercased()): \(across) across. If that is too big, scale it in the program that made it."
    }

    /// The engine's warnings, which are written for its command line too, with advice that fits this window; nil: nothing is
    /// left to say.
    private func inTheAppsWords(_ job: Job, _ message: String, preset: Preset) -> String? {
        // (the fault record lies in the app's temporary folder, where nobody finds it, and goes when the app is closed)
        let text = message.replacingOccurrences(of: #" The details are in \S+\.faults\.json\."#, with: "", options: .regularExpression)
        if text.contains("change Units in the settings") {
            // (someone who has said which unit the file is in isn't told to go and set one)
            if job.unitChoice != nil || Job.statedUnit[job.ext] != nil || settings.unit != .mm { return nil }
            if text.contains("smaller unit"), let size = job.bboxSize?.max() {
                return "The model is \(plainNumber(size)) units across. " + sizeAdvice(job, size)
            }
        }
        let advice = preset == .smooth ? "Move the slider toward Better, or try CAD." : "The other preset, Smooth, may do better."
        return text.replacingOccurrences(of: "Try a higher quality, or another preset.", with: advice)
    }

    /// Groups of part names as one line ("A, B; C, D"), the first `limit`
    /// names only and "and N more" after them: a 3MF of 334 touching parts
    /// listed them all, and the alert's buttons were off the screen.
    static func shortNameList(_ groups: [[String]], limit: Int = 8) -> String {
        var out: [String] = []
        var shown = 0
        for g in groups {
            let take = Array(g.prefix(max(0, limit - shown)))
            if !take.isEmpty { out.append(take.joined(separator: ", ")) }
            shown += take.count
        }
        let rest = groups.reduce(0) { $0 + $1.count } - shown
        let text = out.joined(separator: "; ")
        return rest > 0 ? "\(text) and \(rest) more" : text
    }

    /// "split" or "merge"
    private func askTouchingAlert(_ job: Job) -> String {
        let groups = Self.shortNameList(job.touching)
        let separate = splitAvailable ? "one STEP file each" : "separate solids in one STEP file"
        let a = NSAlert()
        a.messageText = "Parts that touch"
        var text = "In “\(job.fileName)”, these parts touch each other: \(groups).\n\n"
        text += "Keep them as separate parts (\(separate)), or merge them into one solid?\n\n"
        text += "You can change this later in the Mesh view."
        a.informativeText = text
        // the first button is the default (Return)
        a.addButton(withTitle: "Split to Parts")
        a.addButton(withTitle: "Merge Into One")
        return a.runModal() == .alertSecondButtonReturn ? "merge" : "split"
    }

    /// Keeps parts that touch each other separate ("split") or merges them
    /// into one solid ("merge", the file is read again). A finished file
    /// goes back to Ready.
    func setTouchingChoice(_ job: Job, _ choice: String, convert: Bool = false) {
        guard choice == "split" || choice == "merge", !job.status.isBusy, job.status != .queued else { return }
        let before = job.touchingChoice
        if before != nil && before != choice && job.needsExport && !confirmDiscard(count: 1, action: "Change") { return }
        job.touchingChoice = choice
        if choice == "split" {
            if before == "merge" {
                reread(job, convert: convert)
                return
            }
            if splitAvailable && job.partList.count > 1 { job.split = true }
            job.meshCheck?.keptPartsSeparate()
            if convert { enqueue(job) }
            return
        }
        if before != "merge" { reread(job, convert: convert) }
    }

    /// Reads the file again with the current choices (results are dropped).
    private func reread(_ job: Job, convert: Bool = false) {
        Self.stopJudging(job)
        discardPreviews(job.clearResults())
        // the old previews of the file and its parts (and their folder)
        var old: [URL?] = [job.inputPreview] + job.partList.map { $0.inputPreview }
        let partsPrefix = "\(job.id.uuidString)-parts-"
        for p in job.partList {
            if let dir = p.inputPreview?.deletingLastPathComponent(), dir.lastPathComponent.hasPrefix(partsPrefix),
               !old.contains(dir) {
                old.append(dir)
            }
        }
        discardPreviews(old)
        job.inputPreview = nil
        job.partList = []
        job.selectedPart = 0
        job.error = nil
        job.errorReason = nil
        job.errorDetails = nil
        job.stage = ""
        job.reinspecting = true
        job.convertAfterRead = convert
        job.status = .inspecting
        inspect(job)
    }

    /// Remove debris or the 3MF layout changed: files that
    /// aren't converted yet are checked again, so the Mesh view shows what
    /// will happen.
    func recheck() {
        for j in jobs where j.readable && j.status == .ready && j.task == nil { reread(j) }
    }

    /// Checks and fixes the mesh the same way the conversion does and saves
    /// the fixed copy (.stl or .3mf). completion(error message or nil) is
    /// called on the main thread.
    func saveFixedMesh(_ job: Job, to dest: URL, completion: @escaping (String?) -> Void) {
        let s = settings
        var args = ["fix", job.url.path, "-o", dest.path, "--json",
                    "--repair", engineRepair,
                    "--layout", s.plateLayout.rawValue,
                    "--unit", fileUnit(job).rawValue]
        if !s.removeDebris { args.append("--keep-debris") }
        if job.mergeOverlaps { args.append("--merge-overlaps") }
        if !job.touching.isEmpty { args += ["--touching-parts", job.touchingChoice ?? "split"] }
        guard let t = EngineTask(arguments: args) else {
            completion(AppModel.engineMissingMessage)
            return
        }
        var failure: String?
        var gotResult = false
        t.onEvent = { ev in
            switch ev["event"] as? String {
            case "error": failure = AppModel.friendly(ev["message"] as? String)
            case "result": gotResult = true
            default: break
            }
        }
        t.onExit = { [weak self] status, _ in
            self?.fixTasks.removeAll { $0 === t }
            if t.cancelled { return }  // the app is quitting
            if status == 0 && gotResult {
                completion(nil)
            } else {
                completion(failure ?? AppModel.crashMessage(status: status, signaled: t.signaled))
            }
        }
        fixTasks.append(t)
        do { try t.start() } catch {
            fixTasks.removeAll { $0 === t }
            completion("The converter couldn't start (\(error.localizedDescription)). Try reinstalling Mesh Mix-S2C.")
        }
    }

    /// Stops every engine: conversions, files being read and fixed meshes
    /// being saved (the app is quitting).
    func shutdown() {
        for j in jobs {
            j.task?.cancel()
            j.hintTask?.cancel()
        }
        for t in fixTasks { t.cancel() }
    }

    /// Asks where to save the checked and fixed copy of the mesh, then saves
    /// it (.stl, or .3mf with one object per part).
    func askToSaveFixedMesh(_ job: Job) {
        guard !job.savingFixedMesh else { return }
        let multi = job.partList.count > 1
        let ext = multi ? "3mf" : "stl"
        let p = NSSavePanel()
        p.message = "Save the fixed mesh"
        // (a 3MF states the unit of its numbers: the engine writes in the one it is given, see saveFixedMesh)
        let kinds: [String] = multi ? ["3mf", "stl"] : ["stl", "3mf"]
        p.allowedContentTypes = kinds.compactMap { UTType(filenameExtension: $0) }
        p.directoryURL = job.url.deletingLastPathComponent()
        p.nameFieldStringValue = "\(job.name) (fixed).\(ext)"
        p.canCreateDirectories = true
        guard p.runModal() == .OK, let chosen = p.url else { return }
        let dest = kinds.contains(chosen.pathExtension.lowercased()) ? chosen : chosen.appendingPathExtension(ext)
        job.savingFixedMesh = true
        saveFixedMesh(job, to: dest) { [weak job] err in
            job?.savingFixedMesh = false
            if let err {
                let a = NSAlert()
                a.messageText = "The fixed mesh couldn't be saved"
                a.informativeText = err
                a.addButton(withTitle: "OK")
                a.runModal()
            } else {
                job?.savedFixedMesh = dest
            }
        }
    }

    // MARK: conversion queue

    func convertAll() {
        for j in jobs where j.canConvert { enqueue(j) }
    }

    func enqueue(_ job: Job) {
        guard !job.status.isBusy, job.status != .queued, job.readable else { return }
        if job.status != .done { discardPreviews(job.clearResults()) }
        job.status = .queued
        job.progress = 0
        job.stage = "Waiting"
        job.error = nil
        job.errorReason = nil
        job.errorDetails = nil
        job.warnings = []
        job.log = []
        pump()
    }

    func reconvert(_ job: Job) {
        guard !job.status.isBusy, job.status != .queued else { return }
        if job.needsExport && !confirmDiscard(count: 1, action: "Convert") { return }
        discardPreviews(job.clearResults())
        enqueue(job)
    }

    /// Turns "Split to parts" on or off for one file. A finished file goes
    /// back to Ready, so it can be converted the new way.
    func setSplit(_ job: Job, _ on: Bool) {
        guard job.canSplit, job.split != on, !job.status.isBusy, job.status != .queued, !on || splitAvailable else { return }
        if job.needsExport && !confirmDiscard(count: 1, action: "Change") { return }
        job.split = on
        job.splitChoice = on
        job.selectedPart = 0
        if job.status == .done {
            discardPreviews(job.clearResults())
            job.status = .ready
            job.stage = ""
        }
    }

    /// Splitting only makes sense for "one of each part" (a whole build
    /// plate is kept together).
    var splitAvailable: Bool { settings.plateLayout == .parts }

    /// The Settings default changed: files that aren't converted yet follow it, also those with a choice of their own (as with
    /// Units: the later word counts).
    func applySplitDefault() {
        for j in jobs where j.status != .done { j.splitChoice = nil }
        for j in jobs where j.canSplit && [.ready, .failed, .cancelled].contains(j.status) {
            j.split = settings.splitParts && splitAvailable
            j.selectedPart = 0
        }
    }

    /// "Files at once" was changed: more of the waiting files may start now (fewer: the running ones go on).
    func startWaiting() { pump() }

    private func pump() {
        let limit = max(1, settings.parallelJobs)
        while runningCount < limit, let next = jobs.first(where: { $0.status == .queued }) {
            start(next)
        }
    }

    func outputDirectory(for job: Job) -> URL {
        let source = job.url.deletingLastPathComponent()
        switch settings.outputMode {
        case .sameFolder:
            return source
        case .subfolder:
            let name = settings.subfolderName.trimmingCharacters(in: .whitespacesAndNewlines)
            return source.appendingPathComponent(name.isEmpty ? "STEP Files" : name, isDirectory: true)
        case .custom:
            return settings.outputFolder.isEmpty ? source : URL(fileURLWithPath: settings.outputFolder, isDirectory: true)
        }
    }

    /// File name (without .step) a job's STEP file gets when exported.
    func defaultExportName(for job: Job, part: Int?) -> String {
        if let p = part, job.partList.indices.contains(p) {
            // "Project - Part" for every part of a split 3MF; parts with the same name get a number
            let base = "\(job.name) - \(Self.safeFileName(job.partList[p].name))"
            let same = job.partList.prefix(p).filter { Self.safeFileName($0.name).lowercased() == Self.safeFileName(job.partList[p].name).lowercased() }.count
            return same > 0 ? "\(base) \(same + 1)" : base
        }
        // a project file and a mesh with the same name (Part.3mf / Part.stl)
        // must not overwrite each other
        let ext = job.url.pathExtension.lowercased()
        let sameNameSibling = jobs.contains { $0.id != job.id && $0.name == job.name && $0.url.deletingLastPathComponent() == job.url.deletingLastPathComponent() }
        return (sameNameSibling && ext != "stl") ? "\(job.name) (\(ext.uppercased()))" : job.name
    }

    /// A typed file name without the ending the app adds itself ("Bracket.step" was saved as "Bracket.step.step").
    static func withoutStep(_ name: String) -> String {
        name.replacingOccurrences(of: #"\.(step|stp)\s*$"#, with: "", options: [.regularExpression, .caseInsensitive])
    }

    static func safeFileName(_ s: String) -> String {
        let bad = CharacterSet(charactersIn: "/\\:*?\"<>|").union(.controlCharacters)
        let cleaned = s.unicodeScalars.map { bad.contains($0) ? "-" : String($0) }.joined()
            .trimmingCharacters(in: CharacterSet.whitespaces.union(CharacterSet(charactersIn: ".")))
        return cleaned.isEmpty ? "Part" : String(cleaned.prefix(100))
    }

    private func start(_ job: Job) {
        let s = settings
        let stamp = nextStamp()
        // the settings this run uses (for reports)
        let preset = job.preset(s)
        job.runSettings = RunSettings(s, triangles: job.triangles, unit: fileUnit(job), preset: preset)
        // The STEP files go into the app's temporary folder first; nothing is
        // saved next to the originals until the user exports.
        let resultDir = previewDir.appendingPathComponent("results/\(job.id.uuidString)-\(stamp)", isDirectory: true)
        try? FileManager.default.createDirectory(at: resultDir, withIntermediateDirectories: true)
        var partOuts: [URL] = []
        if job.isSplit {
            partOuts = job.partList.indices.map { resultDir.appendingPathComponent("part\($0).step") }
        }
        let out = partOuts.first ?? resultDir.appendingPathComponent("result.step")
        let prev = previewDir.appendingPathComponent("\(job.id.uuidString)-out-\(stamp).mmmp")
        let partPreviews = job.isSplit
            ? job.partList.map { previewDir.appendingPathComponent("\(job.id.uuidString)-part\($0.index)-out-\(stamp).mmmp") }
            : []
        var args = ["convert", job.url.path, "-o", out.path, "--json",
                    "--preset", preset.rawValue,
                    "--repair", engineRepair,
                    "--unit", fileUnit(job).rawValue,
                    "--quality", String(format: "%.3f", s.quality(for: job.triangles, preset: preset)),
                    "--layout", s.plateLayout.rawValue,
                    "--preview", prev.path]
        if job.isSplit {
            args.append("--split")
            for u in partOuts { args += ["--part-output", u.path] }
            for u in partPreviews { args += ["--part-preview", u.path] }
        }
        if !s.removeDebris { args.append("--keep-debris") }
        if s.useCustomTolerance && s.customTolerance > 0 {
            // (typed in the Units setting's unit; the engine reads it in the file's own: 0.05 mm was 1.27 mm for a file
            // answered "inches")
            let typed = Self.millimeters[s.unit] ?? 1, own = Self.millimeters[fileUnit(job)] ?? 1
            args += ["--tolerance", String(s.customTolerance * typed / own)]
        }
        if s.maxFaces > 0 { args += ["--max-faces", String(s.maxFaces)] }
        if job.mergeOverlaps { args.append("--merge-overlaps") }
        if !job.touching.isEmpty { args += ["--touching-parts", job.touchingChoice ?? "split"] }
        guard let t = EngineTask(arguments: args) else {
            job.status = .failed
            job.error = AppModel.engineMissingMessage
            return
        }
        job.status = .converting
        job.stage = "Starting"
        job.progress = 0.01
        job.startedAt = Date()
        job.task = t
        var gotResult = false
        t.onEvent = { [weak self, weak job] ev in
            guard let job else { return }
            switch ev["event"] as? String {
            case "stage":
                // (a name of ours, no user's word)
                job.stage = (ev["stage"] as? String ?? "").replacingOccurrences(of: " (stl2curves)", with: "")
                if let p = ev["progress"] as? Double { job.progress = max(job.progress, p) }
            case "progress":
                if let p = ev["progress"] as? Double { job.progress = max(job.progress, p) }
            case "log":
                if let m = ev["message"] as? String { job.log.append(LogLine(text: m, own: (ev["own"] as? Bool) == true)) }
            case "warning":
                if let m = ev["message"] as? String, let said = self?.inTheAppsWords(job, m, preset: preset) {
                    job.warnings.append(said)
                }
            case "error":
                AppModel.takeError(job, ev)
            case "part":
                // one part of a split 3MF is finished: show it right away
                if let p = ev["part"] as? Int, let i = job.partList.firstIndex(where: { $0.index == p }) {
                    job.partList[i].result = ConversionResult(event: ev)
                    if let o = ev["output"] as? String { job.partList[i].outputURL = URL(fileURLWithPath: o) }
                    if let pv = ev["preview"] as? String, FileManager.default.fileExists(atPath: pv) {
                        job.partList[i].outputPreview = URL(fileURLWithPath: pv)
                    }
                }
            case "result":
                gotResult = true
                job.result = ConversionResult(event: ev)
                job.usedPreset = Preset(rawValue: ev["preset"] as? String ?? "")
                if let mc = MeshCheck(event: ev["mesh_check"]) {
                    job.meshCheck = mc.afterConverting(before: job.meshCheck, unit: job.resultUnit(s))
                }
            default: break
            }
        }
        t.onExit = { [weak self, weak job] status, stderr in
            guard let self else { return }
            guard let job, self.jobs.contains(where: { $0 === job }) else {
                // removed while converting: nothing will show these files
                // and the valid second versions' previews, if any (pipeline.alternative_version)
                let extra = ([prev] + partPreviews).map { $0.deletingPathExtension().appendingPathExtension("valid.mmmp") }
                self.discardPreviews([resultDir, prev] + partPreviews + extra)
                self.pump()
                return
            }
            job.task = nil
            if t.cancelled {
                job.status = .cancelled
                job.stage = "Stopped"
                if job.startAgain {
                    // (stopped to be converted with another preset)
                    job.startAgain = false
                    self.enqueue(job)
                }
            } else if status == 0 && gotResult {
                job.status = .done
                job.progress = 1
                job.stage = "Done"
                job.outputURL = out
                if FileManager.default.fileExists(atPath: prev.path) { job.outputPreview = prev }
            } else {
                job.status = .failed
                if job.error == nil {
                    job.error = AppModel.crashMessage(status: status, signaled: t.signaled)
                    let lastLine = stderr.split(separator: "\n").last.map(String.init) ?? ""
                    if !lastLine.isEmpty { job.log.append(LogLine(text: "Converter output: \(lastLine)", own: false)) }
                }
            }
            self.pump()
            if self.runningCount == 0 && !self.jobs.contains(where: { $0.status == .queued }) {
                NSApp.requestUserAttention(.informationalRequest)
            }
        }
        do { try t.start() } catch {
            job.status = .failed
            job.error = "The converter couldn't start (\(error.localizedDescription)). Try reinstalling Mesh Mix-S2C."
            pump()
        }
    }

    static let engineMissingMessage = "Part of the app is missing (the converter). Please reinstall Mesh Mix-S2C."

    /// What to tell the user when the converter ends without a result.
    static func crashMessage(status: Int32, signaled: Bool) -> String {
        if signaled {
            switch status {
            case SIGKILL:
                return "macOS stopped the conversion, most likely because the Mac ran low on memory. Convert one file at a time (Advanced → Files at once), or with Smooth move the detail slider toward Faster."
            case SIGSEGV, SIGBUS, SIGILL, SIGABRT, SIGFPE:
                return "The converter crashed on this file. Try the other preset."
            default:
                return "The conversion was stopped unexpectedly (signal \(status))."
            }
        }
        if status == 0 { return "The converter finished without saving a STEP file. Convert the file again." }
        return "The converter stopped unexpectedly (code \(status)). Convert the file again; if it keeps failing, try the other preset."
    }

    /// The engine's error event: what went wrong, why, and the details.
    static func takeError(_ job: Job, _ ev: [String: Any]) {
        // (the engine saves into the app's own folder; the user picks one only when exporting)
        let said = friendly(ev["message"] as? String)
        job.error = said?.replacingOccurrences(of: " Choose another output folder in Save STEP files to.", with: "")
        job.errorReason = ev["reason"] as? String
        job.errorDetails = ev["details"] as? String
    }

    /// Strip Python exception class prefixes ("MeshError: ...").
    static func friendly(_ msg: String?) -> String? {
        guard var m = msg?.trimmingCharacters(in: .whitespacesAndNewlines), !m.isEmpty else { return msg }
        if let r = m.range(of: #"^[A-Za-z_][A-Za-z0-9_]*(Error|Exception): "#, options: .regularExpression) {
            m.removeSubrange(r)
        }
        return m
    }

    func cancel(_ job: Job) {
        if job.status == .queued {
            job.status = .cancelled
            job.stage = "Stopped"
            return
        }
        job.task?.cancel()
    }

    func cancelAll() {
        for j in jobs where j.status == .queued || j.status == .converting { cancel(j) }
    }

    /// Taking a file off the list while it converts: the Delete key did it at once, however long the file had worked.
    private func confirmStop(_ job: Job) -> Bool {
        if SelfTest.isActive { return true }
        let a = NSAlert()
        a.messageText = "This file is still being converted"
        a.informativeText = "If you remove “\(job.fileName)”, its conversion stops and you would have to start it again."
        a.addButton(withTitle: "Keep Converting")
        a.addButton(withTitle: "Stop and Remove")
        return a.runModal() == .alertSecondButtonReturn
    }

    /// Quitting the app or installing an update ends what is being converted and deletes what isn't exported: asks, when there
    /// is any. `doing` begins the question ("Quit"), `stay` and `go` are its buttons.
    func confirmLeaving(_ doing: String, stay: String, go: String) -> Bool {
        let n = unexportedJobs.count
        let busy = jobs.filter { $0.status == .converting || $0.status == .queued }.count
        if SelfTest.isActive || (n == 0 && busy == 0) { return true }
        let a = NSAlert()
        var lost: [String] = []
        if n > 0 { a.messageText = n == 1 ? "\(doing) without exporting?" : "\(doing) without exporting \(n) files?" }
        if busy > 0 {
            a.messageText = busy == 1 ? "\(doing) while a file is still converting?" : "\(doing) while \(busy) files are still converting?"
            lost.append(busy == 1 ? "The conversion stops, and nothing of it is kept." : "The conversions stop, and nothing of them is kept.")
        }
        if n == 1 {
            lost.append("A converted file hasn't been exported yet and would be deleted: you'd have to convert it again.")
        } else if n > 1 {
            lost.append("\(n) converted files haven't been exported yet and would be deleted: you'd have to convert them again.")
        }
        a.informativeText = lost.joined(separator: " ")
        a.addButton(withTitle: stay)
        a.addButton(withTitle: go)
        return a.runModal() == .alertSecondButtonReturn
    }

    func remove(_ job: Job) {
        if job.status == .converting && !confirmStop(job) { return }
        // (asked also about a file that got finished while the question above was open)
        if job.needsExport && !confirmDiscard(count: 1, action: "Remove") { return }
        job.task?.cancel()
        Self.stopJudging(job)
        jobWatchers[job.id] = nil
        jobs.removeAll { $0.id == job.id }
        if selection == job.id { selection = jobs.first?.id }
        discardPreviews(Self.previewFiles(of: job))
    }

    private static func previewFiles(of job: Job) -> [URL?] {
        [job.inputPreview, job.outputPreview, job.outputURL] + (job.result?.extraFiles ?? [])
            + job.partList.flatMap { [$0.inputPreview, $0.outputPreview, $0.outputURL] + ($0.result?.extraFiles ?? []) }
    }

    func clearFinished() {
        let done = jobs.filter { $0.status == .done }
        let unexported = done.filter { $0.needsExport }.count
        if unexported > 0 && !confirmDiscard(count: unexported, action: "Remove") { return }
        for j in done {
            jobWatchers[j.id] = nil
            Self.stopJudging(j)     // (off the list, nothing else would end it)
        }
        // only the files asked about (others may have finished while asking)
        jobs.removeAll { j in done.contains { $0 === j } }
        if selectedJob == nil { selection = jobs.first?.id }
        discardPreviews(done.flatMap { Self.previewFiles(of: $0) })
    }

    /// Asks before throwing away converted files that weren't exported.
    func confirmDiscard(count: Int, action: String) -> Bool {
        if SelfTest.isActive { return true }
        let a = NSAlert()
        a.messageText = count == 1 ? "This file hasn't been exported yet" : "\(count) files haven't been exported yet"
        a.informativeText = "If you continue, the converted STEP \(count == 1 ? "file is" : "files are") deleted and you would have to convert again."
        a.addButton(withTitle: "Cancel")
        a.addButton(withTitle: "\(action) Anyway")
        return a.runModal() == .alertSecondButtonReturn
    }

    /// Those of a file's exported STEP files that still exist. When none does, the user is told, and the file counts as not
    /// exported again (its result is still here).
    private func stillThere(_ job: Job, _ files: [URL]) -> [URL] {
        let there = files.filter { FileManager.default.fileExists(atPath: $0.path) }
        guard there.isEmpty, let first = files.first else { return there }
        for i in job.partList.indices {
            if let u = job.partList[i].exportedURL, files.contains(u) { job.partList[i].exportedURL = nil }
        }
        if let u = job.exportedURL, files.contains(u) { job.exportedURL = nil }
        objectWillChange.send()
        let one = files.count == 1
        let folder = first.deletingLastPathComponent().lastPathComponent
        let a = NSAlert()
        a.messageText = one ? "“\(first.lastPathComponent)” isn't in “\(folder)” any more" : "The \(files.count) exported files can't be found any more"
        a.informativeText = one
            ? "It was moved, renamed or deleted, or the drive isn't connected.\n\nThe converted file is still in the app, so you can export it again."
            : "They were moved, renamed or deleted, or the drive isn't connected.\n\nThe converted files are still in the app, so you can export them again."
        a.addButton(withTitle: "OK")
        a.runModal()
        return []
    }

    func reveal(_ job: Job) {
        let files = stillThere(job, job.exportedFiles)
        if !files.isEmpty { NSWorkspace.shared.activateFileViewerSelecting(files) }
    }

    /// Shows one part's exported STEP file (or the file's only STEP).
    func revealCurrent(_ job: Job) {
        if let u = job.isSplit ? job.currentPart?.exportedURL : job.exportedURL {
            if !stillThere(job, [u]).isEmpty { NSWorkspace.shared.activateFileViewerSelecting([u]) }
        } else {
            reveal(job)
        }
    }

    func openOutput(_ job: Job) {
        if let u = (job.isSplit ? job.currentPart?.exportedURL : job.exportedURL) ?? job.exportedFiles.first {
            if !stillThere(job, [u]).isEmpty { NSWorkspace.shared.open(u) }
        }
    }

    // MARK: export

    /// Converted files that can be exported, and those that haven't been yet.
    var exportableJobs: [Job] { jobs.filter { $0.status == .done && !$0.resultFiles.isEmpty } }
    var unexportedJobs: [Job] { exportableJobs.filter { !$0.isExported } }

    /// Opens the export window for these files.
    func requestExport(_ list: [Job]) {
        let js = list.filter { $0.status == .done && !$0.resultFiles.isEmpty }
        guard !js.isEmpty else { return }
        exportRequest = ExportRequest(jobs: js)
    }

    func exportItems(for list: [Job]) -> [ExportItem] {
        list.flatMap { job in
            job.resultFiles.map { ExportItem(job: job, part: $0.part, source: $0.source, name: defaultExportName(for: job, part: $0.part)) }
        }
    }

    func exportURL(for item: ExportItem) -> URL {
        outputDirectory(for: item.job).appendingPathComponent(Self.safeFileName(Self.withoutStep(item.name)) + ".step")
    }

    /// Copies the converted files to their destinations. Runs the file work
    /// in the background (macOS may ask for permission first) and reports
    /// the files that couldn't be saved.
    func export(_ items: [ExportItem], completion: @escaping ([ExportFailure]) -> Void) {
        let plan = items.map { ($0, exportURL(for: $0)) }
        let reveal = settings.revealWhenDone && !SelfTest.isActive
        DispatchQueue.global(qos: .userInitiated).async {
            var done: [(ExportItem, URL)] = []
            var failures: [ExportFailure] = []
            for (item, dest) in plan {
                do {
                    try Self.copyResult(item.source, to: dest)
                    done.append((item, dest))
                } catch {
                    failures.append(ExportFailure(item: item, destination: dest, error: error))
                }
            }
            DispatchQueue.main.async {
                for (item, dest) in done {
                    if let p = item.part, item.job.partList.indices.contains(p) {
                        item.job.partList[p].exportedURL = dest
                    } else {
                        item.job.exportedURL = dest
                    }
                    item.job.objectWillChange.send()
                }
                if reveal && !done.isEmpty { NSWorkspace.shared.activateFileViewerSelecting(done.map { $0.1 }) }
                completion(failures)
            }
        }
    }

    /// Writes a hidden temporary copy next to the destination, then renames
    /// it into place, so a half-written STEP file never appears.
    private static func copyResult(_ source: URL, to dest: URL) throws {
        let fm = FileManager.default
        let dir = dest.deletingLastPathComponent()
        try fm.createDirectory(at: dir, withIntermediateDirectories: true)
        let tmp = dir.appendingPathComponent(".\(dest.lastPathComponent).\(UUID().uuidString.prefix(8)).tmp")
        do {
            try fm.copyItem(at: source, to: tmp)
            if rename(tmp.path, dest.path) != 0 {
                throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno))
            }
        } catch {
            try? fm.removeItem(at: tmp)
            throw error
        }
    }
}

/// The export window's list of files.
struct ExportRequest: Identifiable {
    let id = UUID()
    let jobs: [Job]
}

/// One STEP file to export.
struct ExportItem: Identifiable {
    let id = UUID()
    let job: Job
    /// part index of a split 3MF
    let part: Int?
    let source: URL
    /// file name without .step
    var name: String
}

/// A file that couldn't be exported, with a message in plain words.
struct ExportFailure {
    let item: ExportItem
    let destination: URL
    let error: Error

    private var posixCode: Int? {
        let ns = error as NSError
        if ns.domain == NSPOSIXErrorDomain { return ns.code }
        if let u = ns.userInfo[NSUnderlyingErrorKey] as? NSError, u.domain == NSPOSIXErrorDomain { return u.code }
        return nil
    }

    /// macOS refused access to the folder (privacy settings or file permissions).
    var isPermission: Bool {
        let ns = error as NSError
        if ns.domain == NSCocoaErrorDomain && [NSFileWriteNoPermissionError, NSFileReadNoPermissionError].contains(ns.code) { return true }
        return posixCode == Int(EPERM) || posixCode == Int(EACCES)
    }

    var folderName: String { destination.deletingLastPathComponent().lastPathComponent }

    var message: String {
        let ns = error as NSError
        let file = destination.lastPathComponent
        if isPermission {
            return "macOS didn't allow saving into the folder “\(folderName)”."
        }
        if ns.code == NSFileWriteOutOfSpaceError || posixCode == Int(ENOSPC) {
            return "The disk is full, so “\(file)” couldn't be saved. Free up some space and export again."
        }
        if ns.code == NSFileWriteVolumeReadOnlyError || posixCode == Int(EROFS) {
            return "The folder “\(folderName)” is on a disk that can't be written to. Choose another folder."
        }
        return "“\(file)” couldn't be saved (\(ns.localizedDescription))."
    }
}
