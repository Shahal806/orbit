from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium')
 a=b.new_page(viewport={'width':450,'height':790})
 a.route('http://localhost:3591/',lambda r:r.fulfill(content_type='text/html',body=Path('index.html').read_text()))
 a.goto('http://localhost:3591/#desktop')
 a.set_default_timeout(2000)
 a.click('#swatch')
 assert a.input_value('#hexCode')=='#F56A32'
 a.fill('#hexCode','#67BFFE')
 a.press('#hexCode','Enter')
 with a.expect_download() as d:a.click('#writeTint')
 a.click('#resetTint')
 assert a.input_value('#tint')=='#f56a32'
 a.set_input_files('#tintFile',d.value.path())
 a.wait_for_function("document.getElementById('tint').value==='#67bffe'")
 a.set_input_files('#tintFile',dict(name='bad.json',mimeType='application/json',buffer=b'{}'))
 a.wait_for_selector('#colorError:not(:empty)')
 a.keyboard.press('Escape')
 a.click('#theme');a.reload()
 assert a.input_value('#tint')=='#67bffe'
 assert a.get_attribute('#theme','aria-pressed')=='true'
 assert a.is_visible('#pin')

 for w in [340,450,900]:
  a.set_viewport_size({'width':w,'height':420 if w==340 else 790})
  for i in range(8):
   a.click('#switcher');a.locator('nav button').nth(i).click()
   assert a.evaluate('document.documentElement.scrollWidth<=innerWidth'),(w,i)
 print('Color and resize passed')
