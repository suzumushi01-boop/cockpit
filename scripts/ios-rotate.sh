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
SWIFT
fi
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
