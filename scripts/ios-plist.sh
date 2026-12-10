#!/usr/bin/env bash
# 許可の説明文・表示名・全画面表示を Info.plist に入れる（npx cap add ios の後に実行）
set -euo pipefail
P="ios/App/App/Info.plist"
PB=/usr/libexec/PlistBuddy
setkey(){ $PB -c "Set :$1 $2" "$P" 2>/dev/null || $PB -c "Add :$1 $3 $2" "$P"; }
setkey CFBundleDisplayName "Cockpit" string
setkey NSLocationWhenInUseUsageDescription "現在地を地図に表示し、速度・進路の計算とナビの案内に使います。" string
setkey NSLocationAlwaysAndWhenInUseUsageDescription "アプリを起動している間は、裏に回っても画面を消しても移動の記録（走行履歴）を残すために使います。アプリを終了すると止まります。" string
setkey NSLocationAlwaysUsageDescription "アプリを起動している間は、裏に回っても画面を消しても移動の記録（走行履歴）を残すために使います。アプリを終了すると止まります。" string
setkey NSMotionUsageDescription "ジャイロコンパスと姿勢指示器（傾き）の表示に使います。" string
setkey NSMicrophoneUsageDescription "「ナビ、〜」などの声の指示と、洗車記録の音声入力に使います。" string
setkey NSSpeechRecognitionUsageDescription "声の指示を文字にして操作するために使います。" string
setkey NSCameraUsageDescription "行き先の案内状や車の汚れを撮って、住所の読み取りと汚れの解析に使います（写真は端末の中で処理します）。" string
setkey NSPhotoLibraryUsageDescription "選んだ写真から住所を読み取ったり、車の汚れを解析したりするために使います（写真は端末の中で処理します）。" string
setkey ITSAppUsesNonExemptEncryption false bool
setkey UIStatusBarHidden true bool
setkey UIViewControllerBasedStatusBarAppearance false bool
setkey UIRequiresFullScreen true bool
# 飛行機ラジオ（2026-12-09）：画面を消しても読み上げを続けるため、裏での音の再生を許可する
$PB -c "Delete :UIBackgroundModes" "$P" 2>/dev/null || true
$PB -c "Add :UIBackgroundModes array" "$P"
$PB -c "Add :UIBackgroundModes: string audio" "$P"
$PB -c "Add :UIBackgroundModes: string location" "$P"   # 2026-12-10：裏・画面オフでも移動の記録
echo "Info.plist updated"
