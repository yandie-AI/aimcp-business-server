"""Optional browser smoke test with Playwright Chromium. No cloud connection."""
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright, expect
import studio


def run(page):
    page.set_default_timeout(5000)
    page.wait_for_selector('#channels button',state='attached')
    page.click('#manual')
    page.fill('#name','模拟公司')
    page.fill('#about','样例')
    page.click('#add')
    page.fill('#items input:nth-of-type(2)','一号')
    page.fill('#items textarea','介绍')
    page.click('#publish')
    expect(page.locator('#msg')).to_contain_text('export-')
    page.click('#next')
    page.click('#cloud')
    expect(page.locator('#msg')).to_contain_text('deploy-')
    page.click('#connect')
    for i in range(6):
        page.locator('#channels button').nth(i).click()
        page.fill('#intro',str(i))
        page.click('#kit')
        expect(page.locator('#msg')).to_contain_text('kit-')
    for i in range(6):
        page.locator('#channels button').nth(i).click()
        assert page.input_value('#intro')==str(i)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d,studio.start(Path(d)) as srv,sync_playwright() as pw:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        try:
            browser=pw.chromium.launch()
            page=browser.new_page()
            page.goto('http://'+srv.addr+'/#'+srv.secret)
            with patch('studio.webbrowser.open'),patch('studio.os.startfile',create=True):
                run(page)
            assert len(list(Path(d).iterdir()))==9
            print('OK: export, cloud kit, six independent channels')
            browser.close()
        finally:
            srv.shutdown()
