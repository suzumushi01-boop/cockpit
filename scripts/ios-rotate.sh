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
    override open func capacitorDidLoad() { bridge?.registerPluginInstance(TextReaderPlugin()); bridge?.registerPluginInstance(BgTrackPlugin()) }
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
        // 2026-12-18 総司令「横にしたら黒いエリアが増える」：画面の診断で、ページが 402×770（画面 402×874）と上62・下42だけ縮んでいた。
        // WebView が安全領域に合わせて縮められないよう、画面いっぱいの枠に固定し、自動の余白をすべて止める
        edgesForExtendedLayout = .all
        extendedLayoutIncludesOpaqueBars = true
        additionalSafeAreaInsets = .zero
        let sv = w.scrollView
        sv.contentInsetAdjustmentBehavior = .never
        sv.insetsLayoutMarginsFromSafeArea = false
        sv.automaticallyAdjustsScrollIndicatorInsets = false
        if sv.contentInset != .zero { sv.contentInset = .zero }
        sv.scrollIndicatorInsets = .zero
        if w !== view, let host = w.superview {
            for c in host.constraints where (c.firstItem as? UIView) === w || (c.secondItem as? UIView) === w { c.isActive = false }
            w.translatesAutoresizingMaskIntoConstraints = true
            if w.frame != host.bounds { w.frame = host.bounds }
        }
        w.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        // 画面の診断に出すため、本体側の大きさをページに渡す（位置の情報は含まない）
        let f = w.frame, b = view.bounds, si = view.safeAreaInsets, ai = sv.adjustedContentInset
        let js = "window.__nativeDiag={frame:'\(Int(f.origin.x)),\(Int(f.origin.y)) \(Int(f.width))x\(Int(f.height))',view:'\(Int(b.width))x\(Int(b.height))',safe:'\(Int(si.top))/\(Int(si.bottom))/\(Int(si.left))/\(Int(si.right))',adj:'\(Int(ai.top))/\(Int(ai.bottom))',same:\(w === view)}"
        w.evaluateJavaScript(js, completionHandler: nil)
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
// Cockpit Nav：アプリを起動している間は、裏に回っても・画面を消しても位置を記録する（2026-12-10 総司令の指定）
// 裏にいる間の点は iPhone の中にためておき、アプリが表に戻ったときに JS が drain で受け取って走行履歴に入れる
@objc(BgTrackPlugin)
public class BgTrackPlugin: CAPPlugin, CAPBridgedPlugin, CLLocationManagerDelegate {
    public let identifier = "BgTrackPlugin"
    public let jsName = "BgTrack"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "start", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "stop", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "drain", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "status", returnType: CAPPluginReturnPromise)]
    private var lm: CLLocationManager?
    private var buf: [[String: Any]] = []
    private let key = "cockpitBgTrack"
    private var on = false
    private func mgr() -> CLLocationManager {
        if let m = lm { return m }
        let m = CLLocationManager()
        m.delegate = self
        m.desiredAccuracy = kCLLocationAccuracyBest
        m.distanceFilter = 15
        m.activityType = .otherNavigation
        m.pausesLocationUpdatesAutomatically = false
        lm = m
        if let a = UserDefaults.standard.array(forKey: key) as? [[String: Any]] { buf = a }
        return m
    }
    @objc func start(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            let m = self.mgr()
            m.requestAlwaysAuthorization()
            m.allowsBackgroundLocationUpdates = true
            m.showsBackgroundLocationIndicator = true
            m.startUpdatingLocation()
            m.startMonitoringSignificantLocationChanges()
            self.on = true
            call.resolve(["auth": self.authName(m.authorizationStatus)])
        }
    }
    @objc func stop(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            if let m = self.lm { m.stopUpdatingLocation(); m.stopMonitoringSignificantLocationChanges(); m.allowsBackgroundLocationUpdates = false }
            self.on = false
            call.resolve()
        }
    }
    @objc func drain(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            _ = self.mgr()
            let out = self.buf
            self.buf = []
            UserDefaults.standard.removeObject(forKey: self.key)
            call.resolve(["points": out])
        }
    }
    @objc func status(_ call: CAPPluginCall) {
        DispatchQueue.main.async { call.resolve(["on": self.on, "auth": self.authName(self.mgr().authorizationStatus), "buffered": self.buf.count]) }
    }
    private func authName(_ s: CLAuthorizationStatus) -> String {
        switch s { case .authorizedAlways: return "always"; case .authorizedWhenInUse: return "whenInUse"; case .denied: return "denied"; case .restricted: return "restricted"; default: return "notDetermined" }
    }
    public func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        // 表に出ているときは JS の GPS が記録するので、裏にいる間（画面オフを含む）だけためる
        if UIApplication.shared.applicationState == .active { return }
        for l in locations {
            if l.horizontalAccuracy < 0 || l.horizontalAccuracy > 100 { continue }
            buf.append(["t": l.timestamp.timeIntervalSince1970 * 1000, "la": l.coordinate.latitude, "lo": l.coordinate.longitude,
                        "spd": l.speed >= 0 ? l.speed * 3.6 : -1, "hdg": l.course >= 0 ? l.course : -1, "alt": l.altitude, "acc": l.horizontalAccuracy])
        }
        if buf.count > 30000 { buf.removeFirst(buf.count - 30000) }
        UserDefaults.standard.set(buf, forKey: key)
    }
    public func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        notifyListeners("auth", data: ["auth": authName(manager.authorizationStatus)])
    }
}
SWIFT
fi
grep -q "^import CoreLocation" "$AD" || sed -i '' '1s/^/import CoreLocation\n/' "$AD"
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
