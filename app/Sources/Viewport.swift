import SceneKit
import SwiftUI

/// A kind of surface a result's preview can name for each face, with the word the legend shows and the color the
/// "By kind of surface" view paints it.
struct SurfaceKind: Equatable {
    let id: String
    let name: String
    let red, green, blue: Double

    init(_ id: String, _ name: String, _ red: Double, _ green: Double, _ blue: Double) {
        (self.id, self.name, self.red, self.green, self.blue) = (id, name, red, green, blue)
    }

    var color: Color { Color(.sRGB, red: red, green: green, blue: blue) }

    /// The engine's facekind.KINDS, in that order: the preview file holds places in this list. The same words and
    /// colors as the Windows and Linux app's (desktop/mmm_app/viewport.py says how they were chosen: they stay apart
    /// for color-blind people too); desktop/tests/test_mac_app.py holds the two lists together.
    static let all = [
        SurfaceKind("plane", "Flat", 0.749, 0.765, 0.800),
        SurfaceKind("cylinder", "Cylinder", 0.176, 0.373, 0.682),
        SurfaceKind("cone", "Cone", 0.255, 0.894, 0.490),
        SurfaceKind("sphere", "Sphere", 0.529, 0.212, 0.867),
        SurfaceKind("torus", "Torus", 0.882, 0.314, 0.824),
        SurfaceKind("fillet", "Fillet", 0.980, 0.404, 0.180),
        SurfaceKind("thread", "Thread or helix", 0.000, 0.500, 0.400),
        SurfaceKind("turned", "Turned", 0.850, 0.050, 0.350),
        SurfaceKind("extruded", "Extruded", 0.310, 0.639, 1.000),
        SurfaceKind("freeform", "Freeform", 0.980, 0.918, 0.176),
        SurfaceKind("other", "Other", 0.706, 0.514, 0.541),
    ]
}

/// The ways the STEP view can color a result.
enum FaceColoring: CaseIterable {
    case one, byKind, own

    var name: String {
        switch self {
        case .one: return "One color"
        case .byKind: return "By kind of surface"
        case .own: return "Every face its own"
        }
    }

    var tip: String {
        switch self {
        case .one: return "The body in one color, the way a CAD program shows it"
        case .byKind: return "Flat, cylinder, cone, fillet, thread, turned, extruded, freeform: a color for each kind, with a legend that counts the faces"
        case .own: return "Every face in a color of its own, to see how the surfaces were split up"
        }
    }
}

/// Geometry decoded from the engine's MMMP preview format (engine/mmm/stepio.py describes it).
struct PreviewMesh {
    /// Each vertex's face's kind (a place in SurfaceKind.all), and how many faces of each kind there are. Nil when the
    /// file doesn't say: an input mesh, or a preview from an older engine.
    var kinds: Data?
    var kindFaces: [Int]?
    var positions: Data
    var normals: Data
    var colors: Data
    var indices: Data
    var lines: Data
    var vertexCount: Int
    var triangleCount: Int
    var lineCount: Int
    var bboxMin: SIMD3<Float>
    var bboxMax: SIMD3<Float>

    static func load(_ url: URL) -> PreviewMesh? {
        guard let d = try? Data(contentsOf: url, options: .mappedIfSafe), d.count >= 20 else { return nil }
        guard d.prefix(4) == Data("MMMP".utf8) else { return nil }
        func u32(_ o: Int) -> Int {
            Int(d.subdata(in: o..<o + 4).withUnsafeBytes { $0.loadUnaligned(as: UInt32.self) })
        }
        let nv = u32(8), nt = u32(12), nl = u32(16)
        var o = 20
        func take(_ n: Int) -> Data? {
            guard o + n <= d.count else { return nil }
            let s = d.subdata(in: o..<o + n)
            o += n
            return s
        }
        guard let P = take(nv * 12), let N = take(nv * 12), let C = take(nv * 4),
              let I = take(nt * 12), let L = take(nl * 12) else { return nil }
        // the kinds of surface, which a file may end with
        var kinds: Data?
        var kindFaces: [Int]?
        if o + 8 <= d.count, d.subdata(in: o..<o + 4) == Data("KIND".utf8) {
            let nk = u32(o + 4)
            if (1...255).contains(nk), o + 8 + nk * 4 + nv <= d.count {
                kindFaces = (0..<nk).map { u32(o + 8 + $0 * 4) }
                o += 8 + nk * 4
                kinds = take(nv)
            }
        }
        var mn = SIMD3<Float>(repeating: .greatestFiniteMagnitude)
        var mx = SIMD3<Float>(repeating: -.greatestFiniteMagnitude)
        P.withUnsafeBytes { raw in
            let f = raw.bindMemory(to: Float.self)
            var i = 0
            let step = max(1, nv / 20000)
            while i < nv {
                let p = SIMD3<Float>(f[i * 3], f[i * 3 + 1], f[i * 3 + 2])
                mn = simd_min(mn, p)
                mx = simd_max(mx, p)
                i += step
            }
        }
        if nv == 0 { mn = .zero; mx = .zero }
        return PreviewMesh(kinds: kinds, kindFaces: kindFaces, positions: P, normals: N, colors: C, indices: I, lines: L,
                           vertexCount: nv, triangleCount: nt, lineCount: nl, bboxMin: mn, bboxMax: mx)
    }

    /// The kinds of surface this result has, most faces first; empty if unknown.
    var legend: [KindCount] {
        guard let kindFaces else { return [] }
        var faces = [Int](repeating: 0, count: SurfaceKind.all.count)
        // (a kind a newer engine added counts as Other)
        for (i, n) in kindFaces.enumerated() { faces[min(i, faces.count - 1)] += n }
        return faces.enumerated().filter { $0.element > 0 }
            .sorted { ($1.element, $0.offset) < ($0.element, $1.offset) }
            .map { KindCount(kind: SurfaceKind.all[$0.offset], faces: $0.element) }
    }

    /// Per-vertex colors (RGBA floats, which SceneKit wants for reliable results), or nil for one color: asked for, or
    /// the file doesn't name the kinds.
    private func vertexColors(_ coloring: FaceColoring) -> Data? {
        var fc = Data(count: vertexCount * 16)
        switch coloring {
        case .one:
            return nil
        case .own:
            colors.withUnsafeBytes { src in
                fc.withUnsafeMutableBytes { dst in
                    let s = src.bindMemory(to: UInt8.self)
                    let o = dst.bindMemory(to: Float.self)
                    for i in 0..<vertexCount {
                        o[i * 4] = Float(s[i * 4]) / 255
                        o[i * 4 + 1] = Float(s[i * 4 + 1]) / 255
                        o[i * 4 + 2] = Float(s[i * 4 + 2]) / 255
                        o[i * 4 + 3] = 1
                    }
                }
            }
        case .byKind:
            guard let kinds else { return nil }
            // (SceneKit takes a vertex's color as linear light: given as it is written, it came out paler than its
            // swatch in the legend)
            func linear(_ v: Double) -> Float { Float(v <= 0.04045 ? v / 12.92 : pow((v + 0.055) / 1.055, 2.4)) }
            let table = SurfaceKind.all.map { SIMD4<Float>(linear($0.red), linear($0.green), linear($0.blue), 1) }
            kinds.withUnsafeBytes { src in
                fc.withUnsafeMutableBytes { dst in
                    for i in 0..<vertexCount {
                        dst.storeBytes(of: table[min(Int(src[i]), table.count - 1)], toByteOffset: i * 16, as: SIMD4<Float>.self)
                    }
                }
            }
        }
        return fc
    }

    func node(coloring: FaceColoring, tint: NSColor, showEdges: Bool, edgeColor: NSColor) -> SCNNode {
        let root = SCNNode()
        guard vertexCount > 0 else { return root }
        var sources = [
            SCNGeometrySource(data: positions, semantic: .vertex, vectorCount: vertexCount,
                              usesFloatComponents: true, componentsPerVector: 3, bytesPerComponent: 4,
                              dataOffset: 0, dataStride: 12),
            SCNGeometrySource(data: normals, semantic: .normal, vectorCount: vertexCount,
                              usesFloatComponents: true, componentsPerVector: 3, bytesPerComponent: 4,
                              dataOffset: 0, dataStride: 12),
        ]
        let painted = vertexColors(coloring)
        if let fc = painted {
            sources.append(SCNGeometrySource(data: fc, semantic: .color, vectorCount: vertexCount,
                                             usesFloatComponents: true, componentsPerVector: 4, bytesPerComponent: 4,
                                             dataOffset: 0, dataStride: 16))
        }
        let el = SCNGeometryElement(data: indices, primitiveType: .triangles, primitiveCount: triangleCount, bytesPerIndex: 4)
        let geo = SCNGeometry(sources: sources, elements: [el])
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = painted != nil ? NSColor.white : tint
        m.metalness.contents = 0.05
        m.roughness.contents = 0.55
        m.isDoubleSided = true
        geo.materials = [m]
        let meshNode = SCNNode(geometry: geo)
        root.addChildNode(meshNode)

        if showEdges && lineCount >= 2 {
            let src = SCNGeometrySource(data: lines, semantic: .vertex, vectorCount: lineCount,
                                        usesFloatComponents: true, componentsPerVector: 3, bytesPerComponent: 4,
                                        dataOffset: 0, dataStride: 12)
            var idx = Data(count: lineCount * 4)
            idx.withUnsafeMutableBytes { raw in
                let p = raw.bindMemory(to: UInt32.self)
                for i in 0..<lineCount { p[i] = UInt32(i) }
            }
            let lel = SCNGeometryElement(data: idx, primitiveType: .line, primitiveCount: lineCount / 2, bytesPerIndex: 4)
            let lg = SCNGeometry(sources: [src], elements: [lel])
            let lm = SCNMaterial()
            lm.lightingModel = .constant
            lm.diffuse.contents = edgeColor
            lm.readsFromDepthBuffer = true
            lg.materials = [lm]
            let ln = SCNNode(geometry: lg)
            ln.renderingOrder = 10
            root.addChildNode(ln)
        }
        return root
    }
}

/// One row of the legend: a kind of surface, and how many of the result's faces are of it.
struct KindCount: Equatable {
    let kind: SurfaceKind
    let faces: Int
}

/// What each color of the "By kind of surface" view means, with how many faces of each kind the result has. It lets the
/// mouse through to the 3D view it sits over.
struct KindLegend: View {
    let rows: [KindCount]

    var body: some View {
        Grid(alignment: .leading, horizontalSpacing: Theme.gap, verticalSpacing: 5) {
            GridRow {
                Text("SURFACE TYPE").gridCellColumns(2)
                Text("FACES").gridColumnAlignment(.trailing).padding(.leading, Theme.pad)
            }
            .font(.system(size: 11, weight: .semibold))
            .foregroundStyle(Theme.textFaint)
            ForEach(rows, id: \.kind.id) { r in
                GridRow {
                    RoundedRectangle(cornerRadius: 2.5, style: .continuous)
                        .fill(r.kind.color)
                        .overlay(RoundedRectangle(cornerRadius: 2.5, style: .continuous).strokeBorder(Theme.ink(0.35)))
                        .frame(width: 11, height: 11)
                    Text(r.kind.name).font(.system(size: 12, weight: .medium)).foregroundStyle(Theme.text)
                    Text(r.faces.formatted()).font(.system(size: 12)).monospacedDigit().foregroundStyle(Theme.textDim)
                }
                .accessibilityElement(children: .combine)
            }
        }
        .fixedSize()
        .padding(Theme.pad)
        .background(RoundedRectangle(cornerRadius: Theme.rMed, style: .continuous).fill(Theme.bg.opacity(0.82)))
        .overlay(RoundedRectangle(cornerRadius: Theme.rMed, style: .continuous).strokeBorder(Theme.stroke))
        .allowsHitTesting(false)
        // (the self-test notes what is really on screen)
        .onAppear { SelfTest.legend = rows }
        .onChange(of: rows) { _, new in SelfTest.legend = new }
        .onDisappear { SelfTest.legend = [] }
    }
}

/// The SceneKit view, with Settings > Controls' "Reverse scroll to zoom": a mouse wheel's scroll is handed
/// on with its direction flipped, so SceneKit's own camera control zooms the other way at the same speed.
/// Only a wheel's (line-stepped) scrolls are flipped. On a trackpad SceneKit zooms by pinching and moves the
/// view with two-finger scrolls, so flipping those reversed the panning, made it jerk, and never touched the
/// zoom; they, and other precise scrolls such as a Magic Mouse's, are passed on as they come.
final class ZoomView: SCNView {
    var reverseZoom = false

    override func scrollWheel(with event: NSEvent) {
        guard reverseZoom, !event.hasPreciseScrollingDeltas, let cg = event.cgEvent?.copy() else {
            super.scrollWheel(with: event)
            return
        }
        cg.setIntegerValueField(.scrollWheelEventDeltaAxis1, value: -cg.getIntegerValueField(.scrollWheelEventDeltaAxis1))
        cg.setIntegerValueField(.scrollWheelEventPointDeltaAxis1,
                                value: -cg.getIntegerValueField(.scrollWheelEventPointDeltaAxis1))
        cg.setDoubleValueField(.scrollWheelEventFixedPtDeltaAxis1,
                               value: -cg.getDoubleValueField(.scrollWheelEventFixedPtDeltaAxis1))
        super.scrollWheel(with: NSEvent(cgEvent: cg) ?? event)
    }
}

/// SceneKit viewport with turntable orbit, zoom and pan.
struct Viewport: NSViewRepresentable {
    var mesh: PreviewMesh?
    var coloring: FaceColoring
    var showEdges: Bool
    var tint: NSColor
    var resetToken: Int
    var reverseZoom: Bool = false
    var meshID: String

    final class Coordinator {
        var lastMeshKey = "none"
        var lastKey = ""
        var lastReset = -1
        var contentNode = SCNNode()
    }

    func makeCoordinator() -> Coordinator { Coordinator() }

    func makeNSView(context: Context) -> ZoomView {
        let v = ZoomView(frame: .zero)
        let scene = SCNScene()
        v.scene = scene
        v.allowsCameraControl = true
        v.defaultCameraController.interactionMode = .orbitTurntable
        v.defaultCameraController.inertiaEnabled = true
        v.antialiasingMode = .multisampling4X
        v.backgroundColor = Theme.viewportBottom
        scene.background.contents = Viewport.gradientImage()
        v.autoenablesDefaultLighting = false
        v.preferredFramesPerSecond = 60

        let cam = SCNCamera()
        cam.zNear = 0.01
        cam.zFar = 100000
        cam.fieldOfView = 35
        let camNode = SCNNode()
        camNode.camera = cam
        camNode.name = "camera"
        scene.rootNode.addChildNode(camNode)
        v.pointOfView = camNode

        let amb = SCNLight()
        amb.type = .ambient
        amb.intensity = 300
        amb.color = NSColor(white: 0.85, alpha: 1)
        let ambN = SCNNode()
        ambN.light = amb
        scene.rootNode.addChildNode(ambN)

        let key = SCNLight()
        key.type = .directional
        key.intensity = 1100
        let keyN = SCNNode()
        keyN.light = key
        keyN.eulerAngles = SCNVector3(-0.9, 0.6, 0)
        camNode.addChildNode(keyN)

        let rim = SCNLight()
        rim.type = .directional
        rim.intensity = 500
        rim.color = NSColor(white: 0.9, alpha: 1)
        let rimN = SCNNode()
        rimN.light = rim
        rimN.eulerAngles = SCNVector3(0.8, -2.6, 0)
        scene.rootNode.addChildNode(rimN)

        let env = SCNLight()
        env.type = .directional
        env.intensity = 350
        let envN = SCNNode()
        envN.light = env
        envN.eulerAngles = SCNVector3(-2.2, 0, 0)
        scene.rootNode.addChildNode(envN)

        scene.rootNode.addChildNode(context.coordinator.contentNode)
        return v
    }

    func updateNSView(_ v: ZoomView, context: Context) {
        v.reverseZoom = reverseZoom
        let c = context.coordinator
        // the mesh arrives asynchronously after the path is known, so its
        // size is part of the identity
        let meshKey = "\(meshID)#\(mesh?.vertexCount ?? -1)/\(mesh?.triangleCount ?? -1)"
        let styleKey = "\(coloring)-\(showEdges)-\(tint.description)"
        let meshChanged = meshKey != c.lastMeshKey
        if meshChanged || styleKey != c.lastKey {
            c.lastKey = styleKey
            c.contentNode.childNodes.forEach { $0.removeFromParentNode() }
            if let mesh {
                let edge = NSColor(white: 0.02, alpha: 0.85)
                c.contentNode.addChildNode(mesh.node(coloring: coloring, tint: tint, showEdges: showEdges, edgeColor: edge))
            }
        }
        if let mesh, meshChanged || c.lastReset != resetToken {
            c.lastReset = resetToken
            frame(v, mesh)
        }
        c.lastMeshKey = meshKey
    }

    private func frame(_ v: SCNView, _ mesh: PreviewMesh) {
        guard let cam = v.pointOfView else { return }
        let mn = mesh.bboxMin, mx = mesh.bboxMax
        let center = (mn + mx) / 2
        let size = max(simd_length(mx - mn), 1e-6)
        let dir = simd_normalize(SIMD3<Float>(0.9, -1.25, 0.85))
        // fit the bounding sphere into the narrower of the two view angles
        let vfov = Float((cam.camera?.fieldOfView ?? 35) * .pi / 180)
        let aspect = Float(max(v.bounds.width, 1) / max(v.bounds.height, 1))
        let hfov = 2 * atan(tan(vfov / 2) * aspect)
        let fov = min(vfov, hfov)
        let dist = (size / 2) / sin(fov / 2) * 1.08
        let pos = center + dir * dist
        cam.position = SCNVector3(pos.x, pos.y, pos.z)
        cam.camera?.zNear = Double(size) * 0.005
        cam.camera?.zFar = Double(size) * 50
        cam.look(at: SCNVector3(center.x, center.y, center.z), up: SCNVector3(0, 0, 1), localFront: SCNVector3(0, 0, -1))
        v.defaultCameraController.target = SCNVector3(center.x, center.y, center.z)
        v.defaultCameraController.worldUp = SCNVector3(0, 0, 1)
    }

    static func gradientImage() -> NSImage {
        let size = NSSize(width: 8, height: 512)
        let img = NSImage(size: size)
        img.lockFocus()
        let g = NSGradient(starting: Theme.viewportTop, ending: Theme.viewportBottom)
        g?.draw(in: NSRect(origin: .zero, size: size), angle: -90)
        img.unlockFocus()
        return img
    }
}
