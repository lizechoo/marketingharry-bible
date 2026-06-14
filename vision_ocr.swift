// Native macOS Vision OCR (Neural Engine). Fast batch text recognition for carousels.
// Usage: vision_ocr <out_dir> <image1> [image2 ...]
// Writes <out_dir>/<basename-with-__>.md per image, reading-order sorted (top->bottom, left->right).
import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
guard args.count >= 3 else { FileHandle.standardError.write("usage: vision_ocr <out_dir> <images...>\n".data(using:.utf8)!); exit(2) }
let outDir = args[1]
try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)

func ocr(_ path: String) -> String {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { return "" }
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = true
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    do { try handler.perform([req]) } catch { return "" }
    guard let obs = req.results else { return "" }
    // each obs: boundingBox normalized, origin bottom-left. line ~ -midY (top first)
    struct Line { let y: Double; let x: Double; let s: String }
    var lines: [Line] = []
    for o in obs {
        guard let c = o.topCandidates(1).first else { continue }
        let bb = o.boundingBox
        lines.append(Line(y: Double(bb.midY), x: Double(bb.minX), s: c.string))
    }
    // sort top->bottom (higher y first), then left->right
    lines.sort { a, b in
        if abs(a.y - b.y) > 0.02 { return a.y > b.y }
        return a.x < b.x
    }
    return lines.map { $0.s }.joined(separator: "\n")
}

for path in args[2...] {
    let url = URL(fileURLWithPath: path)
    let comps = url.pathComponents
    // mirror naming: parentdir__file
    let safe = comps.suffix(2).joined(separator: "__")
    let outPath = (outDir as NSString).appendingPathComponent(safe + ".md")
    if FileManager.default.fileExists(atPath: outPath) { continue }
    let text = ocr(path)
    try? text.write(toFile: outPath, atomically: true, encoding: .utf8)
    print("\(safe): \(text.count)c")
}
