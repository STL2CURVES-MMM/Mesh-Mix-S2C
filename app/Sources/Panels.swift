import SwiftUI

// MARK: - Preview panel

struct PreviewPanel: View {
    @EnvironmentObject var model: AppModel
    @EnvironmentObject var settings: Settings

    var body: some View {
        if let job = model.selectedJob {
            JobPreview(job: job)
                .id(job.id)
        } else {
            EmptyPreview()
        }
    }
}

/// The start screen: one thing to press.
struct EmptyPreview: View {
    @EnvironmentObject var settings: Settings
    @EnvironmentObject var model: AppModel
    var body: some View {
        ZStack {
            LinearGradient(colors: [Color(nsColor: Theme.viewportTop), Color(nsColor: Theme.viewportBottom)],
                           startPoint: .top, endPoint: .bottom)
            GridPattern().stroke(Theme.ink(0.035), lineWidth: 1)
            VStack(spacing: Theme.gap) {
                ZStack {
                    Circle().fill(settings.accent.color.opacity(0.10)).frame(width: 110, height: 110)
                    Circle().strokeBorder(settings.accent.color.opacity(0.35), lineWidth: 1).frame(width: 110, height: 110)
                    Image(systemName: "cube.transparent")
                        .font(.system(size: 44, weight: .ultraLight))
                        .foregroundStyle(settings.accent.color)
                }
                Text("Convert 3D-print meshes into editable STEP files")
                    .multilineTextAlignment(.center)
                    .font(.system(size: 20, weight: .bold))
                    .padding(.top, Theme.gap)
                Text("Drop STL, 3MF, OBJ or PLY files, or a whole folder, anywhere in this window.")
                    .multilineTextAlignment(.center)
                    .font(.system(size: 13))
                    .foregroundStyle(Theme.textDim)
                Button { model.openPanel() } label: {
                    Label("Add Files…", systemImage: "plus").padding(.horizontal, 4)
                }
                .buttonStyle(AccentButtonStyle(accent: settings.accent.color))
                .fixedSize()
                .padding(.top, Theme.pad)
            }
            .padding(Theme.edge)
        }
    }
}

struct GridPattern: Shape {
    func path(in rect: CGRect) -> Path {
        var p = Path()
        let step: CGFloat = 32
        var x: CGFloat = 0
        while x < rect.width { p.move(to: CGPoint(x: x, y: 0)); p.addLine(to: CGPoint(x: x, y: rect.height)); x += step }
        var y: CGFloat = 0
        while y < rect.height { p.move(to: CGPoint(x: 0, y: y)); p.addLine(to: CGPoint(x: rect.width, y: y)); y += step }
        return p
    }
}

enum PreviewMode: String, CaseIterable, Identifiable {
    case mesh = "Mesh"
    case result = "STEP"
    var id: String { rawValue }
}

struct JobPreview: View {
    @EnvironmentObject var model: AppModel
    @EnvironmentObject var settings: Settings
    @ObservedObject var job: Job
    @LocalState private var mode: PreviewMode = .mesh
    @LocalState private var showEdges = true
    @LocalState private var resetToken = 0
    @LocalState private var inMesh: PreviewMesh?
    @LocalState private var outMesh: PreviewMesh?
    @LocalState private var meshCache: [String: PreviewMesh] = [:]
    @LocalState private var showLog = false

    /// The selected tab's part when a 3MF is split into parts.
    private var part: JobPart? { job.currentPart }
    private var inURL: URL? { part?.inputPreview ?? job.inputPreview }
    private var outURL: URL? {
        let url = job.isSplit ? part?.outputPreview : job.outputPreview
        return baseResult.map { $0.chosenPreview(url) } ?? url
    }
    /// The result as the engine saved it (with any alternative)
    private var baseResult: ConversionResult? { job.isSplit ? part?.result : job.result }
    /// The version the user picked
    private var shownResult: ConversionResult? { baseResult?.chosen }
    private var previewKey: String { "\(inURL?.path ?? "")|\(outURL?.path ?? "")" }

    var body: some View {
        ZStack(alignment: .top) {
            Viewport(mesh: mode == .result ? outMesh : inMesh,
                     coloring: mode == .result ? settings.coloring : .one,
                     showEdges: mode == .result && showEdges,
                     tint: mode == .result ? NSColor(white: 0.78, alpha: 1) : NSColor(red: 0.62, green: 0.66, blue: 0.72, alpha: 1),
                     resetToken: resetToken,
                     reverseZoom: settings.reverseZoom,
                     meshID: "\(mode.rawValue)-\(mode == .result ? outURL?.path ?? "" : inURL?.path ?? "")")
            VStack(alignment: .leading, spacing: 0) {
                topBar
                // (a preview made by an older engine doesn't name the kinds: no legend, and the view stays one color)
                if mode == .result, settings.coloring == .byKind, let rows = outMesh?.legend, !rows.isEmpty {
                    KindLegend(rows: rows).padding(.leading, Theme.edge)
                }
            }
            VStack {
                Spacer()
                bottomBar
            }
            if (mode == .mesh && inMesh == nil) || (mode == .result && outMesh == nil) {
                placeholder
            }
        }
        .onAppear {
            if job.status == .done { mode = .result }
            loadMeshes()
        }
        .onChange(of: previewKey) { _, _ in loadMeshes() }
        .onChange(of: job.status) { _, new in
            if new == .done { mode = .result }
        }
        .onChange(of: part?.outputPreview) { _, new in
            // a part finished while the rest of the file is still converting
            if new != nil && job.status == .converting { mode = .result }
        }
    }

    private func loadMeshes() {
        let a = inURL
        let b = outURL
        let cached = meshCache
        DispatchQueue.global(qos: .userInitiated).async {
            let ma = a.flatMap { cached[$0.path] ?? PreviewMesh.load($0) }
            let mb = b.flatMap { cached[$0.path] ?? PreviewMesh.load($0) }
            DispatchQueue.main.async {
                guard a == inURL, b == outURL else { return }  // another tab was picked meanwhile
                inMesh = ma
                outMesh = mb
                if meshCache.count > 8 { meshCache.removeAll() }
                if let a, let ma { meshCache[a.path] = ma }
                if let b, let mb { meshCache[b.path] = mb }
            }
        }
    }

    @ViewBuilder var placeholder: some View {
        VStack(spacing: 10) {
            Spacer()
            if mode == .result {
                if job.status == .converting || job.status == .queued {
                    ProgressView().controlSize(.large).tint(settings.accent.color)
                    Text(job.stage.isEmpty ? "Waiting…" : job.stage).foregroundStyle(Theme.textDim).font(.system(size: 12))
                        .multilineTextAlignment(.center).frame(maxWidth: 380)
                } else if job.status == .failed {
                    Image(systemName: "xmark.octagon").font(.system(size: 30, weight: .light)).foregroundStyle(Theme.bad)
                    // the details are in the card below
                    Text(job.readable ? "Conversion failed" : (job.error ?? "Conversion failed"))
                        .foregroundStyle(Theme.textDim).font(.system(size: 12))
                        .multilineTextAlignment(.center).frame(maxWidth: 380)
                } else if job.status == .done && job.isSplit {
                    Image(systemName: "exclamationmark.triangle").font(.system(size: 30, weight: .light)).foregroundStyle(Theme.warn)
                    Text("This part couldn't be converted").foregroundStyle(Theme.textDim).font(.system(size: 12))
                } else {
                    Image(systemName: "cube.transparent").font(.system(size: 30, weight: .ultraLight)).foregroundStyle(Theme.textFaint)
                    Text("Convert to see the STEP result").foregroundStyle(Theme.textDim).font(.system(size: 12))
                }
            } else if job.status == .inspecting {
                ProgressView().tint(settings.accent.color)
                Text("Checking the mesh").foregroundStyle(Theme.text).font(.system(size: 13, weight: .semibold))
                Text(job.stage.isEmpty ? "Reading the file…" : job.stage + "…")
                    .foregroundStyle(Theme.textDim).font(.system(size: 12))
                    .multilineTextAlignment(.center).frame(maxWidth: 380)
            } else if !job.readable {
                Image(systemName: "exclamationmark.triangle").font(.system(size: 30, weight: .light)).foregroundStyle(Theme.bad)
                Text("This file can't be read").foregroundStyle(Theme.text).font(.system(size: 13, weight: .semibold))
                if let e = job.error {
                    Text(e).foregroundStyle(Theme.textDim).font(.system(size: 12))
                        .multilineTextAlignment(.center).frame(maxWidth: 380)
                }
            }
            Spacer()
        }
        .allowsHitTesting(false)
    }

    /// Two rows so it fits any window width: the tabs with the view controls,
    /// then where the file lives, its check result and "Split to parts".
    var topBar: some View {
        VStack(alignment: .leading, spacing: Theme.gap) {
            HStack(spacing: Theme.gap) {
                tabStrip
                    .frame(maxWidth: .infinity, alignment: .leading)
                viewControls
                    .fixedSize()
            }
            HStack(spacing: 8) {
                Text(job.url.path)
                    .font(.system(size: 11)).foregroundStyle(Theme.textFaint).lineLimit(1).truncationMode(.head)
                    .helpIfTruncated(job.url.path)
                    .frame(maxWidth: .infinity, alignment: .leading)
                if mode == .mesh, let mc = job.meshCheck {
                    meshPill(mc)
                }
                if let r = shownResult {
                    checkBadge(r)
                }
                if job.status == .done && !job.resultFiles.isEmpty {
                    if job.isExported {
                        Pill(text: "Exported", color: Theme.textDim, icon: "square.and.arrow.up")
                            .fixedSize()
                            .help("Saved to:\n" + job.exportedFiles.map(\.path).joined(separator: "\n"))
                    } else {
                        Pill(text: "Not exported yet", color: Theme.textDim, icon: "clock")
                            .fixedSize()
                            .help("The STEP \(job.isSplit ? "files are" : "file is") ready. Look it over, then press Export to save it.")
                    }
                }
                if job.canSplit && model.splitAvailable {
                    Toggle(isOn: Binding(get: { job.split }, set: { model.setSplit(job, $0) })) {
                        Label("Split to parts", systemImage: "square.split.2x1")
                            .font(.system(size: 12, weight: .medium))
                    }
                    .toggleStyle(.button)
                    .controlSize(.small)
                    .fixedSize()
                    .disabled(job.status.isBusy || job.status == .queued)
                    .help(job.split
                          ? "Each part of this 3MF becomes its own STEP file. Click to put all parts in one STEP file instead."
                          : "Click to save each part of this 3MF as its own STEP file, like “Split to parts” in the slicer.")
                }
            }
        }
        .padding(Theme.edge)
        .frame(maxWidth: .infinity)
        .background(LinearGradient(colors: [Theme.bg.opacity(0.9), Theme.bg.opacity(0)], startPoint: .top, endPoint: .bottom))
    }

    var viewControls: some View {
        HStack(spacing: Theme.gap) {
            Picker("", selection: $mode) {
                ForEach(PreviewMode.allCases) { m in Text(m.rawValue).tag(m) }
            }
            .pickerStyle(.segmented)
            .frame(width: 120)
            .labelsHidden()
            if mode == .result {
                colorsMenu
                Toggle(isOn: $showEdges) { Image(systemName: "cube") }
                    .toggleStyle(.button).help("Show edges")
            }
            Button { resetToken += 1 } label: { Image(systemName: "scope") }
                .buttonStyle(GhostButtonStyle()).help("Reset view")
        }
    }

    /// One named button for the ways to color the faces, lit while a coloring is on.
    var colorsMenu: some View {
        Menu {
            ForEach(FaceColoring.allCases, id: \.self) { c in
                Toggle(isOn: Binding(get: { settings.coloring == c }, set: { _ in settings.coloring = c })) { Text(c.name) }
                    .help(c.tip)
            }
        } label: {
            Label("Colors", systemImage: "paintpalette")
        }
        .menuStyle(.button)
        .menuIndicator(.hidden)
        .buttonStyle(GhostButtonStyle(tint: settings.coloring == .one ? Theme.textDim : settings.accent.color))
        .fixedSize()
        .help("Color the faces by their kind of surface, with a legend, or give every face its own color")
        .accessibilityLabel("Colors of the faces")
    }

    /// One tab per part (each STL in the 3MF and its STEP), or a single tab
    /// for the file itself.
    @ViewBuilder var tabStrip: some View {
        if job.isSplit {
            ScrollViewReader { proxy in
                ScrollView(.horizontal) {
                    HStack(spacing: 4) {
                        ForEach(Array(job.partList.enumerated()), id: \.element.id) { i, p in
                            FileTab(title: p.name,
                                    icon: tabIcon(for: p),
                                    iconColor: tabColor(for: p),
                                    selected: i == job.selectedPart,
                                    maxWidth: 170) {
                                job.selectedPart = i
                            }
                            .id(p.id)
                            .help("\(p.name) · \(p.triangles.formatted()) triangles" + (p.exportedURL.map { " → \($0.lastPathComponent)" } ?? ""))
                        }
                    }
                }
                .scrollIndicators(.never)
                .onAppear { scrollToSelected(proxy) }
                .onChange(of: job.selectedPart) { _, _ in
                    withAnimation(.easeOut(duration: 0.2)) { scrollToSelected(proxy) }
                }
            }
        } else {
            FileTab(title: job.fileName,
                    icon: job.canSplit ? "square.stack.3d.up" : "doc",
                    iconColor: Theme.textDim,
                    selected: true,
                    badge: job.canSplit ? "\(job.partList.count) parts" : nil,
                    alone: true) {}
                .help(job.canSplit ? "This 3MF has \(job.partList.count) parts, saved together in one STEP file." : job.fileName)
        }
    }

    private func scrollToSelected(_ proxy: ScrollViewProxy) {
        if job.partList.indices.contains(job.selectedPart) {
            proxy.scrollTo(job.partList[job.selectedPart].id)
        }
    }

    private func tabIcon(for p: JobPart) -> String {
        if let r = p.result?.chosen { return r.hasIssues ? "exclamationmark.circle.fill" : "checkmark.circle.fill" }
        if job.status == .converting || job.status == .queued { return "clock" }
        return "cube"
    }

    private func tabColor(for p: JobPart) -> Color {
        if let r = p.result?.chosen { return r.hasErrors ? Theme.bad : (r.hasIssues ? Theme.warn : Theme.good) }
        return Theme.textDim
    }

    /// First line of the check tooltip when a repair was tried but problems remain.
    func repairNote(_ r: ConversionResult) -> String {
        r.repaired.isEmpty ? "" : "The app repaired what it could automatically; this is left:\n"
    }

    private var modelUnit: String { job.resultUnit(settings) }

    private func fitLine(_ r: ConversionResult) -> String {
        guard let f = r.fidelity else { return "" }
        return "\nCompared with the mesh: \(f.summary(unit: modelUnit))." + f.trouble
    }

    @ViewBuilder func checkBadge(_ r: ConversionResult) -> some View {
        if r.hasErrors {
            Pill(text: "Problem found", color: Theme.bad, icon: "xmark")
                .fixedSize()
                .help(repairNote(r) + r.checks.map(\.message).joined(separator: "\n") + fitLine(r))
        } else if !r.checks.isEmpty {
            Pill(text: r.checks.count == 1 ? "1 thing to check" : "\(r.checks.count) things to check", color: Theme.warn, icon: "exclamationmark")
                .fixedSize()
                .help(repairNote(r) + r.checks.map(\.message).joined(separator: "\n") + fitLine(r))
        } else if let f = r.fidelity, !f.ok {
            Pill(text: "Doesn't match the mesh everywhere", color: Theme.warn, icon: "exclamationmark")
                .fixedSize()
                // (the engine says why, when it can: the figures alone can look close, as when a repair moved the mesh)
                .help(f.reasons.isEmpty
                      ? "The shape was compared with the mesh: \(f.summary(unit: modelUnit)).\nNo method followed it closely everywhere; this is the closest result. The other preset may do better."
                      : "The shape was compared with the mesh: \(f.summary(unit: modelUnit))." + f.trouble.replacingOccurrences(of: " But ", with: "\nBut ", options: [], range: f.trouble.range(of: " But ")))
        } else if r.faceted {
            Pill(text: "Saved as flat faces", color: settings.accent.color, icon: "info.circle")
                .fixedSize()
                .help(ConversionResult.facetedTip + fitLine(r))
        } else if r.checked && !r.repaired.isEmpty {
            Pill(text: "Repaired automatically", color: Theme.good, icon: "checkmark")
                .fixedSize()
                .help("Reading the STEP file back found small errors, so the app repaired them automatically, the way CAD programs like Fusion do when they import a file. The repaired file was checked again: it is a valid solid with the mesh's volume." + fitLine(r))
        } else if r.checked {
            Pill(text: "File checked", color: Theme.good, icon: "checkmark")
                .fixedSize()
                .help("The STEP file was read back and checked: it is a valid solid with the mesh's volume." + fitLine(r))
        } else if let v = r.valid {
            Pill(text: v ? "Valid solid" : "Has small errors", color: v ? Theme.good : Theme.warn, icon: v ? "checkmark" : "exclamationmark")
                .fixedSize()
        }
    }

    private func meshPillStyle(_ status: String) -> (color: Color, icon: String) {
        switch status {
        case "ok", "fixed": return (Theme.good, "checkmark")
        case "action": return (settings.accent.color, "info.circle")
        case "problems": return (Theme.warn, "exclamationmark")
        default: return (Theme.textDim, "info.circle")
        }
    }

    /// The mesh check result, with what it found in the tooltip.
    func meshPill(_ mc: MeshCheck) -> some View {
        let style = meshPillStyle(mc.status)
        return Pill(text: mc.title, color: style.color, icon: style.icon)
            .fixedSize()
            .help(meshSummary(mc))
    }

    /// Tooltip of the mesh check pill.
    func meshSummary(_ mc: MeshCheck) -> String {
        if mc.issues.isEmpty {
            return "The mesh was checked for holes, flipped or tangled triangles, internal walls, self-crossings and overlapping pieces, and nothing was wrong."
        }
        var lines = mc.issues.map { "• \($0.problemCapitalized): \($0.result)" }
        if let ready = mc.ready {
            lines.append(recheckLine(mc, ready: ready))
        }
        return lines.joined(separator: "\n")
    }

    private func issueIcon(_ status: String) -> String {
        switch status {
        case "fixed": return "checkmark.circle.fill"
        case "not_fixed": return "exclamationmark.triangle.fill"
        default: return "info.circle.fill"
        }
    }

    private func issueColor(_ status: String) -> Color {
        switch status {
        case "fixed": return Theme.good
        case "not_fixed": return Theme.warn
        case "action": return settings.accent.color
        default: return Theme.textDim
        }
    }

    /// What the second check of the fixed mesh found.
    private func recheckLine(_ mc: MeshCheck, ready: Bool) -> String {
        if ready { return "Checked again after fixing: ready to convert." }
        return "Checked again after fixing: " + mc.problems.joined(separator: "; ") + "."
    }

    private var saveFixedTitle: String {
        if job.savingFixedMesh { return "Saving…" }
        return job.savedFixedMesh != nil ? "Saved ✓  Save Again…" : "Save Fixed Mesh…"
    }

    /// "Part: Problem. " and what was done about it, dimmer.
    private func issueText(_ i: MeshIssue) -> Text {
        let lead = (i.part.isEmpty ? "" : "\(i.part): ") + i.problemCapitalized + ". "
        return Text(lead).foregroundColor(Theme.text) + Text(i.result).foregroundColor(Theme.textDim)
    }

    /// What the mesh check found and did about it, with the choice to merge
    /// overlapping pieces and to save the fixed mesh.
    @ViewBuilder var meshCard: some View {
        if mode == .mesh, job.status != .inspecting, let mc = job.meshCheck,
           !mc.issues.isEmpty || !mc.problems.isEmpty || job.mergeError != nil {
            VStack(alignment: .leading, spacing: Theme.gap) {
                VStack(alignment: .leading, spacing: Theme.tight) {
                    ForEach(Array(mc.issues.enumerated()), id: \.offset) { _, issue in
                        HStack(alignment: .top, spacing: Theme.gap) {
                            Image(systemName: issueIcon(issue.status))
                                .font(.system(size: 11))
                                .foregroundStyle(issueColor(issue.status))
                                .padding(.top, 1)
                            issueText(issue)
                                .font(.system(size: 12))
                                .fixedSize(horizontal: false, vertical: true)
                        }
                    }
                    if let e = job.mergeError {
                        Text("Merging the overlapping pieces didn't work: \(e)")
                            .font(.system(size: 12))
                            .foregroundStyle(Theme.warn)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                    if let ready = mc.ready, mc.fixedAnything || !mc.problems.isEmpty {
                        Text(recheckLine(mc, ready: ready))
                            .font(.system(size: 11, weight: .semibold))
                            .foregroundStyle(ready ? Theme.good : Theme.warn)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                }
                if mc.hasOverlaps || mc.fixedAnything || job.mergeOverlaps || !job.touching.isEmpty || model.unitCanChange(job) {
                    HStack(spacing: 8) {
                        Spacer(minLength: 0)
                        if model.unitCanChange(job) {
                            Button { model.askUnitAgain(job) } label: {
                                Label("Change Unit…", systemImage: "ruler").lineLimit(1).fixedSize()
                            }
                            .buttonStyle(GhostButtonStyle())
                            .fixedSize()
                            .disabled(job.status.isBusy || job.status == .queued)
                            .help("Which unit this file was made in. The file doesn't say, and it is so small that millimeters are unlikely.")
                        }
                        if !job.touching.isEmpty {
                            touchingToggle
                        }
                        if mc.hasOverlaps || job.mergeOverlaps {
                            mergeToggle
                        }
                        if mc.fixedAnything || job.mergeOverlaps || job.touchingChoice == "merge" {
                            saveFixedButton
                        }
                    }
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .card()
        }
    }

    private var mergeHelp: String {
        if job.mergeOverlaps {
            return "The overlapping pieces are joined. Click to keep them separate again."
        }
        return "Join the pieces that overlap each other into one solid (the file is read again). Pieces that overlap on purpose, like parts of an assembly, are better kept separate."
    }

    private var touchingHelp: String {
        if job.touchingChoice == "merge" {
            return "The touching parts are merged. Click to keep them as separate parts again."
        }
        return "Merge the parts that touch each other into one solid (the file is read again)."
    }

    var mergeToggle: some View {
        Toggle(isOn: Binding(get: { job.mergeOverlaps }, set: { model.setMergeOverlaps(job, $0) })) {
            Label("Merge Overlapping Pieces", systemImage: "square.stack")
                .font(.system(size: 12, weight: .medium))
        }
        .toggleStyle(.button)
        .controlSize(.small)
        .fixedSize()
        .disabled(job.status.isBusy || job.status == .queued)
        .help(mergeHelp)
    }

    /// 3MF parts that touch each other: separate parts, or merged into one solid
    var touchingToggle: some View {
        Toggle(isOn: Binding(get: { job.touchingChoice == "merge" },
                             set: { model.setTouchingChoice(job, $0 ? "merge" : "split") })) {
            Label("Merge Touching Parts", systemImage: "square.on.square")
                .font(.system(size: 12, weight: .medium))
        }
        .toggleStyle(.button)
        .controlSize(.small)
        .fixedSize()
        .disabled(job.status.isBusy || job.status == .queued)
        .help(touchingHelp)
    }

    var saveFixedButton: some View {
        Button { model.askToSaveFixedMesh(job) } label: {
            Label(saveFixedTitle, systemImage: "square.and.arrow.down")
                .lineLimit(1).fixedSize()
        }
        .buttonStyle(GhostButtonStyle())
        .fixedSize()
        .disabled(job.savingFixedMesh || !job.readable || job.status == .inspecting)
        .help("Save the checked and fixed mesh as an STL or 3MF file, for example for your slicer")
    }

    /// A failed conversion: what went wrong and why, and a report to send.
    private var showsErrorCard: Bool { job.status == .failed && job.readable && job.error != nil }

    private func hintWords(_ hint: Bool) -> String {
        if hint { return "This looks like a sculpture or a rough scan: Smooth may suit it better." }
        if job.status == .done { return "This file was converted with Smooth, as you chose for it." }
        return "This file is converted with Smooth."
    }

    private func hintButton(_ hint: Bool) -> String {
        let busy = job.status == .converting
        if hint { return busy ? "Stop and Use Smooth" : "Use Smooth" }
        if job.status == .done { return "Convert Again with CAD" }
        return busy ? "Stop and Use CAD" : "Use CAD"
    }

    /// The engine takes the file for a sculpted shape while it is on CAD: Smooth may suit it better; or, once taken,
    /// that this file goes with Smooth (as the Windows and Linux app). A sculpture on CAD can run for hours. The card stays on
    /// a finished file: it is the way back.
    @ViewBuilder var hintCard: some View {
        let hint = model.hintSmooth(job)
        let taken = job.ownPreset(settings) == .smooth && !job.hintDismissed
        if hint || taken {
            HStack(spacing: 8) {
                Image(systemName: "info.circle.fill")
                    .font(.system(size: 13))
                    .foregroundStyle(settings.accent.color)
                Text(hintWords(hint))
                    .font(.system(size: 12, weight: .semibold))
                    .foregroundStyle(Theme.text)
                    .fixedSize(horizontal: false, vertical: true)
                Spacer(minLength: 0)
                Button { model.setPresetChoice(job, hint ? .smooth : nil) } label: {
                    Label(hintButton(hint), systemImage: hint ? "drop" : "cube.transparent")
                        .lineLimit(1).fixedSize()
                }
                .buttonStyle(GhostButtonStyle())
                .fixedSize()
                .help(hint ? "Converts this one file with Smooth. The other files keep the preset on the right."
                           : "Converts this file with the preset on the right again, like the others.")
                Button { model.dismissHint(job) } label: { Image(systemName: "xmark") }
                    .buttonStyle(GhostButtonStyle())
                    .help("Don't show this again for this file")
                    .accessibilityLabel("Dismiss")
            }
            .card()
        }
    }

    @ViewBuilder var errorCard: some View {
        if showsErrorCard, let e = job.error {
            VStack(alignment: .leading, spacing: Theme.gap) {
                HStack(alignment: .top, spacing: Theme.gap) {
                    Image(systemName: "xmark.octagon.fill")
                        .font(.system(size: 12))
                        .foregroundStyle(Theme.bad)
                        .padding(.top, 1)
                    Text(e)
                        .font(.system(size: 12, weight: .semibold))
                        .foregroundStyle(Theme.text)
                        .fixedSize(horizontal: false, vertical: true)
                }
                if let why = job.errorReason {
                    Text(why)
                        .font(.system(size: 12))
                        .foregroundStyle(Theme.textDim)
                        .fixedSize(horizontal: false, vertical: true)
                }
                HStack {
                    Spacer(minLength: 0)
                    Button { model.saveReport(for: job) } label: {
                        Label("Save Report…", systemImage: "doc.text").lineLimit(1).fixedSize()
                    }
                    .buttonStyle(GhostButtonStyle())
                    .fixedSize()
                    .help("Save a text file about this problem that you can send to the developer")
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .card()
        }
    }

    /// Something went wrong or looks off: offer a report to send (unless the
    /// error card already does).
    private var showsReportButton: Bool {
        let trouble = job.status == .failed || !job.warnings.isEmpty || (shownResult?.hasIssues ?? false)
            || job.meshCheck?.ready == false
        return trouble && !showsErrorCard
    }

    private func chooseVersion(_ alt: Bool) {
        if job.isSplit {
            if job.partList.indices.contains(job.selectedPart) {
                job.partList[job.selectedPart].result?.useAlternative = alt
            }
        } else {
            job.result?.useAlternative = alt
        }
    }

    private func aboutVersion(_ r: ConversionResult) -> String {
        (r.valid == true && !r.hasErrors ? "a valid solid" : "has errors that some programs may not open")
            + "; compared with the mesh: " + (r.fidelity?.summary(unit: modelUnit) ?? "not measured")
    }

    /// No method followed the mesh everywhere: the closest version and a
    /// valid one were both saved, and the user picks which to export.
    @ViewBuilder var choiceCard: some View {
        if mode == .result, let base = baseResult, let alt = base.alternative {
            VStack(alignment: .leading, spacing: Theme.gap) {
                HStack(spacing: Theme.gap) {
                    Image(systemName: "square.split.2x1").font(.system(size: 12)).foregroundStyle(Theme.warn)
                    Text("Two versions were made").font(.system(size: 12, weight: .semibold))
                }
                Text("No method made a shape that follows the mesh everywhere, so both are kept for you to pick.\n"
                     + "• Closest to the mesh: \(aboutVersion(base)).\n"
                     + "• Valid solid: \(aboutVersion(alt.result)).\n"
                     + "The one you pick is shown here and exported."
                     + (job.isExported ? " It was already exported: export again to save this one." : ""))
                    .font(.system(size: 12))
                    .foregroundStyle(Theme.textDim)
                    .fixedSize(horizontal: false, vertical: true)
                HStack {
                    Spacer()
                    Picker("", selection: Binding(get: { base.useAlternative }, set: { chooseVersion($0) })) {
                        Text("Closest to the mesh").tag(false)
                        Text("Valid solid").tag(true)
                    }
                    .pickerStyle(.segmented)
                    .labelsHidden()
                    .fixedSize()
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .card()
        }
    }

    /// What the check of the saved STEP file found, in plain words.
    @ViewBuilder var issuesCard: some View {
        if mode == .result, let r = shownResult, !r.checks.isEmpty {
            VStack(alignment: .leading, spacing: Theme.gap) {
                ForEach(r.checks, id: \.self) { issue in
                    HStack(alignment: .top, spacing: Theme.gap) {
                        Image(systemName: issue.isError ? "xmark.octagon.fill" : "exclamationmark.triangle.fill")
                            .font(.system(size: 11))
                            .foregroundStyle(issue.isError ? Theme.bad : Theme.warn)
                            .padding(.top, 1)
                        Text(issue.message)
                            .font(.system(size: 12))
                            .foregroundStyle(Theme.text)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .card()
        }
    }

    /// What the engine is doing, in both views: only the queue's row said so, and in a long queue it could be out of sight.
    /// (Where there is nothing to look at yet, the middle of the view says it.)
    @ViewBuilder var workLine: some View {
        if job.status == .converting && (mode == .mesh || outMesh != nil) {
            VStack(alignment: .leading, spacing: 4) {
                Text(job.stage.isEmpty ? "Converting" : "Converting · " + job.stage)
                    .font(.system(size: 12, weight: .medium))
                    .foregroundStyle(Theme.text)
                    .lineLimit(1)
                ThinProgress(value: job.progress, accent: settings.accent.color)
            }
        }
    }

    var bottomBar: some View {
        VStack(alignment: .leading, spacing: 8) {
            hintCard
            meshCard
            errorCard
            choiceCard
            issuesCard
            if showLog && (!job.log.isEmpty || !job.warnings.isEmpty) {
                ScrollView {
                    VStack(alignment: .leading, spacing: 3) {
                        ForEach(Array(job.log.filter { !$0.own }.enumerated()), id: \.offset) { _, l in
                            Text(l.text).font(Theme.mono(11)).foregroundStyle(Theme.textDim)
                        }
                        ForEach(Array(job.warnings.enumerated()), id: \.offset) { _, w in
                            Text("⚠ " + w).font(Theme.mono(11)).foregroundStyle(Theme.warn)
                        }
                        // (the engine's own figures: closed at first; Save Report includes them either way)
                        if job.log.contains(where: { $0.own }) {
                            DisclosureGroup("Details for a report") {
                                VStack(alignment: .leading, spacing: 3) {
                                    ForEach(Array(job.log.filter { $0.own }.enumerated()), id: \.offset) { _, l in
                                        Text(l.text).font(Theme.mono(11)).foregroundStyle(Theme.textDim)
                                    }
                                }
                                .frame(maxWidth: .infinity, alignment: .leading)
                            }
                        }
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }
                .frame(maxHeight: 140)
                .card()
            }
            workLine
            HStack(spacing: 8) {
                // (as many figures as fit whole: scrolled sideways, the last one was cut in half)
                ViewThatFits(in: .horizontal) {
                    ForEach(Array(stride(from: figures.count, to: 0, by: -1)), id: \.self) { figureStrip(first: $0) }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                if !job.log.isEmpty || !job.warnings.isEmpty {
                    Button { showLog.toggle() } label: {
                        HStack(spacing: 4) {
                            Image(systemName: "text.alignleft")
                            if !job.warnings.isEmpty { Text("\(job.warnings.count)").foregroundStyle(Theme.warn) }
                        }
                    }
                    .buttonStyle(GhostButtonStyle()).help("Show the conversion log")
                }
                if showsReportButton {
                    Button { model.saveReport(for: job) } label: { Image(systemName: "doc.text") }
                        .buttonStyle(GhostButtonStyle())
                        .help("Save a report about this file that you can send to the developer")
                        .accessibilityLabel("Save a report about this file…")
                }
                if job.status == .done && job.isExported {
                    Button { model.revealCurrent(job) } label: {
                        Label("Show in Finder", systemImage: "folder").lineLimit(1).fixedSize()
                    }
                    .buttonStyle(GhostButtonStyle())
                    .fixedSize()
                    .help(job.isSplit ? "Show this part's exported STEP file in Finder" : "Show the exported STEP file in Finder")
                }
                if job.status == .done && !job.resultFiles.isEmpty {
                    if job.isExported {
                        Button { model.requestExport([job]) } label: {
                            Label("Export Again…", systemImage: "square.and.arrow.up").lineLimit(1).fixedSize()
                        }
                        .buttonStyle(GhostButtonStyle())
                        .fixedSize()
                        .help("Save the STEP \(job.isSplit ? "files" : "file") somewhere else, or under another name")
                    } else {
                        Button { model.requestExport([job]) } label: {
                            Label(job.isSplit ? "Export \(job.resultFiles.count) Files…" : "Export This File…", systemImage: "square.and.arrow.up")
                                .lineLimit(1).fixedSize()
                        }
                        .buttonStyle(GhostButtonStyle(tint: settings.accent.color))
                        .fixedSize()
                        .help("Choose where to save the STEP \(job.isSplit ? "files" : "file") (⌘E)")
                    }
                }
            }
        }
        .padding(Theme.edge)
        .frame(maxWidth: .infinity)
        .background(LinearGradient(colors: [Theme.bg.opacity(0), Theme.bg.opacity(0.85)], startPoint: .top, endPoint: .bottom))
    }

    private func sizeText(_ sides: [Double]) -> String {
        let unit = shownResult != nil ? modelUnit : model.fileUnit(job).rawValue
        let words = sides.map { $0 >= 100 ? String(format: "%.0f", $0) : plainNumber($0) }
        return words.joined(separator: " × ") + " " + unit
    }

    /// The file's figures, the most wanted first (the last ones are left out where the window is narrow).
    private var figures: [(label: String, value: String)] {
        let triangles = part?.triangles ?? job.triangles
        var out: [(label: String, value: String)] = []
        if let r = shownResult {
            let n = r.solids > 0 ? r.solids : r.shells
            let kind = r.solids > 0 ? "Solid" : "Shell"
            out.append((label: "Faces", value: r.faces.formatted()))
            out.append((label: n == 1 ? kind : kind + "s", value: "\(n)"))
        } else if let t = triangles {
            out.append((label: "Triangles", value: t.formatted()))
        }
        if let bb = part?.bboxSize ?? job.bboxSize, bb.count == 3 {
            out.append((label: "Size", value: sizeText(bb)))
        }
        if let r = shownResult {
            out.append((label: "STEP file", value: formatBytes(r.fileSize)))
            out.append((label: "Time", value: formatTime(r.seconds)))
            out.append((label: "Preset", value: r.presetTitle))
            if let t = triangles { out.append((label: "Triangles", value: t.formatted())) }
        }
        return out
    }

    /// The first figures on one strip; the tooltip has them all.
    @ViewBuilder func figureStrip(first count: Int) -> some View {
        let list = figures
        if !list.isEmpty {
            HStack(spacing: 20) {
                ForEach(Array(list.prefix(count).enumerated()), id: \.offset) { _, f in
                    StatChip(label: f.label, value: f.value)
                }
            }
            .padding(.horizontal, Theme.pad)
            .padding(.vertical, 6)
            .background(RoundedRectangle(cornerRadius: Theme.rMed, style: .continuous).fill(Theme.card.opacity(0.92)))
            .overlay(RoundedRectangle(cornerRadius: Theme.rMed, style: .continuous).strokeBorder(Theme.stroke))
            .help(list.map { $0.label + ": " + $0.value }.joined(separator: "\n"))
        }
    }
}

/// A tab in the preview header: a file, or one part of a 3MF project. alone: there is nothing to choose from, so it is a name
/// and not a choice, and has no accent color.
struct FileTab: View {
    @EnvironmentObject var settings: Settings
    let title: String
    let icon: String
    var iconColor: Color = Theme.textDim
    let selected: Bool
    var badge: String? = nil
    var maxWidth: CGFloat = 260
    var alone: Bool = false
    let action: () -> Void
    @LocalState private var hover = false

    private var tabFill: Color {
        if alone { return Theme.card.opacity(0.92) }
        if selected { return settings.accent.color.opacity(0.14) }
        return hover ? Theme.ink(0.06) : Theme.card.opacity(0.7)
    }

    private var tabLine: Color { selected && !alone ? settings.accent.color.opacity(0.7) : Theme.stroke }

    var body: some View {
        Button(action: action) {
            HStack(spacing: 6) {
                Image(systemName: icon)
                    .font(.system(size: 11, weight: .semibold))
                    .foregroundStyle(iconColor)
                Text(title)
                    .font(.system(size: 13, weight: selected ? .semibold : .medium))
                    .foregroundStyle(selected ? Theme.text : Theme.textDim)
                    .lineLimit(1)
                    .truncationMode(.middle)
                    .helpIfTruncated(title)
                if let badge {
                    Text(badge)
                        .font(.system(size: 11, weight: .medium))
                        .foregroundStyle(Theme.textDim)
                        .padding(.horizontal, 5).padding(.vertical, 1)
                        .background(RoundedRectangle(cornerRadius: Theme.rSmall, style: .continuous).fill(Theme.ink(0.07)))
                }
            }
            .padding(.horizontal, 10)
            .padding(.vertical, 6)
            .frame(maxWidth: maxWidth)
            .background(
                RoundedRectangle(cornerRadius: Theme.rMed, style: .continuous)
                    .fill(tabFill)
            )
            .overlay(
                RoundedRectangle(cornerRadius: Theme.rMed, style: .continuous)
                    .strokeBorder(tabLine, lineWidth: 1)
            )
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .onHover { hover = $0 }
        .accessibilityAddTraits(selected ? [.isButton, .isSelected] : .isButton)
    }
}

/// One figure: the number, and below it in small print what it is.
struct StatChip: View {
    let label: String
    let value: String
    var body: some View {
        VStack(alignment: .leading, spacing: 1) {
            Text(value).font(.system(size: 13, weight: .semibold)).foregroundStyle(Theme.text)
            Text(label).font(.system(size: 11)).foregroundStyle(Theme.textFaint)
        }
        .lineLimit(1)
        .fixedSize()
    }
}

// MARK: - Settings panel

struct SettingsPanel: View {
    @EnvironmentObject var model: AppModel
    @EnvironmentObject var settings: Settings
    @LocalState private var showAdvanced = false

    var accent: Color { settings.accent.color }

    func qualityWord(_ q: Double) -> String {
        switch q {
        case ..<0.25: return "Fastest"
        case ..<0.5: return "Fast"
        case ..<0.62: return "Balanced"
        case ..<0.85: return "High quality"
        default: return "Best quality"
        }
    }

    var qualityHint: String {
        "Toward Better the surfaces follow the mesh more closely, which often takes longer."
    }

    /// Beside the tolerance's field: its unit, or what 0 stands for.
    private var toleranceNote: String {
        if settings.customTolerance <= 0 { return "0 stands for Automatic" }
        return settings.unit == .in ? "inches" : settings.unit.rawValue
    }

    private var waitingCount: Int { model.jobs.filter { $0.status == .queued }.count }
    private var converting: Bool { model.runningCount + waitingCount > 0 }
    private var anyDone: Bool { model.jobs.contains(where: { $0.status == .done }) }
    private var unreadableCount: Int { model.jobs.filter { !$0.readable }.count }
    /// STEP files that are ready and not exported yet
    private var exportCount: Int { model.unexportedJobs.reduce(0) { $0 + $1.resultFiles.count } }

    /// Whether converting is the next thing to do, rather than exporting. (Files that only failed can be tried again, but the
    /// results that are there come first.)
    private var convertNext: Bool {
        guard model.pendingCount > 0 else { return false }
        return exportCount == 0 || model.jobs.contains(where: { $0.canConvert && $0.status != .failed })
    }

    /// The line above the buttons: how far the run is, or what comes next ("" for nothing to say).
    private var stateWords: String {
        let running = model.runningCount
        let waiting = waitingCount
        if running + waiting > 0 {
            var out: [String] = []
            if running > 0 { out.append(running == 1 ? "Converting 1 file" : "Converting \(running) files") }
            if waiting > 0 { out.append("\(waiting) waiting") }
            return out.joined(separator: " · ")
        }
        if model.pendingCount > 0 || model.jobs.isEmpty || model.jobs.contains(where: { $0.status == .inspecting }) { return "" }
        let unreadable = unreadableCount
        if unreadable > 0 {
            return (anyDone ? "Done · " : "") + (unreadable == 1 ? "1 file couldn't be read" : "\(unreadable) files couldn't be read")
        }
        return exportCount > 0 ? "Look the results over, then export" : "Everything is exported"
    }

    /// The tip of "Convert selected file again": the preset it will use.
    private func againHelp(_ job: Job) -> String {
        guard let own = job.ownPreset(settings) else { return "Convert the selected file again with the current preset and settings" }
        return "Convert the selected file again with \(own.title), which you chose for this file, and the current settings"
    }

    var body: some View {
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: Theme.edge) {
                    SectionLabel(text: "Preset")
                    VStack(spacing: 8) {
                        ForEach(Preset.allCases) { p in
                            PresetCard(preset: p, selected: settings.preset == p)
                                .onTapGesture { settings.preset = p }
                                .accessibilityAddTraits(.isButton)
                                .accessibilityLabel("\(p.title) preset")
                        }
                    }

                    // (only with Smooth: every other preset takes the quality from each file's size)
                    if !settings.autoQualityOn {
                        VStack(alignment: .leading, spacing: 8) {
                            HStack {
                                SectionLabel(text: "Speed ↔ Quality")
                                Spacer()
                                Text(qualityWord(settings.quality)).font(.system(size: 11, weight: .semibold)).foregroundStyle(accent)
                            }
                            Slider(value: $settings.quality, in: 0...1)
                                .controlSize(.small)
                                .accessibilityLabel("Speed versus quality")
                            HStack {
                                Label("Faster", systemImage: "hare").labelStyle(.titleAndIcon)
                                Spacer()
                                Label("Better", systemImage: "sparkles").labelStyle(.titleAndIcon)
                            }
                            .font(.system(size: 11))
                            .foregroundStyle(Theme.textFaint)
                            Text(qualityHint)
                                .font(.system(size: 11))
                                .foregroundStyle(Theme.textDim)
                                .fixedSize(horizontal: false, vertical: true)
                            if let warning = FineDetail.warning(jobs: model.jobs, quality: { settings.quality(for: $0.triangles) },
                                                                preset: settings.preset, maxFaces: settings.maxFaces) {
                                HStack(alignment: .top, spacing: 8) {
                                    Image(systemName: "exclamationmark.triangle.fill").font(.system(size: 12))
                                    Text(warning)
                                        .font(.system(size: 11))
                                        .fixedSize(horizontal: false, vertical: true)
                                }
                                .foregroundStyle(Theme.warn)
                                .accessibilityElement(children: .combine)
                                .accessibilityLabel("Large file warning: \(warning)")
                            }
                        }
                        .card()
                    }

                    VStack(alignment: .leading, spacing: Theme.pad) {
                        SectionLabel(text: "Export to")
                        Picker("", selection: $settings.outputMode) {
                            ForEach(OutputMode.allCases) { m in Text(m.title).tag(m) }
                        }
                        .pickerStyle(.radioGroup)
                        .labelsHidden()
                        .font(.system(size: 12))
                        if settings.outputMode == .subfolder {
                            HStack(spacing: Theme.gap) {
                                Image(systemName: "folder").foregroundStyle(Theme.textDim)
                                TextField("Folder name", text: $settings.subfolderName)
                                    .textFieldStyle(.roundedBorder)
                                    .font(.system(size: 12))
                            }
                            Text("When you export, a folder with this name is made next to each original file.")
                                .font(.system(size: 11)).foregroundStyle(Theme.textFaint)
                                .fixedSize(horizontal: false, vertical: true)
                        } else if settings.outputMode == .custom {
                            HStack {
                                Text(settings.outputFolder.isEmpty ? "No folder chosen yet" : (settings.outputFolder as NSString).abbreviatingWithTildeInPath)
                                    .font(.system(size: 11))
                                    .foregroundStyle(settings.outputFolder.isEmpty ? Theme.warn : Theme.textDim)
                                    .lineLimit(1).truncationMode(.head)
                                    .helpIfTruncated(settings.outputFolder)
                                Spacer()
                                Button("Choose…") { model.chooseOutputFolder() }.buttonStyle(GhostButtonStyle())
                            }
                        }
                        Divider().overlay(Theme.stroke)
                        Toggle("Replace existing files", isOn: $settings.replaceExisting)
                            .font(.system(size: 12))
                            .help("When off, the app asks before replacing a file that has the same name, and lets you rename the new one.")
                        Toggle("Split 3MF projects into parts", isOn: $settings.splitParts)
                            .font(.system(size: 12))
                            .disabled(!model.splitAvailable)
                            .help("Each part of a slicer project becomes its own STEP file (Project - Part.step), like “Split to parts” in the slicer. When off, all parts go into one STEP file.")
                            .onChange(of: settings.splitParts) { _, _ in model.applySplitDefault() }
                    }
                    .card()

                    DisclosureGroup(isExpanded: $showAdvanced) {
                        VStack(alignment: .leading, spacing: 12) {
                            VStack(alignment: .leading, spacing: 4) {
                                HStack {
                                    Text("3MF projects").font(.system(size: 12))
                                    Spacer()
                                    Picker("", selection: $settings.plateLayout) {
                                        ForEach(PlateLayout.allCases) { l in Text(l.title).tag(l) }
                                    }
                                    .labelsHidden().frame(width: 150)
                                    .onChange(of: settings.plateLayout) { _, _ in
                                        model.applySplitDefault()
                                        model.recheck()
                                    }
                                }
                                Text(settings.plateLayout.help)
                                    .font(.system(size: 11)).foregroundStyle(Theme.textFaint)
                                    .fixedSize(horizontal: false, vertical: true)
                            }
                            // (Units moved here in 5.0.0, as on Windows and Linux; the Mesh repair setting is gone)
                            HStack {
                                Text("Units").font(.system(size: 12))
                                Spacer()
                                Picker("", selection: $settings.unit) {
                                    ForEach(OutputUnit.allCases) { u in Text(u.title).tag(u) }
                                }
                                .labelsHidden().frame(width: 130)
                                .onChange(of: settings.unit) { _, _ in model.unitsChanged() }
                            }
                            .help("The unit your STL, OBJ and PLY files were made in: almost always millimeters. When a part is so small that it can hardly be, the app asks about that file. A 3MF file states its own unit.")
                            Toggle("Remove tiny floating pieces", isOn: $settings.removeDebris).font(.system(size: 12))
                                .onChange(of: settings.removeDebris) { _, _ in model.recheck() }
                            Toggle("Custom fit tolerance", isOn: $settings.useCustomTolerance).font(.system(size: 12))
                                .help("How far the surfaces may stray from the mesh, with CAD and with Smooth. Normally chosen automatically from the part's size.")
                            if settings.useCustomTolerance {
                                HStack {
                                    TextField("", value: $settings.customTolerance, format: .number)
                                        .textFieldStyle(.roundedBorder).frame(width: 90)
                                    Text(toleranceNote).font(.system(size: 11)).foregroundStyle(Theme.textDim)
                                }
                            }
                            HStack {
                                Text("Smooth surface limit").font(.system(size: 12))
                                Spacer()
                                Picker("", selection: $settings.maxFaces) {
                                    Text("None").tag(0)
                                    Text("1,000").tag(1000)
                                    Text("4,000").tag(4000)
                                    Text("10,000").tag(10000)
                                    Text("25,000").tag(25000)
                                }
                                .labelsHidden().frame(width: 120)
                            }
                            .help("The most surfaces the Smooth preset may create. Fewer means smaller files but less detail.")
                            HStack {
                                Text("Files at once").font(.system(size: 12))
                                Spacer()
                                Stepper("\(settings.parallelJobs)", value: $settings.parallelJobs, in: 1...6)
                                    .font(.system(size: 12))
                            }
                            .help("How many files convert at the same time. Big meshes need a lot of memory; 1–2 is safest.")
                            Toggle("Convert as soon as files are added", isOn: $settings.convertOnDrop).font(.system(size: 12))
                            Toggle("Show in Finder after exporting", isOn: $settings.revealWhenDone).font(.system(size: 12))
                            Divider().overlay(Theme.stroke)
                            FusionAddinRow()
                        }
                        .padding(.top, 8)
                    } label: {
                        // (the whole row opens and closes the section, not only the small arrow: a click on the word opens
                        // it as on every other row of this panel, 2026-12-14)
                        HStack {
                            SectionLabel(text: "Advanced")
                            Spacer(minLength: 0)
                        }
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .contentShape(Rectangle())
                        .onTapGesture { withAnimation(.easeInOut(duration: 0.15)) { showAdvanced.toggle() } }
                        .accessibilityAddTraits(.isButton)
                        .accessibilityHint(showAdvanced ? "Hides the advanced settings" : "Shows the advanced settings")
                    }
                    .card()
                }
                .padding(16)
            }
            .scrollIndicators(.never)

            VStack(spacing: 8) {
                Divider().overlay(Theme.stroke)
                let n = model.pendingCount
                let state = stateWords
                if !state.isEmpty {
                    HStack(spacing: Theme.gap) {
                        if unreadableCount > 0 && !converting {
                            Image(systemName: "exclamationmark.triangle.fill").font(.system(size: 12)).foregroundStyle(Theme.warn)
                        } else if exportCount == 0 && !converting {
                            Image(systemName: "checkmark.circle.fill").font(.system(size: 12)).foregroundStyle(Theme.good)
                        }
                        Text(state)
                            .font(.system(size: 12))
                            .foregroundStyle(unreadableCount > 0 && !converting ? Theme.warn : Theme.textDim)
                    }
                    .padding(.horizontal, Theme.edge)
                }
                if n > 0 || (!converting && !anyDone) {
                    Button {
                        model.convertAll()
                    } label: {
                        HStack(spacing: 8) {
                            Image(systemName: "bolt.fill")
                            Text(n > 0 ? "Convert \(n) file\(n == 1 ? "" : "s")" : "Convert")
                        }
                    }
                    .buttonStyle(AccentButtonStyle(accent: accent, prominent: convertNext))
                    .disabled(n == 0)
                    .keyboardShortcut(.return, modifiers: .command)
                    .padding(.horizontal, Theme.edge)
                    .help(n == 0 ? "Add files to convert" : "Convert all files that are ready (⌘↩)")
                }
                if exportCount > 0 {
                    Button {
                        model.requestExport(model.unexportedJobs)
                    } label: {
                        HStack(spacing: 8) {
                            Image(systemName: "square.and.arrow.up")
                            Text("Export \(exportCount) STEP file\(exportCount == 1 ? "" : "s")…")
                        }
                    }
                    .buttonStyle(AccentButtonStyle(accent: accent, prominent: !convertNext))
                    .padding(.horizontal, Theme.edge)
                    .help("Choose where to save the converted files that haven't been exported yet (⇧⌘E)")
                }
                if let j = model.selectedJob, j.status == .done {
                    Button { model.reconvert(j) } label: {
                        HStack(spacing: 6) { Image(systemName: "arrow.clockwise"); Text("Convert selected file again") }
                            .frame(maxWidth: .infinity)
                    }
                    .buttonStyle(GhostButtonStyle())
                    .padding(.horizontal, Theme.edge)
                    .help(againHelp(j))
                }
            }
            .padding(.bottom, 16)
        }
        .background(Theme.panel)
        .onChange(of: settings.parallelJobs) { _, _ in model.startWaiting() }
    }
}

struct PresetCard: View {
    @EnvironmentObject var settings: Settings
    let preset: Preset
    let selected: Bool
    @LocalState private var hover = false

    var body: some View {
        HStack(spacing: Theme.pad) {
            ZStack {
                RoundedRectangle(cornerRadius: Theme.rMed, style: .continuous)
                    .fill(selected ? settings.accent.color.opacity(0.18) : Theme.ink(0.05))
                Image(systemName: preset.icon)
                    .font(.system(size: 13, weight: .semibold))
                    .foregroundStyle(selected ? settings.accent.color : Theme.textDim)
            }
            .frame(width: 32, height: 32)
            VStack(alignment: .leading, spacing: 2) {
                // (the check keeps its place when it isn't there: it took a line from the words, and the panel jumped at every change)
                HStack(spacing: Theme.gap) {
                    Text(preset.title).font(.system(size: 13, weight: .semibold))
                    Spacer(minLength: 0)
                    Image(systemName: "checkmark.circle.fill")
                        .foregroundStyle(settings.accent.color)
                        .opacity(selected ? 1 : 0)
                }
                Text(preset.subtitle).font(.system(size: 11)).foregroundStyle(Theme.textDim)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
        .card(highlighted: selected || hover, accent: selected ? settings.accent.color : Theme.strokeStrong)
        .onHover { hover = $0 }
        .contentShape(Rectangle())
    }
}
