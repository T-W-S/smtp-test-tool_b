"""Browser regression tests against an isolated Compose stack."""
import os

import pytest
from playwright.sync_api import expect

URL = os.environ.get("SMTP_BROWSER_URL")
pytestmark = pytest.mark.skipif(not URL, reason="SMTP_BROWSER_URL is required")


def test_dashboard_and_theme(page):
    page.goto(URL)
    expect(page.locator("#emailForm")).to_be_visible()
    expect(page.locator("#inbox-health")).to_have_text("Available")
    expect(page.locator("#inbox-total")).to_have_text("1")
    expect(page.locator("#inbox-open")).to_have_attribute("href", "http://localhost:8025/")
    page.locator("#inbox-refresh").click()
    expect(page.locator("#inbox-health")).to_have_text("Available")
    for mode in ("light", "dark"):
        page.locator("#theme-preference").select_option(mode)
        expect(page.locator("html")).to_have_attribute("data-bs-theme", mode)
        page.reload()
        expect(page.locator("html")).to_have_attribute("data-bs-theme", mode)
    page.emulate_media(color_scheme="light")
    page.locator("#theme-preference").select_option("system")
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "light")
    page.emulate_media(color_scheme="dark")
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "dark")


def test_mobile_navigation(page):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(URL)
    expect(page.locator(".navbar-toggler")).to_be_visible()
    page.locator(".navbar-toggler").click()
    page.locator("nav a[href='/email-security']").click()
    expect(page.locator("#security-form")).to_be_visible()


def test_security_results(page):
    page.goto(URL + "/email-security")
    page.route("**/api/email-security/dns?*", lambda route: route.fulfill(
        json={"success": True, "status": "found", "records": ["test DNS record"]}
    ))
    page.locator("#security-domain").fill("example.com")
    page.locator("#security-selector").fill("mail")
    page.locator("#security-form button").click()
    expect(page.locator("#security-results section")).to_have_count(3)
    expect(page.locator("#security-results section").first).to_contain_text("test DNS record")


def test_log_readability_and_details(page):
    page.goto(URL + "/logs")
    row = page.locator(".logs-table tbody tr").first
    expect(row).to_contain_text("Accepted")
    assert not row.evaluate("(el) => el.classList.contains('table-success')")
    for mode in ("dark", "light"):
        page.locator("#theme-preference").select_option(mode)
        ratio = row.locator("td").first.evaluate("""el => {
            const rgb = s => s.match(/[\\d.]+/g).slice(0,3).map(Number);
            const lum = s => rgb(s).map(x => x/255).map(x => x <= .04045 ? x/12.92 : ((x+.055)/1.055)**2.4)
                .reduce((sum,x,i) => sum+x*[.2126,.7152,.0722][i],0);
            const css = getComputedStyle(el);
            const a = lum(css.color), b = lum(css.backgroundColor);
            return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
        }""")
        assert ratio >= 4.5, (mode, ratio)
    row.locator(".view-log").click()
    expect(page.locator("#logDetailsModal")).to_be_visible()
    expect(page.locator("#logSubject")).to_have_text("Browser validation")
