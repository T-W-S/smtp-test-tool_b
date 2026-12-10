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
    page.locator("#security-results section").first.locator("summary").click()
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


def test_compact_workspace(page):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(URL)
    inbox = page.locator("section[aria-labelledby='inbox-heading']")
    expect(inbox).to_be_visible()
    assert inbox.bounding_box()["height"] < 250
    assert page.locator("#emailForm").bounding_box()["y"] < 800
    expect(page.locator("#sendButton")).to_be_visible()
    page.goto(URL + "/email-security")
    assert page.locator("#security-form").bounding_box()["height"] < 250


@pytest.mark.parametrize("path", ["/settings", "/logs"])
def test_neutral_table_headers(page, path):
    page.goto(URL + path)
    for mode in ("dark", "light"):
        page.locator("#theme-preference").select_option(mode)
        header = page.locator(".card-header").first
        assert header.evaluate("""el => {
            const style = getComputedStyle(el);
            return style.backgroundImage === 'none';
        }""")


def test_sidebar_collapse_persists(page):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(URL)
    toggle = page.locator("#sidebar-toggle")
    nav = page.locator(".dashboard-nav")
    expect(toggle).to_be_visible()
    toggle.click()
    expect(toggle).to_have_attribute("aria-expanded", "false")
    assert nav.bounding_box()["width"] < 90
    page.get_by_role("link", name="Logs", exact=True).click()
    expect(toggle).to_have_attribute("aria-expanded", "false")
    toggle.click()
    assert nav.bounding_box()["width"] > 200


def test_spf_diagnostic_and_export(page):
    page.goto(URL + "/email-security")
    def respond(route):
        assert route.request.post_data_json == {
            "ip": "192.0.2.1", "sender": "sender@example.com", "helo": "mail.example.com"
        }
        route.fulfill(json={"success": True, "verdict": "pass", "ip": "192.0.2.1",
                            "source": "independent_dns_evaluation"})
    page.route("**/api/email-security/spf", respond)
    form = page.locator('form[data-endpoint="spf"]')
    form.locator('[name="ip"]').fill("192.0.2.1")
    form.locator('[name="sender"]').fill("sender@example.com")
    form.locator('[name="helo"]').fill("mail.example.com")
    form.locator('[type="submit"]').click()
    panel = form.locator("..")
    expect(panel.locator(".auth-output .badge")).to_have_text("PASS")
    expect(panel.locator(".auth-output")).to_contain_text("192.0.2.1")
    panel.get_by_text("Technical details (JSON)", exact=True).click()
    expect(panel.locator("details pre")).to_contain_text("independent_dns_evaluation")
    with page.expect_download() as download:
        form.locator(".export-result").click()
    assert download.value.suggested_filename == "smtp-security-spf.json"


def test_combined_analysis_reported_headers_are_inert(page):
    page.goto(URL + "/email-security")
    page.route("**/api/email-security/analyze", lambda route: route.fulfill(json={
        "success": True, "from_domain": "example.com",
        "spf": None, "dkim": {"status": "unsigned", "signatures": []},
        "alignment": {"verdict": "indeterminate"},
        "reported": {"headers": {"Authentication-Results": ["spf=pass <img src=x onerror=alert(1)>"]}}
    }))
    form = page.locator('form[data-endpoint="analyze"]')
    form.locator('[name="message"]').set_input_files({
        "name": "test.eml", "mimeType": "message/rfc822",
        "buffer": b"From: sender@example.com\r\n\r\nBody"
    })
    form.locator('[type="submit"]').click()
    panel = form.locator("..")
    expect(panel.locator(".auth-output")).to_contain_text("INDETERMINATE")
    expect(panel.locator(".auth-output")).to_contain_text("SPF not evaluated")
    panel.get_by_text("Reported headers (not independently verified)", exact=True).click()
    viewer = panel.get_by_role("textbox", name="Reported header text")
    expect(viewer).to_have_value("Authentication-Results: spf=pass <img src=x onerror=alert(1)>")
    expect(viewer).to_have_attribute("readonly", "")
    expect(panel.get_by_role("button", name="Copy headers")).to_be_visible()
    expect(panel.locator(".auth-output img")).to_have_count(0)


def test_alignment_simulation_boolean_inputs(page):
    page.goto(URL + "/email-security")
    def respond(route):
        data = route.request.post_data_json
        assert data["spf_pass"] is True
        assert data["dkim_pass"] is False
        assert data["aspf"] == "s"
        route.fulfill(json={"success": True, "verdict": "fail", "spf_aligned": False})
    page.route("**/api/email-security/alignment", respond)
    form = page.locator('form[data-endpoint="alignment"]')
    form.locator('[name="from_domain"]').fill("example.com")
    form.locator('[name="spf_domain"]').fill("mail.example.com")
    form.locator('[name="spf_pass"]').check()
    form.locator('[name="aspf"]').select_option("s")
    form.locator('[type="submit"]').click()
    expect(form.locator("..").locator(".auth-output .badge")).to_have_text("FAIL")


def test_diagnostic_failure_guidance(page):
    page.goto(URL + "/email-security")
    page.route("**/api/email-security/spf", lambda route: route.fulfill(json={
        "success": True, "verdict": "fail", "ip": "192.0.2.1"
    }))
    form = page.locator('form[data-endpoint="spf"]')
    form.locator('[name="ip"]').fill("192.0.2.1")
    form.locator('[name="sender"]').fill("sender@example.com")
    form.locator('[name="helo"]').fill("mail.example.com")
    form.locator('[type="submit"]').click()
    panel = form.locator("..")
    help_panel = panel.locator(".diagnostic-help")
    expect(help_panel).to_have_count(1)
    help_panel.locator("summary").click()
    expect(help_panel).to_contain_text("not authorized")
    expect(help_panel).to_contain_text("Suggested action")
    expect(help_panel.locator("a")).to_have_attribute("href", "https://www.rfc-editor.org/rfc/rfc7208")


@pytest.mark.parametrize("kind,field,button", [
    ("sender", "sender", "saveSender"),
    ("recipient", "recipients", "saveRecipient"),
])
def test_save_address_preserves_composition(page, kind, field, button):
    page.goto(URL)
    page.locator("#profile").select_option(value="Mailpit - Local Inbox")
    profile = page.locator("#profile").input_value()
    address = f"browser-{kind}@example.net"
    page.locator("#" + field).fill(address)
    page.locator("#subject").fill("Preserve draft")
    page.locator("#body").fill("Unsaved draft body")
    page.locator("#" + kind + "Dropdown").click()
    page.locator("#" + button).click()
    toast = page.locator(".smtp-notification[data-status='success']")
    expect(toast).to_contain_text("saved successfully")
    expect(page.locator("#profile")).to_have_value(profile)
    expect(page.locator("#subject")).to_have_value("Preserve draft")
    expect(page.locator("#body")).to_have_value("Unsaved draft body")
    expect(page.locator("#" + field)).to_have_value(address)
    expect(page.locator(f".saved-{kind}[data-email='{address}']")).to_have_count(1)
    toast.locator(".btn-close").click()
    expect(toast).to_have_count(0)


def test_spf_preset_submission_and_reset(page):
    page.goto(URL)
    page.locator("#profile").select_option(value="Mailpit - Local Inbox")
    page.locator("#sender").fill("probe@example.net")
    page.locator("#recipients").fill("recipient@example.com")
    page.locator("#cc").fill("copy@example.com")
    page.locator("#bcc").fill("hidden@example.com")
    page.locator('[data-test="spf"]').click()
    expect(page.locator("#subject")).to_have_value("SPF Test Email")
    expect(page.locator("#sender")).to_have_value("probe@example.net")
    expect(page.locator("#cc")).to_have_value("copy@example.com")
    expect(page.locator("#bcc")).to_have_value("hidden@example.com")
    def respond(route):
        data = route.request.post_data
        assert "custom_headers" in data
        assert "X-SMTP-Test" in data and "SPF-Test" in data
        route.fulfill(json={"success": True, "message": "Accepted"})
    page.route("**/send_email", respond)
    page.locator("#sendButton").click()
    expect(page.locator("#statusModalTitle")).to_have_text("Accepted by SMTP server")
    page.reload()
    page.locator("#profile").select_option(value="Mailpit - Local Inbox")
    page.locator("#sender").fill("probe@example.net")
    page.locator('[data-test="spf"]').click()
    expect(page.locator("#emailForm")).to_have_attribute("data-custom-headers", '{"X-SMTP-Test":"SPF-Test"}')
    page.locator('[data-test="plain"]').click()
    expect(page.locator("#subject")).to_have_value("Plain Text Test")
    assert page.locator("#emailForm").get_attribute("data-custom-headers") is None


def test_pasted_headers_real_endpoint(page):
    page.goto(URL + "/email-security")
    form = page.locator('form[data-endpoint="headers"]')
    form.locator('[name="input_mode"]').select_option("paste")
    expect(form.locator('[name="message"]')).to_be_disabled()
    form.locator('[name="raw_headers"]').fill(
        "Authentication-Results: mx.example.com; spf=pass; dkim=pass; dmarc=fail\n"
        "From: sender@example.com\nReturn-Path: <bounce@example.com>\n"
        "Received: from mail.example.com ([192.0.2.10]) by mx.example.com; Thu, 10 Dec 2026 00:00:00 +0000\n"
    )
    form.locator('[type="submit"]').click()
    output = form.locator("..").locator(".auth-output")
    expect(output).to_contain_text("Reported authentication (unverified)")
    expect(output).to_contain_text("PASS")
    expect(output).to_contain_text("FAIL")
    expect(output).to_contain_text("192.0.2.10")
    expect(output).to_contain_text("bounce@example.com")
    expect(form.locator(".export-result")).to_be_enabled()
    expect(output.locator(".badge.text-bg-success")).to_have_count(2)
    expect(output.locator(".badge.text-bg-danger")).to_have_count(1)
    page.once("dialog", lambda dialog: dialog.accept())
    output.get_by_role("button", name="Use extracted values").click()
    expect(page.locator('form[data-endpoint="spf"] [name="ip"]')).to_have_value("192.0.2.10")
    expect(page.locator('form[data-endpoint="spf"] [name="sender"]')).to_have_value("bounce@example.com")
    expect(page.locator('form[data-endpoint="alignment"] [name="spf_pass"]')).not_to_be_checked()
    form.locator('[name="input_mode"]').select_option("upload")
    expect(form.locator('[name="message"]')).to_be_enabled()
    expect(form.locator('[name="raw_headers"]')).to_be_disabled()


def test_dkim_original_message_help(page):
    page.goto(URL + "/email-security")
    panel = page.locator('form[data-endpoint="dkim"]').locator("..")
    panel.get_by_text("ⓘ Why is the original email required?", exact=True).click()
    expect(panel).to_contain_text("body hash cannot be checked")
    expect(panel.locator('[name="message"]')).to_be_visible()
    expect(panel.locator('[name="raw_headers"]')).to_have_count(0)
