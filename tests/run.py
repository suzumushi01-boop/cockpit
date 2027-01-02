#!/usr/bin/env python3
"""Cockpit Nav 自動検査（模擬応答）。外部の API はすべて模擬に差し替え、実際の通信・APIキー・位置情報は使わない。
使い方：QA_NM=<node_modules> python3 tests/run.py [--out qa-result.json]
結果：JSON（検査ID・BUILD・コミット・各項目の pass/fail/skip・理由・mode=mock）と、標準出力の要約"""
import json, os, re, subprocess, sys, time, datetime, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.join(ROOT, 'tests')
INDEX = os.path.join(ROOT, 'index.html')

# 検査項目：ケースのファイル、名前、出力に含まれるべき正規表現（すべて満たせば合格）
CASES = [
 ('t11', '結露予測の記録（dew）：欠測は判定不能・同じ入力は same', [r"runs \[\(True, 6\), \(True, 0\), \(True, 6\)\]", r"ERR \[\]"]),
 ('t12', 'Honda の取り込み・場所探し・地図・3か月', [r"PUT honda 58 104 \d+", r"立ち寄り（6か所）", r"chip True", r"chip after False", r"ERR \[\]"]),
 ('t14', '気象の記録（wx）：朝の取得・日ごとの欠け・eTag・食い違い保留・注意報', [r"daily-missing", r"'ok': \d+", r"食い違いで送信を保留 1件", r"\('clear', '14'", r"stwarn False", r"ERR \[\]"]),
 ('t15', 'OneDrive 保護の試験（409・412）', [r"すべて合格", r"ERR \[\]"]),
 ('t17', 'ルート比較7分類・小地図を動かす', [r"mini class [^\n]*\bbrowse", r"after back False", r"● 高速優先", r"● 一般道のみ \| 1時間00分", r"guide\? True", r"ERR \[\]"]),
 ('t18', '飛行機の表示（会社名・機種・高度は数字だけ・km/h）', [r"スカイマーク SKY711・737-8001,829 463km/h", r"ANA61・787-8", r"ERR \[\]"]),
 ('t21', '気象の補完（研究用 backfill）', [r"保存できた 1日・保存を保留 0日・失敗 1日", r'"basis": "drive"', r"ERR \[\]"]),
 ('t26', '気象の補完：OneDriveに保存できないときは成功と区別（第039号）', [r"保存できた 0日・保存を保留 0日・失敗 2日", r"OneDriveへの保存が失敗", r"ERR \[\]"]),
 ('t25', '回帰：GPS精度null・形の補間と両方向・分かれ道の残り距離・端末の混在（第039号）', [r"OK acc", r"OK sparse", r"OK offset", r"OK bidir", r"OK forkAhead", r"OK forkPassed", r"OK forkNone", r"OK multi", r"OK single", r"OK miniRoute", r"OK laneRec", r"OK jamPopup", r"OK navKeep", r"ERR \[\]"]),
 ('t27', '回帰：iPhoneが向き-1を返しても、動いた方向で進む（北向きで固まる不具合）', [r"OK neg", r"OK valid", r"ERR \[\]"]),
 ('t31', '渋滞のキーをOneDrive経由でほかの端末へ（承認した端末だけ・初期はオフ）', [r"OK recv", r"OK optout", r"OK defaultOff", r"ERR \[\]"]),
 ('t32', '渋滞の診断：断られた理由を出す（キーは一部分も出さない）・届く窓口へ自動で切り替え', [r"OK reason", r"OK nokey", r"OK nohead", r"OK toOrbis", r"OK lvnote", r"OK back", r"ERR \[\]"]),
 ('t33', '渋滞の段階を地図ごとに選ぶ（ボタンは設定中の地図だけ）', [r"OK miniOnly", r"OK bigLabel", r"OK saved", r"ERR \[\]"]),
 ('t34', '電車：路線図を地図ごとに・いまの区間と次の駅・乗り換えと近くの路線（黄＝遅延・赤＝見合わせ）', [r"OK line", r"OK between", r"OK transfer", r"OK near", r"OK perMap", r"OK bigOn", r"OK miniOff", r"ERR \[\]"]),
 ('t35', '飛行機：航路（出発→到着）の行と、飛んできた航跡', [r"OK route", r"OK lines3", r"OK unknownHidden", r"OK trail", r"ERR \[\]"]),
 ('t36', '重なり：飛行機の名札は重ならない（近い便を優先）・電車の表示と現在地ボタン', [r"OK declutter", r"OK nearFirst", r"OK backClear", r"ERR \[\]"]),
 ('t37', '回帰：ふちまで使う設定では横の48pxの余白を重ねない（アプリ版の横向き）', [r"OK edgeWide", r"OK oldKept", r"ERR \[\]"]),
 ('t38', '回帰：線路と駅が多い場所で路線図が画面を止めない（キャンバスにまとめて描く・変わったときだけ）', [r"OK fewLayers", r"OK fast", r"OK noFreeze", r"ERR \[\]"]),
 ('t39', 'WX TREND：注意の時間帯は線を黄、警戒は赤に塗り替える・風5m/s／突風7m/sで注意', [r"OK rainColored", r"OK humColored", r"OK calmPlain", r"OK strictWind", r"ERR \[\]"]),
 ('t40', '小地図をパネルいっぱいに（横向きは計器を重ね、現在地は計器の下の真ん中）', [r"OK landFull", r"OK portFull", r"ERR \[\]"]),
 ('t41', '回帰：同期失敗で「送りました」と出さない・同時更新は eTag で止めて合わせる・キーごとの更新日時・共有停止とOneDrive上のキー削除の区別（第040号）', [r"OK failMsg", r"OK busyResult", r"OK etag412", r"OK merged", r"OK perKey", r"OK recvNewer", r"OK stopNoRecv", r"OK stopKeepsCloud", r"OK cloudDel", r"OK localKept", r"OK noResurrect", r"ERR \[\]"]),
 ('t42', '起動時の自動検査：10項目・qa/ に共通JSON・正常は無言／異常だけ通知・証跡にキーと位置を入れない・本番に検査用の窓口なし（第040号）', [r"OK noHookProd", r"OK warnNoSignin", r"OK queued", r"OK items", r"OK flushed", r"OK format", r"OK buildPass", r"OK quiet", r"OK noKey", r"OK noPos", r"OK leakGuard", r"OK warnOnFail", r"ERR \[\]"]),
 ('photo_ctx', 'Photo Bridge：搬送先での独立照合（名前・manifest・読み戻しの三者、manifest の形、受領記録、件数、大きい写真は保留）と撮影文脈（端末ごとの経路・GPSの進行方向・駐車・72時間の気象と欠測・未舗装路は承認制で枠だけ）・上書きせず一致確認・失敗はやり直す・自動は停車中だけ（第043・046号）', [r"OK verifyClean", r"OK qaSaved", r"OK onlyNewAreas", r"OK noPosInQa", r"OK instances", r"OK noTime", r"OK route", r"OK perDevice", r"OK gpsHeading", r"OK park", r"OK weather", r"OK osmOffDefault", r"OK timeBand", r"OK sameOnRerun", r"OK differs", r"OK verifyTamper", r"OK badNameNotRead", r"OK manifestShape", r"OK entryShape", r"OK bigBlocked", r"OK warn", r"OK osmBboxOnly", r"OK nearVsOn", r"OK roadUnknown", r"OK retryAfterFail", r"OK skipWhenDone", r"OK autoStopped", r"OK manualBlockedMoving", r"OK interrupt", r"OK resume", r"OK pbWhy", r"OK warnOnce", r"OK photosUntouched", r"ERR \[\]"]),
 ('t43', '時刻の境界値（日本時間）：23:59・0:00・4:59・5:00・5:01 で朝の記録をするか（第045号）', [r"OK boundary", r"ERR \[\]"]),
 ('t44', '本番用の成果物：検査用の窓口を除いて組み立て、実際に起動できる（pages.yml と同じ手順・第048号）', [r"OK build", r"OK smoke", r"ERR \[\]"]),
 ('t45', '回帰：本番配備と自動検査の実行環境（Python・Node・Playwright）が同じ・取り込み失敗で止まる（第049号）', [r"OK python-version", r"OK node-version", r"OK playwright", r"OK noChain", r"OK stopOnFail", r"OK smokeClick", r"OK runner", r"OK noAutoSignin", r"OK noPipeGrepQ", r"ERR \[\]"]),
 ('t46', '画面操作性：SYSTEM START を人と同じ方法で押せる（4つの画面の大きさ・ウェブフォントあり／なし・Chromium と WebKit・第052号）', [r"OK build", r"OK ux", r"ERR \[\]"]),
 ('track_toggle', '航跡を隠してもう一度出しても消えない・隠しても記録は続け、走行の記録も止めない', [r"OK drawn", r"OK hidden", r"OK keepsRecording", r"OK shownAgain", r"OK label", r"ERR \[\]"]),
 ('move_call', '止まった＝GPSの速度0km/hで「Stopped」（加速度では言わない）・動き出し＝加速度で「Moved」・同じ言葉は10秒以内に繰り返さない', [r"OK noStopByAccel", r"OK stoppedByGps", r"OK movedByAccel", r"OK noRepeat10s", r"OK after10s", r"ERR \[\]"]),
 ('stop_nospeed', '回帰：iPhoneが止まって速度を-1で返しても、ほとんど動いていなければ0km/h（Stoppedが言える）・動いていれば移動から計算', [r"OK zeroWhenStill", r"OK fromMove", r"OK useReported", r"ERR \[\]"]),
 ('ac_call', '飛行機のアナウンス：10km以内なら高度に関係なく、便名・航路・機種・見える方向を1便1回（12kmより離れたらまた言う・地上の機は言わない）', [r"OK says10km", r"OK notFarNotGround", r"OK once", r"OK againAfterLeave", r"OK anyAltCompass", r"ERR \[\]"]),
 ('ac_phase_say', '飛び方の読み上げ：近づいた便は飛び方も添え、着陸進入・離陸・待機・やり直しに変わったら一言（くり返さない・小さな変化は読まない）', [r"OK firstWithPhase", r"OK noRepeat", r"OK change", r"OK quietMinor", r"OK introRoute", r"OK changeRoute", r"ERR \[\]"]),
 ('train_line_pick', '電車：並んで走る線は ⇄ で選んで覚える・列車名より線名・向き（A→B）は出さない・次の駅は同じ会社だけ', [r"OK noTrainName", r"OK noDir", r"OK sw", r"OK sameOp", r"OK picked", r"OK sticky", r"OK saved", r"ERR \[\]"]),
 ('fav_import', 'お気に入りの取り込み：ほかのアプリの一覧（名前＋住所）を貼り付けて、分類を選んで登録・見つからない行は残す・重複はとばす', [r"OK parse", r"OK added", r"OK cat", r"OK left", r"OK dup", r"OK saved", r"ERR \[\]"]),
 ('ac_cats', '読み上げる種類：日本航空・全日空・日本のほか・海外・軍用機・国交省の検査機・警察消防ヘリ・軍用ヘリ・そのほかのヘリ・そのほか', [r"OK cats", r"OK filter", r"OK ui", r"OK save", r"ERR \[\]"]),
 ('ac_spots', '飛行機の場所：好きな中心を5か所まで（海外も）・場所ごとの半径と高度・現在地を切って高松だけ読み上げ', [r"OK added", r"OK said", r"OK altFilter", r"OK radius", r"OK dir", r"OK here", r"OK max5", r"ERR \[\]"]),
 ('signals', '信号：地図に🚦と信号のある横断歩道🚶（拡大時）・歩くときは進む向きの信号までの距離・ON/OFF', [r"OK markers", r"OK ped", r"OK next", r"OK off", r"OK sigMapTab", r"OK sigCenter", r"OK sigCache", r"OK sigRemark", r"OK sigHtml", r"OK sigWorker", r"ERR \[\]"]),
 ('bg_track', '裏・画面オフの間の移動：iPhone でためた点を走行履歴と OneDrive の記録に入れる（精度の悪い点・止まっている間のぶれは落とす）', [r"OK ingest", r"OK dist", r"OK saved", r"OK odLog", r"OK empty", r"OK setting", r"ERR \[\]"]),
 ('train_bar', '電車モード：速さと運行は地図のいちばん上（それぞれ表示/非表示）・向きの矢印はいちばん下・一斉に音を消す/出す', [r"OK layout", r"OK spdOff", r"OK bothOff", r"OK bothOn", r"OK mute", r"OK unmute", r"ERR \[\]"]),
 ('ac_radio', '飛行機ラジオ：縦向き・徒歩モードでも飛行機を声で読む・止めると縦向きの自動オフに戻る', [r"OK offSilent", r"OK label", r"OK portraitSays", r"OK playback", r"OK off", r"ERR \[\]"]),
 ('ac_voice_levels', '飛行機の声の3段階（詳細・普通・最小）とボタンでの切り替え', [r"OK detailIntro", r"OK detailMinor", r"OK detailAgain", r"OK minNoIntro", r"OK minHold", r"OK button", r"ERR \[\]"]),
 ('mini_align', '回帰：横向きで小地図をパネルいっぱいに敷いても、ベクトル地図と航跡・目印（Leaflet）の中心がずれない（走行履歴が海に浮かない）', [r"OK landscapeAligned", r"OK portraitAligned", r"ERR \[\]"]),
 ('map_bases', '地図の種類の追加（航空写真・地形〔色別標高＋陰影〕・夜〔黒地〕・明治の低湿地）：順に切り替えて正しいタイルを読み、出典を出す', [r"OK cycleAll", r"OK tiles", r"OK attribution", r"OK darkClass", r"ERR \[\]"]),
 ('map_clean', '地図「すっきり」（明るい灰色の地・白い道路・細い道の名前と小さな目印は出さない）と「ネイビー」（紺の地に建物の形・白い文字）：実際の Liberty の層で確かめる', [r"OK colors", r"OK lessClutter", r"OK railNotWhite", r"OK navy", r"OK inCycle", r"ERR \[\]"]),
 ('layout_one', '画面の分け方：縦向き・横向きそれぞれで2画面（大地図＋小地図）か1画面（大地図だけ）を選べて、向きごとに覚える', [r"OK portraitTwo", r"OK portraitOne", r"OK landscapeKeepsOwn", r"OK landscapeOne", r"OK remembered", r"ERR \[\]"]),
 ('navi1_1227', '丸いMENU（計器の回転つまみ風・走行中は声と大きなボタンだけ）・地図レイヤーを1回で開く🗂（雨雲・渋滞・ハザードなどのチェック一覧）', [r"OK layerPop", r"OK roundMenu", r"OK driveFull", r"OK homeNoListen", r"OK portraitSide", r"ERR \[\]"]),
 ('range_1227', 'スライダー：指で動かすと値が変わる（iPhoneでスクロールに取られて固まる対策）', [r"OK rangeDrag", r"ERR \[\]"]),
 ('ice_1229', '気温・結露カードに路面凍結（上の帯・見出し・凡例）', [r"OK iceBand", r"ERR \[\]"]),
 ('mvmap_1229', '2画面：選んでいる地図に移動の帯・置かない場所は地図ごと・マークの位置は縦横別々', [r"OK barOnMini", r"OK tgSwitch", r"OK longNoSwitch", r"OK tapBig", r"OK oriPos", r"ERR \[\]"]),
 ('rs5_1229', '目的地を選ぶと5つのルート候補・出発時刻・所要時間グラフ・ICの変更・道をつかんでずらす・選んだ道で案内', [r"OK five", r"OK corridor", r"OK hwIC", r"OK slider", r"OK graph", r"OK depart", r"OK anyTime", r"OK icChange", r"OK dragRoad", r"OK rate", r"OK start", r"OK arrive", r"OK memRoute", r"OK walkCard", r"ERR \[\]", r"OK stickyGo"]),
 ('satnudge_1229', '縦2画面で🛰️が⏫＋−⏬に隠れない（MENUと同じく自動でずらす）・🛑一時停止は踏切注意の隣', [r"OK sat375", r"OK sat402", r"OK stpNext", r"ERR \[\]"]),
 ('dr_1230', '高速を走っている間は近くの一般道に騙されない（過去の走行で道の種類を決める）・トンネルは速さとジャイロ（案内の道に沿って）で推測', [r"OK hwLock", r"OK manualHw", r"OK tunnelDR", r"ERR \[\]"]),
 ('crab_1230', '方位GYROでもコンパスのずれ（クルマの中で数十度）をGPSの進む向きで直す（右の地図のカニ走り）', [r"OK gyroFix", r"OK courseFix", r"ERR \[\]"]),
 ('navc_1230', '案内中のカード：次の曲がり角・残りkm・約○分・○:○○着・渋滞・🔄再探索（地図の上のまん中に小さく）', [r"OK card", r"OK cardOpen", r"ERR \[\]"]),
 ('favmenu_1230', 'MENUの「★ お気に入り一覧」で、お気に入り地点の一覧が直接開く・初めの並びで「目的地・★」の隣', [r"OK favNext", r"OK favOpen", r"ERR \[\]"]),
 ('menu2_1230', '2画面：小地図にも MENU（丸いメニューが開く）・上の MENU ボタンを右端から左へ（2画面ボタンの左）', [r"OK miniMenu", r"OK menuLeft", r"OK narrowFits", r"ERR \[\]"]),
 ('onetouch_1230', '小地図は自分がまん中・現在地ボタンで縮尺を変えない・渋滞の問いかけは小さく・🔄ワンタッチのリルート・ボタンの表示を一般道／高速／自由で分ける', [r"OK miniCenter", r"OK backKeepsZoom", r"OK smallCard", r"OK rrOneTouch", r"OK profiles", r"ERR \[\]"]),
 ('mm_1230', '道に合わせる（案内の道・遠ければ寄せない）・向きは10秒さかのぼって・トンネルではiPhoneの位置を使わず推測し、出口でGPSに戻る', [r"OK longBase", r"OK routeSnap", r"OK noFarSnap", r"OK tunnelIgnore", r"OK tunnelExit", r"ERR \[\]"]),
 ('diaglog_1231', 'MENUに「🩺 診断と記録」「🔋 電池モード」・声の「メモ ○○」「記録して」で状態を覚える（取り消し可）・GitHubの課題を中身入りで開く・声で「強化モード」', [r"OK inMenu", r"OK voiceMemo", r"OK undo", r"OK sheet", r"OK github", r"OK power", r"ERR \[\]"]),
 ('vfree_1231', '声のフリーワード：「大きな地図の方を航空地図と道路、施設表示にして」など、地図・種類・施設・雨雲・向きをまとめて・「くろちゃんに送って」で記録をコピー', [r"OK bigAerialPoi", r"OK miniMulti", r"OK poiOff", r"OK plainBase", r"OK sendCopy", r"ERR \[\]"]),
 ('overlap_1231', '案内中：🔄・🛣が⏫＋−⏬に隠れない・案内カードの上にボタンが乗らない・✕が押せる（縦横・2画面・iPad）', [r"OK noOverlap"]),
 ('xwbtn_1231', '大地図の右の大きな🚸・🛑：押す＝登録、直後は取消、近くに印があれば消す（戻せる）・声で「この一時停止を消して」「横断歩道なかった」「取り消し」', [r"OK tapRegUndo", r"OK delRestore", r"OK voice", r"OK bigRight", r"ERR \[\]"]),
 ('ico_1231', '🧩 地図のアイコン：大地図・小地図ごとに絵を押して出す⇄隠す（端末ごと・送り込み可）・運転に要る物だけ／全部出す', [r"OK inMenu", r"OK perMap", r"OK minAll", r"OK fab", r"OK noPageDrag", r"OK sameAsYellow", r"OK tapNotCancelled", r"OK miniClone", r"ERR \[\]"]),
 ('outdoor_1231', '🎣 釣り・⛰ 登山モード：施設の組を出し、登山ナビ（近い順・電波の公式マップ・無線）・声で電波を記録／取り消し・やめたら施設の選び方を戻す', [r"OK mtnMode", r"OK assistant", r"OK sigVoice", r"OK fishMode", r"OK restore", r"ERR \[\]"]),
 ('ultra_1231', '🔋 究極節約：声で入る・黒い画面・通信を止める・📍で1回だけ位置を取る・やめると戻る', [r"OK ultraOn", r"OK oneFix", r"OK ultraOff", r"ERR \[\]"]),
 ('quota_1231', '保存場所：答え合わせの予報は500KBまで・足りない時は減らして気象の記録を入れる', [r"OK fcvCap", r"ERR \[\]"]),
 ('xwrev_1231', '📍 印の場所の確認（候補→確定）・進行方向の道の上の印だけ知らせる（曲がった先・交わる道の印は言わない）', [r"OK onPath", r"OK noTurnAlert", r"OK xwDir", r"OK rotForCrossing", r"OK reviewFlow", r"OK restore", r"ERR \[\]"]),
 ('atc_0101', '🎧 管制の無線で、9空港の LiveATC のリンクが出る・もう一度押すと隠れる', [r"OK atc", r"OK atcMenu", r"ERR \[\]"]),
 ('pagelock_0101', '移動モードのアイコンを動かしてもページが動かない・ボタンは少しの指ずれで押せる・ページがずれたら戻す', [r"OK mvStop", r"OK btnTap", r"OK unscroll", r"OK noDrag", r"ERR \[\]"]),
 ('wide_0101', '道幅の広い道を優先：国道の割合が高く曲がりの少ない道を選ぶ・1.3倍より遅い道は選ばない・設定にある', [r"OK widePick", r"OK notSlow", r"OK chk", r"ERR \[\]"]),
 ('laykey_0101', 'マークの位置と表示・非表示を、縦1・縦2・横1・横2画面ごとに別々に覚えて入れ替える', [r"OK swap", r"OK trainHide", r"OK icoDev", r"ERR \[\]"]),
 ('offline_0101', '圏外対応：ルートのまわりの地図の枚数・圏外で淡色の地図と札・戻ったら元に・保存した範囲の外で知らせる', [r"OK tiles", r"OK offMode", r"OK outSay", r"OK ui", r"OK multi", r"OK offBtn", r"OK rsFab", r"ERR \[\]"]),
 ('lane_0101', '車線の案内：右折専用レーンは片側2車線以上だけ・車線減少は進む線の上だけ・片側1車線で右折レーンのない信号は右折待ちに注意', [r"OK rightOnly2", r"OK dropAhead", r"OK noRightLane", r"ERR \[\]"]),
 ('lnu_0101', '🛣 車線の記録：声で4種類と消す・記録どおりに案内（向きが逆なら言わない）・右折レーンありとここは言わないで注意を消す', [r"OK voice", r"OK record", r"OK muteRl", r"OK ui", r"OK sync", r"OK merge", r"ERR \[\]"]),
 ('review_0102', '日別の振り返り：前の回の予報で答え合わせを補う・その日の流れ／理由／予報／洗車メモの文章・OneDrive の review に md と json', [r"OK prevRuns", r"OK story", r"OK why", r"OK odReview", r"ERR \[\]"]),
 ('nv_0102', 'かんたん画面：右／下のバー・道の記録（横断歩道・一時停止・右折レーン）・モード・すべての機能・前の画面に戻す', [r"OK shell land", r"OK rec land", r"OK all land", r"OK disp land", r"OK btn land", r"OK voice land", r"OK custom land", r"OK dev land", r"OK mode land", r"OK classic land", r"OK switch land", r"OK onetap land", r"OK shell port", r"OK noOverlap", r"OK rec port", r"OK all port", r"OK disp port", r"OK btn port", r"OK voice port", r"OK custom port", r"OK dev port", r"OK mode port", r"OK classic port", r"OK switch port", r"OK onetap port", r"ERR \[\]"]),
 ('nvroute_0102', 'ルート検索（かんたん画面）：経由地（お気に入り・地図の真ん中・並べ替え）・使いたい道・経由地を通って案内・声で経由地を追加', [r"OK picker", r"OK via4", r"OK voice", r"ERR \[\]"]),
 ('store_0102', '大きな保存場所（IndexedDB）：大きな記録を写す（元は消さない）・以後はそちらへ・元が変わったら写し直す・片付けは2回押し', [r"OK copy", r"OK persist", r"OK recopy", r"OK clean", r"ERR \[\]"]),
 ('sky_1229', '空と路面：雲の高さ・雲底・霧・凍結・雷・突風（声で知らせる）・案内中のルートの天気（6か所）', [r"OK skyNow", r"OK routeWx", r"ERR \[\]"]),
 ('devmode_1229', '開発モード：ガイド・中身を章ごとに整形して見る/探す・設定をJSONで見る（キーは出さない）・ボタン位置を数字で', [r"OK guide", r"OK srcView", r"OK cfgView", r"OK posEdit", r"OK fmt", r"ERR \[\]"]),
 ('mvalign_1229', 'マークを動かすと近い端へ吸い付く・重なるとお団子に並ぶ・整列で全部を端へ等間隔に・置かない場所を避ける', [r"OK snapEdge", r"OK alignAll", r"OK nogo", r"ERR \[\]"]),
 ('devpush_1229', '端末の枠を10台追加（⑧〜⑰：名前・機種・インストール版/Web版）・ほかの端末へ設定を送る→相手が受け入れる/断る', [r"OK slots10", r"OK pushAsk", r"ERR \[\]"]),
 ('washchk_1228', '洗車をチェックで記録：部位・洗浄・コーティング（そのほかは名前を入力）・前回の選び方を覚える・丸いMENUから開く', [r"OK washChk", r"OK washPhoto", r"OK saveVisible", r"ERR \[\]"]),
 ('menuhit_1228', 'MENU のボタンが ＋− などに隠れず押せる（縦2画面・横2画面・横1画面）', [r"OK menuHit", r"ERR \[\]"]),
 ('vlabel_1228', '地図が回っても地名などの文字は画面に対してまっすぐ（道に沿う文字・記号の向きはそのまま）', [r"OK labelUpright", r"ERR \[\]"]),
 ('fsx_1227', 'iPhone：全画面のとき上の段を✕の分だけ右へ・全画面が外れたら次のタップで戻す（上下の黒い帯をなくす）', [r"OK fsRe", r"OK lampFit", r"ERR \[\]"]),
 ('xwvoice_1227', '声で🚸・🛑一時停止：常時は呼びかけなしで「ここ横断歩道」等・話し始めの2秒前の位置・「登録しました」・10秒以内の取り消し・25m以内は登録済み・「横断歩道」だけ／ふつうの会話／アプリ自身の声では登録しない・一時停止は同じ向きのときだけ知らせる', [r"OK voiceReg", r"OK stopWarn", r"OK stopToggle", r"ERR \[\]"]),
 ('roadfix_1227', '読み上げで「この先」を「このさき」・車線は進む向きの数で（反対側を知らせない）・🚸 今の横断歩道をすぐ登録（4秒前の位置・取り消せる）', [r"OK yomiSaki", r"OK laneDir", r"OK xwQuick", r"OK laneOnce", r"ERR \[\]"]),
 ('regdone_1227', '目的地の★登録：打った名前・種類が消えない・登録したら「✅ 登録しました」と一覧・地図のボタン', [r"OK regKeep", r"ERR \[\]"]),
 ('maplook_1227', '検索結果・お気に入りの「🗺 地図で見る」：その場所へ地図を動かし📍とカード（ここへ案内など）・「一覧に戻る」で元の画面', [r"OK mapLook", r"ERR \[\]"]),
 ('favmap_1227', 'お気に入り地点：地図に出す地点を種類と★の数で絞る（一覧はそのまま）', [r"OK mapFilter", r"ERR \[\]"]),
 ('favsort_1227', 'お気に入り地点：距離順／あいうえお順の切り替え（覚える）・登録と取り込みを一覧の上の「＋ 地点を登録・取り込む」に', [r"OK sortDist", r"OK sortAiueo", r"OK toolsTop", r"OK yomiSort", r"OK starSort", r"ERR \[\]"]),
 ('pastenm_1227', '写真・貼り付けから行き先：「店名　住所」の行は、その店名で候補に出す（前は住所だけになっていた）', [r"OK parseNames", r"OK findNames", r"OK addrOnly", r"OK clearBtn", r"ERR \[\]"]),
 ('lgstuck_1226', '走行記録の送信：同じ1時間が3回断られたらその時間だけ飛ばして次を送る・自動検査に断られた理由（HTTPの番号）を出す', [r"OK skipBad", r"OK whyShown", r"ERR \[\]"]),
 ('histaddr_1226', '走行履歴の一覧に起点・終点の住所（覚える）・0kmの記録はボタンでまとめて隠す/出す・説明を上・ボタンを下', [r"OK zeroHidden", r"OK listAddr", r"OK zeroToggle", r"OK addrCached", r"OK wideText", r"ERR \[\]"]),
 ('frmap_1226', 'フライトレコーダーに地図（いつもの地図の種類から選べる・覚える・有料枠は除く）・S/G・起点と終点の住所（1回取ったら覚える）', [r"OK mapShown", r"OK addr", r"OK baseSwitch", r"OK dotMoves", r"OK addrCached", r"OK backToList", r"ERR \[\]"]),
 ('hdgdiag_1226', '画面の診断に向きの元（方位の元・地図の回転・GPSの向き・動いた向き・TRK・コンパス）を出す', [r"OK hdgDiag", r"ERR \[\]"]),
 ('vport_1225', '縦画面でも、声で話しかけたあと（90秒）は返事を声で出す・🔊/🔇は今の状態を出す', [r"OK portSilent", r"OK talkSpeaks", r"OK muteIcon", r"ERR \[\]"]),
 ('gcancel_1225', '案内の中止：札の右上の✕（2回押しで中止・再開ボタン）・声で「案内をやめて」・「キャンセル」だけなら確かめる・「案内を再開」・✕に「設定中」が重ならない・❎が🎤と🔊に重ならない', [r"OK btnShown", r"OK btnClear", r"OK aquaClear", r"OK btnTwoTap", r"OK btnResume", r"OK voiceStop", r"OK voiceAsk", r"OK voiceResume", r"ERR \[\]"]),
 ('vconf_1225', '声：行き先は「クルマでN分先の〇〇にご案内します。いいですか？」と確かめる（いいえ等は探さない・OK/お願いでも案内・いちばん近い候補から・次で別候補・分は道のりから/無理なら距離・返事が無ければ案内しない）', [r"OK noNotSearch", r"OK nearestFirst", r"OK noAgain", r"OK nextCand", r"OK moreRequest", r"OK yesGo", r"OK cvsConfirmDist", r"OK noAnswerNoGo", r"ERR \[\]"]),
 ('fcv_1225', '予報の答え合わせ：8・16・24・36時間前の予報をグラフに（雨・風の線、結露の帯）・MSM の過去の回で補う・日ごとのレポートを OneDrive に（なぜ当たり・外れたか）', [r"OK msmFetch", r"OK leadLines", r"OK dewStrips", r"OK odPath", r"OK reportMd", r"OK reportWhy", r"OK reportJson", r"OK review", r"ERR \[\]"]),
 ('vdiag_1225', '声：聞き取れずに終わったら理由を画面に出す・🎤と「声で操作」は本来のタップ', [r"OK whyQuiet", r"OK whyNoVoice", r"OK whyErr", r"OK heard", r"OK nativeTap", r"ERR \[\]"]),
 ('wxsplit_1225', 'WX TREND の雨・風を「雨」と「風」の2枚に（前から雨を出していた人は風も出たまま）', [r"OK keepWind", r"OK noForce", r"ERR \[\]"]),
 ('pat20_1225', '表示パターンを①〜⑳の20個に（⑳に覚えて呼び出せる・同期も20個まで）', [r"OK twenty", r"OK save20", r"ERR \[\]"]),
 ('guestod_1225', 'ゲスト版（OneDrive を使わない）では、起動の自動検査で「OneDriveの認証状態に異常」と出さない（見送り）。本番は今までどおり確かめる', [r"OK guestSkip", r"OK ownerCheck", r"ERR \[\]"]),
 ('gsp_1225', '国土地理院の写真を OneDrive で共有：交差点で拡大した所の周り（z16〜18）を包みにして置く・二度置かない・毎日はじめて開いたときにほかの端末の包みを取り込む・60日より古い包みは消す・Esri/Google は置かない', [r"OK upload", r"OK noDup", r"OK download", r"OK oldDeleted", r"OK oncePerDay", r"OK gsiOnly", r"OK setting", r"ERR \[\]"]),
 ('tilesw_1225', '地図の画像をためる（tile-sw.js）：国土地理院・OpenFreeMap・中継の Esri/Google の画像だけためて次から使う・アプリ本体や問い合わせはためない', [r"OK tiles", r"OK notApp", r"ERR \[\]"]),
 ('jz_1225', '交差点の手前だけ自動で詳細表示（緩めた形）：案内中は曲がる所すべて・案内なしは信号のある交差点の300m手前で写真（Esri→Google→国土地理院・残り1割で次へ）に拡大・100m過ぎたら元に戻す・戻した直後20秒は切り替えない・時速10km以下は戻さない・続くときはそのまま次へ・案内終了で戻す・使い切りでも止まらない・オンオフ', [r"OK farNo", r"OK nearOn", r"OK keepUntil100", r"OK backAfter", r"OK cooldown", r"OK everyTurn", r"OK slowKeep", r"OK quota", r"OK stopBack", r"OK fallSafe", r"OK chain", r"OK freeSig", r"OK onoff", r"ERR \[\]"]),
 ('boot_1225', '起動：60日をすぎた記録に欠けた点があっても止まらない・起動中に縮尺が変わっても止まらない（どの地図・z20・重ね表示ぜんぶ）・止まったらスタート画面に理由を出す', [r"OK booted", r"OK keptGood", r"OK showErr", r"OK bootAllBases", r"ERR \[\]"]),
 ('esri_1224', 'Esri の航空写真：設定でオンの本番だけ「写真くっきり（Esri）」・写真は中継から（z19）・Powered by Esri の表示・無料分を使い切ったら（429）国土地理院の写真くっきりに自動で切り替え', [r"OK esriStyle", r"OK attribution", r"OK setting", r"OK fallLimit", r"ERR \[\]"]),
 ('satg_1224', '写真くっきり：写真を少し暗く・くっきり、道は半透明の線（黒の薄い縁）、文字は白に黒ふち、z20まで寄れる、写真の明るさ・道の濃さを設定で変えられる', [r"OK candidate", r"OK style", r"OK zoom20", r"OK slider", r"OK roadToggle", r"ERR \[\]"]),
 ('tap_1224', '画面の感度：指が少しずれても（16pxまで）ボタンは1回だけ押される・大きくずれたら押さない・長押しは今までどおり', [r"OK still", r"OK wobble", r"OK swipe", r"OK longHold", r"OK loaded", r"ERR \[\]"]),
 ('gocard_1224', '🚀 出発カード：よく行く目的地を回数順に・今出たら何時に着く（過去の運行）・着くころの目的地の雨（目的地の座標だけ）・高速と下道は押したときだけ測る・★からも開ける', [r"OK order", r"OK arrive", r"OK rain", r"OK noGoogle", r"OK wxDestOnly", r"OK noHist", r"OK measure", r"OK fromFav", r"OK inMenu", r"ERR \[\]"]),
 ('menumap_1224', '自分で並べたメニューに「地図」の見出しが無いとき、一度だけ「その他」に戻す（ほかに置いたボタンはそのまま・隠したものは出す）', [r"OK added", r"OK unhid", r"OK once", r"OK ui", r"ERR \[\]"]),
 ('mapx_1224', '地図に重ねる：🏢建物・施設の名前（向きで起き上がる）・🛣通り名（逆さにしない）・OFF で文字が消える・🗾行政区分の線とタップで囲む（都道府県/市区町村/町丁目・広さ）・⭕距離の円（つまみ・＋−）・⛰起伏（陰影/色＋陰影・濃さ）', [r"OK bnames", r"OK bnZoomOut", r"OK bnUpright", r"OK street", r"OK offClears", r"OK admin", r"OK adminLevel", r"OK adminRound", r"OK circle", r"OK circleOff", r"OK relief", r"OK inMenu", r"ERR \[\]"]),
 ('trkkeep_1224', '走行履歴：古い走行も点線のままずっと残す（60日で一覧から消えても線は間引いて残す）・🧹 点線だけ消す／全部消す（記録は残し、元に戻せる）', [r"OK purgeKeepsLine", r"OK oldShown", r"OK foreverDotted", r"OK resetDot", r"OK resetAll", r"OK everOff", r"OK inMenu", r"ERR \[\]"]),
 ('past_drive', '過去の走行：大地図・小地図それぞれで ON/OFF・7日以内＝緑の実線／1か月以内＝緑の点線／1年以内＝薄い青・縦向きは残さない・2台分を OneDrive の月別ファイルで合わせる（間引いて送り、古い走行は残す）', [r"OK ageStyles", r"OK toggleBigOnly", r"OK toggleMini", r"OK mergeDevices", r"OK noRecPortrait", r"OK uploadSimplified", r"OK readOthers", r"OK noResend", r"ERR \[\]"]),
 ('layout_cfg', '渋滞の「オフ」も同じ切り替えで選べる・上の帯のボタン1回で1画面／2画面・1画面と2画面それぞれで縮尺・地図の種類・渋滞の段階を覚えて戻す', [r"OK trafficOff", r"OK headerToggle", r"OK perLayout", r"OK remembered", r"ERR \[\]"]),
 ('land_inset', 'iPhoneアプリの横向き：縦向きの上下余白（安全領域）が残ってずれないよう、横向きでは上下余白を使わない（ブラウザ版は変えない）', [r"OK appShrunk", r"OK appPortrait", r"OK appLandscape", r"OK appBack", r"OK webUntouched", r"ERR \[\]"]),
 ('map_cool', '標準の地図：建物などのオレンジをやめて薄い青・緑の基調・道路は国道＝赤／県道＝緑／高速＝深緑で太め／有料（自動車専用）＝青／ほか＝黄色・鉄道は JR＝黒白の入れ違い／私鉄＝細い黒線に短い枝', [r"OK noOrange", r"OK blueGreen", r"OK waterKept", r"OK standardUses", r"OK roadColors", r"OK railSymbols", r"ERR \[\]"]),
 ('walk_mode', '徒歩モード：ボタンで切替・歩く道で道案内・車向けの声は止める・歩いた距離と歩数・縦向きでも歩いた道を残す（紫系）・縦向きでも上の帯に収まる', [r"OK headerFits", r"OK toggleOn", r"OK walkZoom", r"OK voicePortrait", r"OK recPortrait", r"OK walkColor", r"OK footRoute", r"OK carVoiceOff", r"OK backToCar", r"OK remembered", r"ERR \[\]"]),
 ('t22', '風の時刻バーの出し消し', [r"shown True", r"after x False False", r"after on True", r"ERR \[\]"]),
 ('t24', 'TomTom 渋滞込み比較・迂回の提案と切替・通信復旧で失敗回数を戻す', [r"渋滞を評価できたのは\d+本", r"failAfter 0", r"ask この先で渋滞", r"after True", r"ERR \[\]"]),
 ('power_save', '節電：止まって3分でGPSを低い精度で間引く（揺れ・移動ですぐ戻す）・裏に回ったらセンサーを止める・充電なしで止まって5分なら画面5%（揺れですぐ戻す）', [r"OK gps3min", r"OK gpsLowAcc", r"OK gpsWake", r"OK bgSensors", r"OK dim5min", r"OK dimWake", r"ERR \[\]"]),
 ('wx_diary', '気象日誌：過去の日を1日ずつ保存（今日以降は残さない・場所は約1km）・文章で残して検索・よく似た日・年月日で呼び出してグラフ表示・今に戻る', [r"OK savePastOnly", r"OK text", r"OK dewText", r"OK localStore", r"OK placeRounded", r"OK search", r"OK similar", r"OK showDay", r"OK searchUi", r"OK backToNow", r"OK noOverwrite", r"OK oneDrive", r"OK pullOther", r"ERR \[\]"]),
 ('dirt_lab', '汚れの画像解析（試験）：EXIF の撮影日時だけ読む・清浄基準からの画像差分指数・基準なし/ピンぼけ/反射/濡れは保留・走行中は解析しない・写真のあいだの天気・OneDrive には数値と文章だけ', [r"OK exifTime", r"OK baseOnlyDry", r"OK holdNoBase", r"OK baseline", r"OK cleanLow", r"OK dirtyHigh", r"OK holdBlur", r"OK holdGlare", r"OK holdWet", r"OK noImage", r"OK noWhileMoving", r"OK intervalWx", r"OK oneDrive", r"OK screen", r"ERR \[\]"]),
 ('dest_photo', '写真から行き先：文字から住所・店名・電話を取り出す・住所で地図を探す・徒歩/電車/バス/クルマの行き方と交通費の目安・乗換アプリへのリンク・駐車場の候補（私有は除く）・燃費とガソリン単価を覚える', [r"OK parse", r"OK parse2", r"OK found", r"OK howTable", r"OK noPrivatePark", r"OK transitLinks", r"OK fuelEdit", r"OK railTable", r"ERR \[\]"]),
 ('poi_layer', '地図の施設：前のコンビニ設定の引き継ぎ・ジャンル／チェーンの判定・表示・チェーンを外す・全部OFF', [r"OK migrate", r"OK classify", r"OK draw", r"OK query", r"OK chainOff", r"OK off", r"ERR \[\]"]),
 ('pin_fav', '地点の★お気に入り登録：縦画面で、押した直後の同じタップが書きかわった選択欄・ボタンに届かない（選択の窓が何十回も開く不具合）・登録できる', [r"OK noGhost", r"OK saved", r"ERR \[\]"]),
 ('fix_1207b', '12/7のまとめ2：天気ボタンを消す・Hey Cockpitで会話開始／終わりで終了・聞き取りゆれ・走行線のぶれ除去・メニューをクルマ／徒歩／電車に・WXの順番と凡例・飛行機の範囲と高度・ヘリ判定', [r"OK wxBtnGone", r"OK voiceSession", r"OK despike", r"OK menuSplit", r"OK wxOrder", r"OK wxLegend", r"OK acRange", r"ERR \[\]"]),
 ('fx_1207', 'おすすめ機能：ON/OFFボタン・声で施設を探す（チェーン名/種類名）・雨雲接近の判定・洗車おすすめ日・ルート沿いの施設だけ・施設タップで案内', [r"OK toggle", r"OK vpoiFind", r"OK rainNext", r"OK washPick", r"OK underPick", r"OK washTwo", r"OK along", r"OK tap", r"ERR \[\]"]),
 ('ac_label_1208', '飛行機の文字：白で読みやすく・高度は数字だけ（5000m以上は緑、2000m以上はオレンジ）', [r"OK acLabel", r"OK noBand", r"OK acSpeak", r"OK acColor", r"ERR \[\]"]),
 ('orig_1208', '出発地を選んでルートを下見（クルマ・徒歩・電車）・今いる場所に戻す／電車モードの節電（駅が遠い間だけ）と電池の減り方', [r"OK origSet", r"OK prevCar", r"OK prevWalk", r"OK prevTrain", r"OK origClr", r"OK trEco", r"ERR \[\]"]),
 ('ac_place_1213', '飛行機の読み上げで、真下の市町村（何県何市あたり）も言う', [r"OK acPlace", r"ERR \[\]"]),
 ('fb_1214', '空港の発着（羽田・成田）：遅れ・欠航を出発/到着で、日本航空・全日空・その他×国内線・国際線をチェックで', [r"OK fbList", r"OK fbBoth", r"OK fbFilter", r"ERR \[\]"]),
 ('snd_1215', '音のコース（フル・ライト・無音、ライトの中身を選べる）・🔇強制音消し・徒歩／電車の文字だけ', [r"OK course", r"OK mute", r"OK txtOnly", r"ERR \[\]"]),
 ('sgname_1215', '信号に交差点名（青枠の札・同じ名前は1つ）・横長の信号の絵も選べる', [r"OK sgName", r"OK sgStyle", r"ERR \[\]"]),
 ('meas_1215', '2点間の距離（直線・道なり・それぞれの海抜と差）・住所の横に海抜', [r"OK measure", r"OK measOff", r"ERR \[\]"]),
 ('rail2_1215', '路線図を地上の鉄道／地下鉄で出し入れ・クルマのページからも・乗り方の一覧はボタンの位置から下へ', [r"OK railKind", r"OK modeDrop", r"OK modeDropL", r"ERR \[\]"]),
 ('sky_1215', '空タブをどの乗り方でも表示・声の詳しさを直接選ぶ・📡に飛行機の取得状況', [r"OK skyTab2", r"OK acvDirect", r"OK acStatus", r"ERR \[\]"]),
 ('accat_1215', '設定を開いたままでも、飛行機の種類の画面が設定の下に隠れない・報道の種類', [r"OK accatTop", r"ERR \[\]"]),
 ('wind_alt_1216', '風速を1・5・8・12・16・20・25・30m/sの9色に（地図の風の線・左下・凡例）・左上の海抜は地図の標高（押すとGPS）', [r"OK windColor", r"OK altDem", r"OK windLA", r"ERR \[\]"]),
 ('favgo_1216', 'お気に入りの専用画面から 案内・編集 が効く', [r"OK favGo", r"ERR \[\]"]),
 ('acempty_1216', '中継が0機を返したら別の取得先も試す・重ねるから飛行機と空港を空タブへ', [r"OK acEmptyNext", r"OK layNoSky", r"ERR \[\]"]),
 ('aqua_1216', '水槽モード（時刻・気温・飛行機・字幕だけ、もう一度で元どおり）・表示パターン①〜⑩', [r"OK aquaNoPlaceholder", r"OK aquaMute", r"OK aquaSubHide", r"OK aquaOneByOne", r"OK aqua", r"OK aquaSub", r"OK aquaLay", r"OK pattern", r"ERR \[\]"]),
 ('acdiag_1216', '飛行機の取得先が全部だめなとき、📡にどこがだめだったかを出す（OpenSkyの空の答えは失敗扱い）', [r"OK acDiag", r"ERR \[\]"]),
 ('sync3_1217', '3台の同期：パターン①〜⑩・各端末の今の設定・歩き道を足し合わせ。キーは入れない。設定は押したときだけ取り込む', [r"OK upA", r"OK noKeyInDevs", r"OK downB", r"OK importDev", r"OK bothPats", r"ERR \[\]"]),
('setgq_1221', '検索エンジン・本番とゲスト版の欄は「設定」に（検索で「本番」「Google」で出る）・目的地の画面からも開ける', [r"OK find 本番",r"OK find Google",r"OK find 検索エンジン",r"OK openFromDest",r"ERR \[\]"]),
('xwmute_1221', '🔕 横断歩道のアラートを止める登録（知らせの中のボタン・長押しで付け外し・踏切は止めない）／制限速度の目安（生活道路30・一般道60・高速100）／縮尺は1回1/6', [r"OK muteFromAlert",r"OK lcNotMuted",r"OK pinUnmute",r"OK limEst",r"OK zoomStep",r"ERR \[\]"]),
('gmore_1221', 'Google の部品を追加：空気・花粉・時差（レポート）／ストリートビュー・空からの動画は押したときだけ／何分で行ける範囲を塗る／走行記録を道路に合わせる（2回押す）／住所→位置は Google から／Google の地図はオンのときだけ候補に／ゲストは自分のキーで直接', [r"OK airPollenTz",r"OK quotaKinds",r"OK svAerial",r"OK isochrone",r"OK snap",r"OK geocode",r"OK tilesOn",r"OK tilesOff",r"OK guestDirect",r"ERR \[\]"]),
('garc_1221', '調べた結果のアーカイブ：検索・レポートの2回目は Google に問い合わせない／🔄で新しく／Google を使わない設定でも見られる／運行予定から一覧で見る／開き直しても残る', [r"OK searchArc",r"OK reportArc",r"OK arcWhenOff",r"OK arcList",r"OK persist",r"ERR \[\]"]),
('plan_1221', '運行予定：クルマ・公共交通機関の予定を作る／レポートで到着予想・途中と近くの人気店・人気スポット・イベント会場（Google は種類ごとに上限・同じ問い合わせは使い回す）／通勤経路の遅延／残り回数の表と月替わり／ゲストは自分のキーで別に数える', [r"OK carPlan",r"OK carReport",r"OK quotaTable",r"OK cached",r"OK ptPlan",r"OK limit",r"OK guestOwn",r"ERR \[\]"]),
('guest_1221', 'ゲスト版：初めての端末はゲスト・本番のデータを読まない書かない／OneDrive・Google を使わない・自分のキーで上限まで／本番はパスワード（違うと入れない）・本番⇄ゲストの切り替え／月替わりの表示', [r"OK newGuest",r"OK oldOwner",r"OK isolate",r"OK guestFree",r"OK guestOwn",r"OK wrongPass",r"OK toOwner",r"OK ownerNeedPass",r"OK ownerGoogle",r"OK toGuest",r"ERR \[\]"]),
('gplace_1221', 'Google 検索（中継・毎月1,000回で止める）：結果に電話番号・営業中、上に残り回数（消せる）、OFFや中継にキーが無いときは無料の検索', [r"OK google",r"OK noKeyFree",r"ERR \[\]"]),
('vkuk_1223', '地図「くっきり」：白い地に色を絞った見やすい地図（道は縁取りなし・建物に影）。地図の候補を絞った端末にも一度だけ足す。道路・水・緑・建物など31色を設定で1つずつ変えられ、すぐ描き直す・元に戻せる', [r"OK candidate",r"OK style",r"OK colorLive",r"OK reset",r"ERR \[\]"]),
 ('menu3_1223', 'メニュー3段：1段目＝道路・鉄道…、2段目＝見出し、3段目＝選んだ見出しの項目だけ。見出しはタブごとに覚える・項目は今までどおり動く・「メニュー 3段/2段」で戻せる', [r"OK three",r"OK switch",r"OK setting",r"OK remember",r"OK works",r"OK back2",r"ERR \[\]"]),
 ('zbxmv_1223', '🚧で動かした大地図の縮尺ボタンが、少したっても上か下に飛ばない・開き直しても残る', [r"OK stays",r"OK kept",r"ERR \[\]"]),
 ('hist_1222', '過去の運行：目的地ナビで着いたら目的地（★ごと）に50回まで残す・祝日/振替/国民の休日/年末年始/お盆を休日に・k近傍で「ふつう」「混んだ日」と早い時間帯・出発地が違う回は使わない・運行予定の一覧とレポートに出す', [r"OK holidays",r"OK record",r"OK skip",r"OK cap50",r"OK predict",r"OK origin",r"OK planRow",r"OK report",r"ERR \[\]"]),
 ('toll_1222', '高速と下道：運行予定の保存時・ナビ開始時に Google で高速（時間・ETC料金）と下道（時間・渋滞）を測り、時間の値打ちでおすすめ。下道が渋滞なら出発をずらした時も測る。アーカイブで回数を節約・5km未満は測らない・OFF。出口の比べっこ（手前で降りると安い）', [r"OK buttons",r"OK planCmp",r"OK planRow",r"OK report",r"OK value",r"OK nearSkip",r"OK navCmp",r"OK pay",r"OK exits",r"OK off",r"ERR \[\]"]),
 ('pfdins_1222', '左の計器（速度テープ・姿勢指示器・高度テープ・方位テープ）をそれぞれオンオフ（隠しても他はずれない）・🚧の移動モードで場所を変えられる（大きさそのまま・覚える・元に戻せる）', [r"OK shown",r"OK inMenu",r"OK hideOne",r"OK hideAll",r"OK moved",r"OK kept",r"OK reset",r"OK longPress",r"OK resize",r"OK handleHidden",r"ERR \[\]"]),
 ('rlsch_1221', '鉄道：首都圏の路線の全体図（地上・地下鉄・全部）から路線を選び、その路線の停車駅だけを順番に並べる（他の路線の駅が混ざらない）・今いる駅を黄色・押した駅の周りへ・端末に覚える／戻るのマークも動かせる', [r"OK overview",r"OK typeTabs",r"OK schOrder",r"OK noMix",r"OK schJump",r"OK cached",r"OK vbackMove",r"ERR \[\]"]),
('voice_1221', '声：はい、コックピット→どうしましたか？／目的地→施設名・住所・電話番号で検索→番号で選んで案内／設定の変更→飛行機の音・地図の種類・縮尺／○○を探して', [r"OK wakeAsk",r"OK destPick",r"OK setCmd",r"OK freeSearch",r"OK vNum",r"ERR \[\]"]),
('sat_1221', '🛰 ISS・気象衛星・明るい人工衛星を地図に（TLE を中継から・ケプラー＋J2 で位置計算）／押したものだけ／ISSが高い空に来たら声', [r"OK satMath",r"OK satToggle",r"OK satOff",r"ERR \[\]"]),
('sun_1221', '西日の声は晴れのときだけ／🌗昼夜（夜の地域と日の出・日の入りの線）のON/OFF／お気に入りをCSV（ジャンル・名前・住所・電話番号・備考）から登録', [r"OK sunnyOnly",r"OK dayNight",r"OK csvImport",r"ERR \[\]"]),
('marks_1221', '地図の上のマーク：🈁・🛰️は🈁の下・❎・絵を変えられる・🚧長押しで動かす／歩行者信号は交差点に1つ／縮尺は0.5段ずつ', [r"OK icons",r"OK icoCustom",r"OK mover",r"OK moverReset",r"OK zoomHalf",r"OK pedOne",r"ERR \[\]"]),
('xwroad_1221', '横断歩道・踏切：今の道の直進方向だけ・1か所1回（約100m手前）・曲がってから知らせる・ナビ中はルートの先（曲がった先も）／🚸の後付け登録と表示ON/OFF／走行履歴の線の色・種類・太さ・定義', [r"OK straightOnly",r"OK oncePerSpot",r"OK turnThenSay",r"OK navTurn",r"OK userAdd",r"OK showToggle",r"OK pastDef",r"ERR \[\]"]),
('splitbar_1219', '真ん中のつまみで大地図と小地図の大きさを変える（縦・横）／地図ごとの🛰️で地図の種類／お気に入りは💜／方向板の輪をタップで隠し、🌏で戻す', [r"OK dragP",r"OK satMini",r"OK satBig",r"OK roseTap",r"OK dragL",r"ERR \[\]"]),
('onepane_1219', '2画面→1画面：小地図を選んでいたら、1画面の大地図を小地図の表示（縮尺・地図の種類など）にする／2画面に戻すと前の大地図／大地図を選んでいたら今まで通り', [r"OK oneFromMini",r"OK backTo2",r"OK oneFromBig",r"ERR \[\]"]),
('dev5_1221', '端末を5台に：④iPad ⑤iPhone16Pro赤 を追加／ほかの端末の行で名前とボタンが重ならない（縦・横・iPad）', [r"OK five 390",r"OK noOverlap 390",r"OK five 844",r"OK noOverlap 844",r"OK five 1024",r"OK noOverlap 1024",r"ERR \[\]"]),
('dev3_1218', '3台：①iPhone16Pro ②iPhone11Pro黒 ③iPhone11Pro赤 から選び、台ごとの設定を覚える／ほかの台からメニュー・画面の大きさ・飛行機の案内・声・全部を写す（キーは写さない）／元に戻す', [r"OK askPick",r"OK pick",r"OK impMenu",r"OK impAc",r"OK impScr",r"OK impVoice",r"OK impAll",r"OK undo",r"ERR \[\]"]),
('xwstage_1218', '横断歩道：信号機の40m以内は「信号のない横断歩道」と言わない／知らせるのは約100m手前の1回だけ（2026-12-21 に3回から変更）', [r"OK sigNear",r"OK stages",r"OK skipFar",r"ERR \[\]"]),
('lcprio_1218', '声の優先：飛行機の読み上げはナビ・速度コール・横断歩道で止まり、その間は始まらない／踏切の手前で知らせる（ON/OFF）', [r"OK lcLoad",r"OK lcAlert",r"OK lcOff",r"OK acStopByNav",r"OK acWait",r"OK acStopBySpd",r"ERR \[\]"]),
('mapcalm_1218', '地図：おだやか（細い道を薄い水色／薄い緑・国道は赤のまま、標準も残す）・航空写真＋道路・地図ボタンの候補を設定で選ぶ', [r"OK calmAqua",r"OK photoAqua",r"OK photoFirst",r"OK photoKeep",r"OK stdKept",r"OK bselList",r"OK cand3",r"OK cycle",r"OK keepOne",r"OK all",r"OK calmMint",r"ERR \[\]"]),
('setfit_1218', '設定：上の部屋・感覚のボタンは固定せず中身と一緒に流れ、縦でも横でも中身が見える', [r"PASS"]),
('acold_1218', '飛行機：取得先が一時的に0機のときは15分以内の前のデータを出し「◯分前のデータ」と表示・15分を過ぎたら消す', [r"OK keepOld", r"OK dropOld", r"ERR \[\]"]),
('acview_1218', '飛行機：地図を動かして見ている所の飛行機も取って出す（見ている所の飛行機 ON/OFF）', [r"OK viewFetch", r"ERR \[\]"]),
('rosehup_1218', '方向板（大）：ON／HDG UPのときだけ／OFF・水槽モードでは現在地に小さな青い矢印', [r"OK roseCycle", r"OK roseHup", r"OK aquaArrow", r"ERR \[\]"]),
('voices_1217', '声：アプリでは iPhone の声の一覧から選ぶ（高音質を先に）・ナビと飛行機で声・高さ・速さを別々に', [r"OK nativeList", r"OK perRole", r"ERR \[\]"]),
('actype_1217', '飛行機を機種でしぼる（777・787・A350など）・地図の表示にもかけるかを選べる', [r"OK tyKeys", r"OK tyFilter", r"ERR \[\]"]),
('accatsolo_1217', '読み上げる飛行機の種類：すべて読み上げない・行ごとに「これだけ」', [r"OK soloNews", r"OK none", r"OK all", r"ERR \[\]"]),
('acqueue_1217', '飛行機の読み上げは前の声の後ろに並べる（途中で切らない）・ナビの案内は割り込む・溜まりすぎたら見送る', [r"OK acQueued", r"OK navFlush", r"OK acSkipStale", r"ERR \[\]"]),
('trquick_1217', '電車：経路を選ぶボタンを自分のメニューにも・枠のパターン名から選ぶ・いつもの時間と場所のパターンに⭐・路線図の問い合わせを軽く', [r"OK menuMig", r"OK starFirst", r"OK rlMembers", r"ERR \[\]"]),
('odkey_1217', '公共交通オープンデータのキー：独立した画面・電車の枠のボタンから入れる・設定の検索で見つかる', [r"OK keyFromPanel", r"OK keyInSettings", r"ERR \[\]"]),
('oddelay_1217', '電車：鉄道comが止まっているときは公共交通オープンデータの運行情報で遅延を出す', [r"OK odSmall", r"OK odBig", r"ERR \[\]"]),
('trpedit_1217', '電車のパターン：空から作る・この経路を直す（同じパターンに上書き）', [r"OK newEmpty", r"OK editOverwrite", r"ERR \[\]"]),
('patundo_1217', '表示パターン：上書き・呼び出し・取り込みを「↶ 元に戻す」で戻せる', [r"OK undoSave", r"OK undoLoad", r"ERR \[\]"]),
('trnow_1217', '電車：前の駅→次の駅・乗換案内の文字（スクショ・共有）を読んで経路と予定時刻に・遅延の配信元が止まったら公式の運行情報を開く', [r"OK parseShot", r"OK parseShare", r"OK pasteRoute", r"OK pasteBtn", r"OK jrLink", r"ERR \[\]"]),
('acsubw_1217', '飛行機：受信状況のボタンは短く（詳しくは押すと）・字幕の場所 上の地図／下の地図／両方', [r"OK acstShort", r"OK subwCycle", r"OK subMini", r"ERR \[\]"]),
('trsel_1217', '鉄道：経路を選ぶボタン（パターン一覧・その他）・選ぶと地図と表示もそのパターンに・名前の変更・増やす・消す（2回押し）', [r"OK selList", r"OK pickNoView", r"OK pickView", r"OK editPats", r"ERR \[\]"]),
('trcol_1217', '渋滞：空いている道（緑）を薄い水色に塗り替え、渋滞の赤はそのまま', [r"OK freeLightBlue", r"ERR \[\]"]),
('menued_1217', 'メニューの編集：矢印で順番を変えると一覧も動く・グループの端でとなりへ・名前と置き場所で並べ替え', [r"OK placeOrder", r"OK arrowMoves", r"OK crossGroup", r"OK nameSort", r"ERR \[\]"]),
('menu_1216', 'メニューを 道路・鉄道・飛行機・天気・その他 に・全機能一覧から自由に並べ替え（タブ・グループ・ボタン）・前の並びにも戻せる', [r"OK menuDefault", r"OK menuEdit", r"OK menuReset", r"ERR \[\]"]),
 ('acpersist_1216', '飛行機：前回のデータを起動時に出す・固まった取得を打ち切る・地図の範囲は15000kmまで', [r"OK acKeep", r"OK acRestore", r"OK acTimeout", r"OK acRange15000", r"ERR \[\]"]),
('aclab_1216', '広い縮尺でも飛行機の便名・高度を小さい字で（線の先）・2画面では字を小さく', [r"OK acSmDetail", r"OK acSmallLabel", r"ERR \[\]"]),
 ('ui2_1215', 'メニュー②：設定は画面の半分（もう半分は地図）・大きなボタン・感覚ごとの見方・お気に入りは専用の画面', [r"OK setHalf", r"OK setSense", r"OK favSheet", r"ERR \[\]"]),
 ('ui1_1215', 'メニュー①：上に乗り方［🚗🚶🚃📻］、下は［乗り方］［重ねる］［地図］［設定］、◀▶は1ページずつ', [r"OK modeSeg", r"OK layPage", r"OK moved", r"OK pageStep", r"ERR \[\]"]),
 ('xwalk_1215', '信号のない横断歩道の手前で声と文字の注意（オンオフ）・歩行者信号の表示／非表示', [r"OK xwLoad", r"OK xwAlert", r"OK xwOff", r"OK sigPed", r"ERR \[\]"]),
 ('house_upright_1215', '住宅の地図もベクトル地図（道路名が逆さまにならない）・「戻る」が縮尺ボタンに重ならない', [r"OK houseVec", r"OK vbackFree", r"ERR \[\]"]),
 ('zbtn_1215', '大地図・小地図それぞれの左下に縮尺の －／＋（縦横どちらでも見える）', [r"OK zoomBtns", r"OK zoomPort", r"OK zoomTrain", r"ERR \[\]"]),
 ('snowtc_1215', '積雪（気象庁の解析積雪深）と台風（位置・予報円・暴風域・強風域）を地図に重ねる', [r"OK snow", r"OK typhoon", r"OK tcOff", r"ERR \[\]"]),
 ('reg_1215', '規制（30km・通行止め・高さ幅重さ・Uターン禁止など）を地図に重ねる。ヴェゼルが通れない高さは赤', [r"OK regDraw", r"OK regOff", r"ERR \[\]"]),
 ('rc_1215', 'ルート条件（有料・高速・フェリーなし、距離優先）・話す前の合図・目的地の方向線', [r"OK rcParam", r"OK rcOsrm", r"OK dLine", r"OK preChime", r"ERR \[\]"]),
 ('set_1215', '設定を6つの部屋に整理・検索窓・すぐ切り替え（元のボタンと同じ動き）', [r"OK setRooms", r"OK setSearch", r"OK setProxy", r"ERR \[\]"]),
 ('boot_ver', 'スタート画面に版（Ver. 年.月.日 時:分）を表示（重なるロゴは出さない）', [r"OK bootVer", r"OK startVer", r"OK bootGone", r"ERR \[\]"]),
 ('bus_rose_1213', '方向板を小地図にも・大小それぞれON/OFF／バス停を徒歩（最初ON）とクルマ（最初OFF）で切り替え', [r"OK roseMini", r"OK roseToggle", r"OK busWalk", r"OK busWalkOff", r"OK busCarDefault", r"ERR \[\]"]),
 ('road_1212', '住所と道路名の表示（ON/OFF）・この先の車線減少と右折専用レーンを手前で知らせる（止まっていても表示）', [r"OK addr", r"OK name", r"OK lane", r"OK toggle", r"OK brwAddr", r"ERR \[\]"]),
 ('trp_1207', '電車の経路とパターン：乗換駅の欄が増える・保存と帰り・乗換/寄り道の知らせ・寝過ごし・パターンの提案・見合わせの代わりの行き方・Pの取り消し・WXの表示選択', [r"OK routeSheet", r"OK notify", r"OK missed", r"OK suggest", r"OK alt", r"OK parkUndo", r"OK wxPick", r"ERR \[\]"]),
 ('train_1207', '電車モード：遅延情報が止まらない・小さい枠↔詳しい枠・降りる駅のお知らせ・地下の推定／飛行機の地図範囲と読み上げ範囲', [r"OK delayTimeout", r"OK compact", r"OK goal", r"OK underground", r"OK acDisp", r"OK seat", r"ERR \[\]"]),
 ('fix_1207', '12/7のまとめ：上の帯が入りきらないときもMENU等のボタンを画面に残す・横向きの位置を手で調整・同じ道の走行線は1本にまとめる・WXの警戒は6時間以内・飛行機の航路をadsbdbでも探す・飛行機のコーナーを「空」タブに', [r"OK menuVisible", r"OK riseKept", r"OK lampJa", r"OK topbar", r"OK noOverlap", r"OK favQuick", r"OK labelUpright", r"OK favUpright", r"OK adjust", r"OK adjReset", r"OK pastDedup", r"OK wx6h", r"OK acRoute2", r"OK acNoRepeat", r"OK skyTab", r"ERR \[\]"]),
 ('t47', '飛行機の飛び方の推定（着陸進入・離陸・待機・着陸やり直し・上昇・降下・巡航・旋回）。離陸しただけの便を着陸やり直しにしない', [r"OK app", r"OK dep", r"OK hold", r"OK ga", r"OK depTr", r"OK depNoGnd", r"OK desc", r"OK cruise", r"OK turn", r"OK gnd", r"ERR \[\]"]),
]

def swallowed():
    # 回帰（第039号）：行コメントの後ろにコードが続いて、コードがコメントに飲み込まれていないか
    bad = []
    for n, l in enumerate(open(INDEX, encoding='utf-8'), 1):
        if re.search(r"   // [^\n]*[\u3000-\u9fff）][A-Za-z_$][A-Za-z0-9_$.]*(\(|=|;)", l): bad.append(str(n))
    return ('PASS' if not bad else 'FAIL'), ('行 ' + ', '.join(bad)) if bad else ''

def syntax():
    s = open(INDEX, encoding='utf-8').read()
    js = re.findall(r'<script(?: type="text/x-cnmain" id="cnmain")?>([\s\S]*?)</script>', s)
    src = 'let B="";process.stdin.on("data",d=>B+=d).on("end",()=>{const J=JSON.parse(B),bad=[];J.forEach((x,i)=>{try{new Function(x)}catch(e){bad.push(i+": "+e.message)}});console.log(JSON.stringify(bad))})'
    r = subprocess.run(['node', '-e', src], input=json.dumps(js), capture_output=True, text=True)
    bad = json.loads(r.stdout or '["node failed"]')
    return ('PASS' if not bad else 'FAIL'), '; '.join(bad)

def registry_check():
    # 並行開発の回帰（第040号）：検査ファイルと登録一覧が1対1か（番号の重複・登録漏れ・ファイルなし）
    ids = [c[0] for c in CASES]
    files = sorted(f[:-3] for f in os.listdir(os.path.join(QA, 'cases')) if f.endswith('.py'))
    dup = sorted({i for i in ids if ids.count(i) > 1})
    bad = (['重複: ' + ','.join(dup)] if dup else []) + (['未登録: ' + ','.join(sorted(set(files) - set(ids)))] if set(files) - set(ids) else []) + (['ファイルなし: ' + ','.join(sorted(set(ids) - set(files)))] if set(ids) - set(files) else [])
    return ('PASS' if not bad else 'FAIL'), '; '.join(bad)


def env_check():
    # 回帰（第049号・PR #97 から移植）：本番配備（pages.yml）と自動検査（qa.yml）で Python と playwright の版が同じか。版が違うと配備の直前に初めて落ちる
    def pick(f):
        t = open(os.path.join(ROOT, '.github', 'workflows', f), encoding='utf-8').read()
        return re.findall(r"python-version:\s*'?([\d.]+)'?", t), re.findall(r'playwright==([\d.]+)', t)
    (qpy, qpw), (dpy, dpw) = pick('qa.yml'), pick('pages.yml')
    bad = []
    if not dpy: bad.append('pages.yml で Python の版を決めていない')
    elif set(dpy) != set(qpy): bad.append(f'Python：検査 {qpy}・配備 {dpy}')
    if dpw and set(dpw) != set(qpw): bad.append(f'playwright：検査 {qpw}・配備 {dpw}')
    return ('PASS' if not bad else 'FAIL'), '; '.join(bad)

def strip_check():
    # 第040号：本番配備では自動検査専用の窓口を取り除ける（取り除いても構文が壊れない）
    import tempfile
    out = os.path.join(tempfile.mkdtemp(), 'index.html')
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'strip_qa.py'), INDEX, out, '0' * 40], capture_output=True, text=True)
    if r.returncode: return 'FAIL', (r.stdout + r.stderr).strip()
    s = open(out, encoding='utf-8').read()
    bad = [w for w in ('window.__qa', 'window.__odTest', 'QA:BEGIN') if w in s]
    if "COMMIT='" + '0' * 40 + "'" not in s: bad.append('COMMIT を埋め込めない')
    js = re.findall(r'<script(?: type="text/x-cnmain" id="cnmain")?>([\s\S]*?)</script>', s)
    src = 'let B="";process.stdin.on("data",d=>B+=d).on("end",()=>{const J=JSON.parse(B),bad=[];J.forEach((x,i)=>{try{new Function(x)}catch(e){bad.push(i+": "+e.message)}});console.log(JSON.stringify(bad))})'
    q = subprocess.run(['node', '-e', src], input=json.dumps(js), capture_output=True, text=True)
    bad += json.loads(q.stdout or '["node failed"]')
    return ('PASS' if not bad else 'FAIL'), '; '.join(bad)

def build_check(base_ref):
    s = open(INDEX, encoding='utf-8').read()
    m = re.search(r"const BUILD='(\d+)'", s); cur = m.group(1) if m else None
    if not base_ref: return cur, 'SKIP', '比べる元がない'
    try:
        old = subprocess.run(['git', 'show', f'{base_ref}:index.html'], capture_output=True, text=True, cwd=ROOT).stdout
        o = re.search(r"const BUILD='(\d+)'", old); ob = o.group(1) if o else None
    except Exception as e:
        return cur, 'BLOCKED', str(e)
    if s == old: return cur, 'SKIP', 'index.html は変わっていない'
    return cur, ('PASS' if cur and ob and int(cur) > int(ob) else 'FAIL'), f'元 {ob} → {cur}（index.html を変えたら BUILD を上げる）'

def main():
    out = 'qa-result.json'
    if '--out' in sys.argv: out = sys.argv[sys.argv.index('--out') + 1]
    if '--merge' in sys.argv: return merge(sys.argv[sys.argv.index('--merge') + 1:], out)
    # 2026-12-24 総司令「自動検査、長いよね」：QA_SHARD=i/n で n 台に分けて同時に流す（i 番目の台は i, i+n, i+2n… 番目の試験だけ）。静的な確認は 0 番の台だけ
    sh = os.environ.get('QA_SHARD');si, sn = (int(x) for x in sh.split('/')) if sh else (0, 1)
    base = os.environ.get('QA_BASE')
    env = dict(os.environ, QA_INDEX=INDEX, QA_DIR=QA, QA_OUT=os.environ.get('QA_OUT', '/tmp'))
    items = []
    t0 = time.time()
    if si == 0:
     r, why = syntax(); items.append({'name': 'JavaScript の構文', 'result': r, 'why': why, 'mode': 'static', 'required': True, 'ms': int((time.time() - t0) * 1000)})
     r, why = swallowed(); items.append({'name': '回帰：コメントにコードが飲み込まれていない', 'result': r, 'why': why, 'mode': 'static', 'ms': 0, 'required': True})
     r, why = registry_check(); items.append({'name': '検査の登録一覧とファイルが1対1（重複なし）', 'result': r, 'why': why, 'mode': 'static', 'ms': 0, 'required': True})
     r, why = env_check(); items.append({'name': '回帰：本番配備と自動検査で Python・playwright の版が同じ（第049号）', 'result': r, 'why': why, 'mode': 'static', 'ms': 0, 'required': True})
     r, why = strip_check(); items.append({'name': '本番配備で検査用の窓口を取り除ける', 'result': r, 'why': why, 'mode': 'static', 'ms': 0, 'required': True})
     build, r, why = build_check(base); items.append({'name': 'BUILD の更新', 'result': r, 'why': why, 'mode': 'static', 'ms': 0})
    else: build = re.search(r"const BUILD='(\d+)'", open(INDEX, encoding='utf-8').read()).group(1)
    only = os.environ.get('QA_ONLY', '').split(',') if os.environ.get('QA_ONLY') else None
    for ci, (f, name, pats) in enumerate(CASES):
        if ci % sn != si: continue
        if only and f not in only: items.append({'name': name, 'case': f, 'result': 'SKIP', 'why': '今回は対象外', 'mode': 'mock', 'required': True}); continue
        t0 = time.time();tries = 0
        while True:
          tries += 1
          try:
            p = subprocess.run([sys.executable, os.path.join(QA, 'cases', f + '.py')], capture_output=True, text=True, env=env, timeout=240)
            break
          except subprocess.TimeoutExpired as te:
            partial = (te.stdout or b'') if isinstance(te.stdout, bytes) else (te.stdout or '')
            partial = partial.decode('utf-8', 'replace') if isinstance(partial, bytes) else partial
            if tries < 2: continue   # ブラウザの起動が止まることがあるので、時間切れのときだけ1回やり直す（やり直したことは記録する）
            p = None; break
        try:
            if p is None: raise subprocess.TimeoutExpired('case', 240)
            txt = p.stdout + p.stderr
            miss = [x for x in pats if not re.search(x, txt)]
            res = 'PASS' if p.returncode == 0 and not miss else 'FAIL'
            why = '' if res == 'PASS' else ('終了コード %d・' % p.returncode if p.returncode else '') + ('見つからない: ' + ' / '.join(miss) if miss else '') + '\n' + txt[-1500:]
        except subprocess.TimeoutExpired:
            res, why = 'BLOCKED', '時間切れ（240秒×2回）\n' + (partial or '')[-1500:]
        items.append({'name': name, 'case': f, 'result': res, 'why': (('（時間切れのため1回やり直し）' if tries > 1 else '') + why).strip(), 'mode': 'mock', 'required': True, 'tries': tries, 'ms': int((time.time() - t0) * 1000)})
    return report(items, build, out, sh)

def merge(files, out):
    # 分けて流した結果を1つにまとめる。どの台の結果にも無い試験は BLOCKED（台が止まった・結果が上がらなかった）
    items, build, got = [], None, {}
    for fn in files:
        try: J = json.load(open(fn, encoding='utf-8'))
        except Exception as e: items.append({'name': f'結果ファイル {os.path.basename(fn)}', 'result': 'BLOCKED', 'why': str(e), 'mode': 'static', 'required': True, 'ms': 0}); continue
        build = build or J.get('build')
        for i in J.get('items', []):
            if i.get('case'): got[i['case']] = i
            else: items.append(i)
    if not any(i['name'] == 'JavaScript の構文' for i in items): items.append({'name': '静的な確認（0番の台）', 'result': 'BLOCKED', 'why': '0番の台の結果がない', 'mode': 'static', 'required': True, 'ms': 0})
    for f, name, pats in CASES:
        items.append(got.get(f) or {'name': name, 'case': f, 'result': 'BLOCKED', 'why': 'この試験を流した台の結果がない（時間切れ・途中で止まった）', 'mode': 'mock', 'required': True, 'ms': 0})
    return report(items, build, out, None)

def report(items, build, out, sh):
    commit = os.environ.get('GITHUB_SHA') or subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    STATES = ('PASS', 'FAIL', 'BLOCKED', 'SKIP', 'HUMAN_REQUIRED')
    rep = {'app': 'cockpit-nav-qa', 'ver': 1, 'states': list(STATES), 'id': 'ci-' + hashlib.sha1((commit + at).encode()).hexdigest()[:10], 'kind': 'ci', 'build': build, 'commit': commit,
           'at': at, 'apiCalls': {'live': 0}, 'summary': {k: sum(1 for i in items if i['result'] == k) for k in STATES}, 'items': items}
    json.dump(rep, open(out, 'w'), ensure_ascii=False, indent=1)
    icon = {'PASS': '◯ PASS', 'FAIL': '✕ FAIL', 'BLOCKED': '？ BLOCKED', 'SKIP': '－ SKIP', 'HUMAN_REQUIRED': '👤 HUMAN_REQUIRED'}
    lines = [f"## 自動検査（模擬応答）BUILD {build}" + (f"（分担 {sh}）" if sh else ''), '', '・'.join(f"{k} {rep['summary'][k]}" for k in STATES), '', '| 結果 | 項目 | 時間 |', '|---|---|---|']
    for i in items: lines.append(f"| {icon[i['result']]} | {i['name']} | {i.get('ms', 0) / 1000:.0f}秒 |")
    bad = [i for i in items if i['result'] in ('FAIL', 'BLOCKED') or (i.get('required') and i['result'] in ('SKIP', 'HUMAN_REQUIRED'))]   # 必須の HUMAN_REQUIRED も合格にしない（第046号）
    if bad:
        lines += ['', '<details><summary>不合格・判定不能の詳細</summary>', '']
        for i in bad: lines += [f"**{i['name']}**", '```', i['why'][-1200:], '```']
        lines += ['</details>']
    lines += ['', '実際の通信・APIキー・位置情報は使っていません（すべて模擬応答）。必須の項目が FAIL・BLOCKED・SKIP のときは不合格です。']
    open(os.path.splitext(out)[0] + '.md', 'w').write('\n'.join(lines))
    print('\n'.join(lines))
    code = 1 if bad or not any(i['result'] == 'PASS' for i in items if i.get('case')) else 0
    if sh: return 0   # 分担の台は結果を出すだけ。合否はまとめる係（--merge）が決める
    sys.exit(code)   # 必須の試験が失敗・実行されなかったら不合格

if __name__ == '__main__':
    main()
