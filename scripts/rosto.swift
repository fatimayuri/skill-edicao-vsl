import Foundation
import Vision
import AppKit
// uso: rosto pasta-de-quadros  ->  nome x y queixo largura (0 a 1, y para baixo)
let dir = CommandLine.arguments[1]
for n in try! FileManager.default.contentsOfDirectory(atPath: dir).filter({ $0.hasSuffix(".jpg") }).sorted() {
    autoreleasepool {
        let req = VNDetectFaceLandmarksRequest()
        let h = VNImageRequestHandler(url: URL(fileURLWithPath: dir + "/" + n), options: [:])
        try? h.perform([req])
        guard let f = (req.results ?? []).max(by: { $0.boundingBox.width < $1.boundingBox.width }) else { print(n, "-"); return }
        let b = f.boundingBox
        var chin = b.minY
        if let c = f.landmarks?.faceContour?.normalizedPoints, let m = c.map({ $0.y }).min() { chin = b.minY + CGFloat(m) * b.height }
        print(n, String(format: "%.4f %.4f %.4f %.4f", b.midX, 1 - b.midY, 1 - chin, b.width))
    }
}
