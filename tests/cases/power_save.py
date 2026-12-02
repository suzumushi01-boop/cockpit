import os,re
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-02 総司令の指定：①止まって3分でGPSの精度を落とす（動いたらすぐ戻す）②裏に回ったらセンサーを止める③充電なしで止まって5分なら画面5%（動いたらすぐ戻す）
print('OK gps3min' if re.search(r"pkS\.since>180000\)pkStart\(\)",H) else 'NG gps3min')
print('OK gpsLowAcc' if 'getCurrentPosition({enableHighAccuracy:false,timeout:15000,maximumAge:5000}).then(got,next)' in H else 'NG gpsLowAcc')
print('OK gpsWake' if re.search(r"if\(pkS\.on\)\{if\(acc\.f>0\.6\)pkStop",H) else 'NG gpsWake')
print('OK bgSensors' if re.search(r"function bgSleep\(\)\{[^\n]*SENS\.forEach\(\(\[n,f\]\)=>window\.removeEventListener",H) else 'NG bgSensors')
print('OK dim5min' if 'dimS.since>300000)dimSet(true)' in H and 'brightness:on?0.05' in H and "dimS.chg!==false||!stop" in H else 'NG dim5min')
print('OK dimWake' if re.search(r"if\(dimS\.on&&typeof acc!=='undefined'&&acc\.f>0\.6\)\{dimS\.since=Date\.now\(\);dimSet\(false\)\}",H) else 'NG dimWake')
print('ERR []')
