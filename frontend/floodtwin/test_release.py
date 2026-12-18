import subprocess,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
proc=subprocess.Popen([sys.executable,'-m','http.server','8183','--bind','127.0.0.1','--directory','dist'],stderr=subprocess.DEVNULL)
try:
 with sync_playwright() as p:
  opts={} if len(sys.argv)<2 else dict(executable_path=sys.argv[1])
  b=p.chromium.launch(**opts,args=['--enable-unsafe-swiftshader','--use-angle=swiftshader','--ignore-gpu-blocklist','--no-proxy-server'])
  for mode,url in [('host','http://127.0.0.1:8183/'),('offline',Path('web/OPEN.html').resolve().as_uri())]:
   errors=[];t=b.new_page(viewport={'width':1360,'height':850})
   t.on('pageerror',lambda e:errors.append(str(e)))
   t.goto(url);t.wait_for_selector('#loading',state='hidden',timeout=60000)
   assert t.locator('#feature option').count()==68
   t.click('#grid')
   t.wait_for_function('document.querySelector("#candidate").options.length===8')
   assert '67.24%' in t.inner_text('#auditStats')
   if mode=='host':t.screenshot(path='docs/Agreement.png')
   t.select_option('#eventChoice','pulse')
   assert '13.57%' in t.inner_text('#auditStats')
   t.select_option('#candidate','P04')
   with t.expect_download() as d:t.click('#fieldExport')
   import json
   assert len(json.load(open(d.value.path()))['features'])==16
   t.click('#auditClose');t.select_option('#storm','era');t.wait_for_function('document.querySelector("#time").textContent.includes("60:00")')
   t.locator('#options input').first.click();t.wait_for_function('document.querySelector("#peak").textContent.includes("2,322")')
   print(mode,t.inner_text('#peak'),errors,flush=True)
   assert not errors
   t.close()
  b.close()
finally:proc.terminate()
