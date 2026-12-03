#!/usr/bin/env bash
# 横向きにしたとき、縦向きの余白（上62・下42）が残って画面がずれる不具合の対策（npx cap add ios の後に実行）
# ・画面の回転のたびに WebView を画面いっぱいに貼り直し、iOS の自動余白（contentInset）を使わない
# ・新しいファイルを Xcode プロジェクトに足さずに済むよう、AppDelegate.swift の末尾にクラスを書き足す
set -euo pipefail
AD="ios/App/App/AppDelegate.swift"
SB="ios/App/App/Base.lproj/Main.storyboard"
P="ios/App/App/Info.plist"
PB=/usr/libexec/PlistBuddy
if ! grep -q "class CockpitViewController" "$AD"; then
cat >> "$AD" <<'SWIFT'

// Cockpit Nav：回転したときに縦向きの余白が残らないようにする
class CockpitViewController: CAPBridgeViewController {
    // 写真の文字の読み取り（TextReader）をこのアプリの中だけの部品として登録する
    override open func capacitorDidLoad() { bridge?.registerPluginInstance(TextReaderPlugin()) }
    override func viewDidLoad() { super.viewDidLoad(); fitWebView() }
    override func viewDidLayoutSubviews() { super.viewDidLayoutSubviews(); fitWebView() }
    override func viewSafeAreaInsetsDidChange() { super.viewSafeAreaInsetsDidChange(); fitWebView() }
    override func viewWillTransition(to size: CGSize, with coordinator: UIViewControllerTransitionCoordinator) {
        super.viewWillTransition(to: size, with: coordinator)
        coordinator.animate(alongsideTransition: nil) { _ in
            self.fitWebView()
            self.webView?.setNeedsLayout()
            self.webView?.layoutIfNeeded()
            self.webView?.evaluateJavaScript("window.dispatchEvent(new Event('resize'))", completionHandler: nil)
        }
    }
    private func fitWebView() {
        guard let w = webView else { return }
        let sv = w.scrollView
        sv.contentInsetAdjustmentBehavior = .never
        sv.insetsLayoutMarginsFromSafeArea = false
        if sv.contentInset != .zero { sv.contentInset = .zero }
        sv.scrollIndicatorInsets = .zero
        if w !== view, w.frame != view.bounds { w.frame = view.bounds }
        w.autoresizingMask = [.flexibleWidth, .flexibleHeight]
    }
}
// Cockpit Nav：写真の文字を iPhone 本体の文字認識（Vision）で読む。写真は端末の中で処理し、どこにも送らない
@objc(TextReaderPlugin)
public class TextReaderPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "TextReaderPlugin"
    public let jsName = "TextReader"
    public let pluginMethods: [CAPPluginMethod] = [CAPPluginMethod(name: "recognize", returnType: CAPPluginReturnPromise)]
    @objc func recognize(_ call: CAPPluginCall) {
        guard let b64 = call.getString("base64"), let data = Data(base64Encoded: b64), let img = UIImage(data: data), let cg = img.cgImage else { call.reject("画像を読めません"); return }
        let req = VNRecognizeTextRequest { r, e in
            if let e = e { call.reject(e.localizedDescription); return }
            let obs = (r.results as? [VNRecognizedTextObservation]) ?? []
            let lines: [[String: Any]] = obs.compactMap { o in
                guard let t = o.topCandidates(1).first else { return nil }
                let b = o.boundingBox
                return ["text": t.string, "conf": Double(t.confidence), "x": Double(b.minX), "y": Double(1 - b.maxY), "w": Double(b.width), "h": Double(b.height)]
            }
            call.resolve(["lines": lines])
        }
        req.recognitionLevel = .accurate
        req.usesLanguageCorrection = true
        if #available(iOS 16.0, *) {
            req.revision = VNRecognizeTextRequestRevision3
            req.recognitionLanguages = ["ja-JP", "en-US"]
        } else {
            call.reject("日本語の読み取りには iOS 16 以上が必要です"); return
        }
        DispatchQueue.global(qos: .userInitiated).async {
            do { try VNImageRequestHandler(cgImage: cg, orientation: .up, options: [:]).perform([req]) }
            catch { call.reject(error.localizedDescription) }
        }
    }
}
SWIFT
fi
grep -q "^import Vision" "$AD" || sed -i '' '1s/^/import Vision\n/' "$AD"
grep -q "^import Capacitor" "$AD" || sed -i '' '1s/^/import Capacitor\n/' "$AD"
# 画面の土台を上のクラスに差し替える
sed -i '' 's/customClass="CAPBridgeViewController" customModule="Capacitor"/customClass="CockpitViewController" customModule="App" customModuleProvider="target"/' "$SB"
grep -q 'customClass="CockpitViewController"' "$SB" || { echo "Main.storyboard の差し替えに失敗"; exit 1; }
# 縦・横の両方に回転できることを明示する
$PB -c "Delete :UISupportedInterfaceOrientations" "$P" 2>/dev/null || true
$PB -c "Add :UISupportedInterfaceOrientations array" "$P"
for o in UIInterfaceOrientationPortrait UIInterfaceOrientationLandscapeLeft UIInterfaceOrientationLandscapeRight; do
  $PB -c "Add :UISupportedInterfaceOrientations: string $o" "$P"
done
echo "rotation fix applied"
