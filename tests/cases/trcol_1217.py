import os,asyncio
# 2026-12-17 総司令「空いている道を緑から薄い水色に」：渋滞の画像の緑（順調）を薄い水色に塗り替え、赤（渋滞）はそのまま
from playwright.async_api import async_playwright
import zlib,struct
def png():
  rows=b''
  for y in range(256):
    c=(40,200,60,255) if 100<=y<110 else (230,30,30,255) if 150<=y<160 else (0,0,0,0)
    rows+=b'\x00'+bytes(c)*256
  ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
  return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',256,256,8,6,0,0,0))+ch(b'IDAT',zlib.compress(rows))+ch(b'IEND',b'')
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
PNG=png()   # 緑（順調）の帯と赤（渋滞）の帯
async def main():
  async with async_playwright() as p:
    br=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await br.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'api.tomtom.com' in u and 'flow' in u:return await r.fulfill(body=PNG,content_type='image/png',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({ttKey:'K',trLv:0,ttOrbis:false,ttOrbisFix:1}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(2500)
    r=await pg.evaluate("""(()=>{for(const c of document.querySelectorAll('#map canvas.leaflet-tile')){const g=c.getContext('2d');const a=g.getImageData(10,104,1,1).data,b=g.getImageData(10,154,1,1).data;if(a[3])return[...a,...b]}return null})()""")
    ok=r and r[2]>220 and r[1]>200 and r[0]<200 and r[4]>200 and r[5]<60 and r[6]<60
    print('OK freeLightBlue' if ok else 'NG freeLightBlue %s'%r)
    print('ERR',errs[:3]);await br.close()
asyncio.run(main())
