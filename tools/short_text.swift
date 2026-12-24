// ショート動画に重ねる文字を、透明な PNG(1080×1920)に描く。使い方: swift tools/short_text.swift 出力フォルダ
// 書式は「金の文字と細い線、アイボリーの文字、箱は使わない」(本人の好み)。YouTube の下の説明文と右のボタンにかからない所に置く。
import AppKit

let dir = CommandLine.arguments[1]
let W: CGFloat = 1080, H: CGFloat = 1920
let GOLD = NSColor(srgbRed: 1.0, green: 0.831, blue: 0.361, alpha: 1)
let IVORY = NSColor(srgbRed: 1.0, green: 0.973, blue: 0.918, alpha: 1)

struct T { let s: String; let font: String; let size: CGFloat; let y: CGFloat; let color: NSColor; let kern: CGFloat }
// y は上から測った、文字の真ん中の高さ
func card(_ name: String, _ texts: [T], line: (y: CGFloat, w: CGFloat)? = nil) {
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(W), pixelsHigh: Int(H), bitsPerSample: 8, samplesPerPixel: 4,
                               hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    for pass in 0..<2 {                       // 1 回目は影を濃くするため
        let sh = NSShadow()
        sh.shadowColor = NSColor.black.withAlphaComponent(pass == 0 ? 0.9 : 0.6)
        sh.shadowBlurRadius = pass == 0 ? 34 : 9
        sh.shadowOffset = NSSize(width: 0, height: pass == 0 ? 0 : -3)
        for t in texts {
            guard let f = NSFont(name: t.font, size: t.size) else { fatalError("書体がない: " + t.font) }
            let a = NSAttributedString(string: t.s, attributes: [.font: f, .foregroundColor: t.color, .kern: t.kern, .shadow: sh])
            let z = a.size()
            a.draw(at: NSPoint(x: (W - z.width + t.kern) / 2, y: H - t.y - z.height / 2))
        }
        if let l = line {
            NSGraphicsContext.saveGraphicsState()
            sh.set(); GOLD.setFill()
            NSRect(x: (W - l.w) / 2, y: H - l.y - 2, width: l.w, height: 4).fill()
            NSGraphicsContext.restoreGraphicsState()
        }
    }
    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: dir + "/" + name + ".png"))
}
let B = "HiraginoSans-W7", M = "HiraginoSans-W5"
card("t1", [T(s: "芝の上に、", font: B, size: 74, y: 1424, color: IVORY, kern: 3), T(s: "スタジアムを建てる。", font: B, size: 74, y: 1528, color: IVORY, kern: 3)])
card("t2", [T(s: "客席は、1席ずつ。", font: B, size: 74, y: 1488, color: IVORY, kern: 3)])
card("t3", [T(s: "実写ではなく、", font: B, size: 74, y: 300, color: IVORY, kern: 3), T(s: "すべて3Dです。", font: B, size: 74, y: 406, color: IVORY, kern: 3)])
card("title", [T(s: "熊谷ラグビー場", font: "HiraginoSans-W8", size: 118, y: 1290, color: GOLD, kern: 5),
               T(s: "KUMAGAYA RUGBY STADIUM", font: "AvenirNext-DemiBold", size: 46, y: 1424, color: IVORY, kern: 6),
               T(s: "Blenderで再現した3D", font: M, size: 38, y: 1496, color: IVORY, kern: 3),
               T(s: "建物・地図のデータ:国土交通省 PLATEAU、国土地理院", font: M, size: 21, y: 1568, color: IVORY.withAlphaComponent(0.8), kern: 1),
               T(s: "道路などのデータ:© OpenStreetMap contributors", font: M, size: 21, y: 1602, color: IVORY.withAlphaComponent(0.8), kern: 1)], line: (1372, 640))
