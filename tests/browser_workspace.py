"""Run: python tests/browser_workspace.py (requires Playwright and Chromium).

Starts a local static server; intercepts API calls with fictional fixtures.
This verifies browser behavior, not database or inference integration.
"""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


def main():
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/web/"
    docs = [{"title": "Access control policy", "digest": "a" * 64, "chunks": 3}]
    finding = {"id": "finding-1", "kind": "below_configured_minimum",
               "review_status": "pending", "message": "Review the stated minimum.",
               "evidence": [{"title": docs[0]["title"], "page": 1, "quote": "Passwords must contain 8 characters."}]}
    audit = {"id": "audit-1", "minimum": 12, "scope": "retrieved numeric password statements only",
             "status": "review_required", "findings": [finding]}
    pending = []

    def route(r):
        req = r.request
        path = req.url.split("/v2/")[1]
        if req.headers.get("x-api-key") not in ("alpha", "beta"):
            r.fulfill(status=401, json={"detail": "invalid key"})
            return
        if path == "documents":
            if req.method == "POST":
                docs.append({"title": req.post_data_json["title"], "digest": "b" * 64, "chunks": 1})
                r.fulfill(json={"chunks": 1})
            elif req.headers["x-api-key"] == "beta":
                r.fulfill(json=[{"title":"Beta policy","digest":"c"*64,"chunks":2}])
            else:
                r.fulfill(json=docs)
        elif path.startswith("pdf?"):
            assert req.headers["content-type"] == "application/pdf"
            assert req.post_data_buffer.startswith(b"%PDF")
            docs.append({"title":"PDF fixture","digest":"d"*64,"chunks":1})
            r.fulfill(json={"chunks":1})
        elif path == "query":
            if req.post_data_json["question"] == "delayed":
                pending.append(r)
            else:
                r.fulfill(json={"evidence":[{"title":"Access control policy","page":1,"offset_chars":0,"content":"<script>not executable</script>"}]})
        elif path == "answer":
            r.fulfill(json={"status":"insufficient_evidence","answer":None,"citations":[]})
        elif path == "audits" or path == "audits/audit-1":
            r.fulfill(json=audit)
        elif path == "audits/audit-1/findings/finding-1":
            finding.update(review_status=req.post_data_json["decision"], review_note=req.post_data_json["note"])
            audit["status"] = "reviewed"
            r.fulfill(json=finding)
        else:
            r.fulfill(status=404, json={})

    try:
        with sync_playwright() as pw:
            binary = os.getenv("CHROMIUM_EXECUTABLE")
            browser = pw.chromium.launch(executable_path=binary)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/v2/**", route)
            page.goto(url)
            page.get_by_label("Local tenant API key").fill("bad")
            page.get_by_role("button", name="Connect workspace").click()
            expect(page.locator("#notice")).to_have_text("Invalid API key.")
            page.get_by_label("Local tenant API key").fill("alpha")
            page.get_by_role("button", name="Connect workspace").click()
            expect(page.locator("#document-count")).to_have_text("1")
            expect(page.locator("#chunk-count")).to_have_text("3")
            page.get_by_label("Filter documents").fill("not present")
            expect(page.locator("#library-empty")).to_have_text("No matching documents.")
            page.get_by_label("Filter documents").fill("")
            page.get_by_role("button",name="Add document").click()
            expect(page.get_by_label("Document title")).to_be_focused()
            page.get_by_label("Document title").fill("Travel policy")
            page.get_by_label("Or paste policy text").fill("Fictional policy text")
            page.get_by_role("button",name="Index evidence").click()
            expect(page.locator("#document-count")).to_have_text("2")
            page.get_by_label("Document title").fill("PDF fixture")
            page.get_by_label("PDF file").set_input_files({"name":"fixture.pdf","mimeType":"application/pdf","buffer":b"%PDF-1.4 fixture"})
            page.get_by_role("button",name="Index evidence").click()
            expect(page.locator("#document-count")).to_have_text("3")
            screenshot_dir = os.getenv("WORKSPACE_SCREENSHOTS")
            if screenshot_dir:
                page.screenshot(path=str(Path(screenshot_dir)/"desktop.png"), full_page=True)
            page.get_by_role("button",name="Evidence search").click()
            page.get_by_label("Question").fill("Password length?")
            page.get_by_role("button",name="Run search").click()
            expect(page.locator("#evidence")).to_contain_text("<script>not executable</script>")
            assert page.locator("#evidence script").count() == 0
            page.get_by_label("Search method").select_option("answer")
            page.get_by_role("button",name="Run search").click()
            expect(page.locator("#evidence")).to_contain_text("Insufficient evidence")
            page.get_by_role("button",name="Investigations").click()
            page.get_by_role("button",name="Run investigation").click()
            expect(page.locator("#audit-summary")).to_contain_text("review required")
            page.get_by_label("Review note").fill("Verified the fixture.")
            page.get_by_role("button",name="Accept finding").click()
            expect(page.locator("#findings")).to_contain_text("Review note: Verified the fixture.")
            page.get_by_role("button",name="Load audit").click()
            expect(page.locator("#notice")).to_have_text("Investigation loaded.")
            page.get_by_role("button",name="Evidence search").click()
            page.get_by_label("Search method").select_option("query")
            page.get_by_label("Question").fill("delayed")
            page.get_by_role("button",name="Run search").click()
            for _ in range(50):
                if pending:
                    break
                page.wait_for_timeout(100)
            assert pending
            page.get_by_role("button",name="Connection",exact=True).click()
            page.get_by_role("button",name="Disconnect",exact=True).click()
            page.get_by_label("Local tenant API key").fill("beta")
            page.get_by_role("button",name="Connect workspace").click()
            expect(page.locator("#library")).to_contain_text("Beta policy")
            try:
                pending[0].fulfill(json={"evidence":[{"title":"Alpha secret","page":1,"content":"old response"}]})
            except Exception:
                pass  # The old request was aborted by disconnect.
            page.get_by_role("button",name="Evidence search").click()
            expect(page.locator("#evidence")).to_have_text("No search performed.")
            expect(page.locator("#notice")).to_have_text("Workspace connected.")
            assert page.get_by_label("Question").input_value() == ""
            page.get_by_role("button",name="Documents",exact=True).click()
            page.get_by_role("button",name="Dark",exact=True).click()
            expect(page.locator("html")).to_have_attribute("data-theme","dark")
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if screenshot_dir:
                page.screenshot(path=str(Path(screenshot_dir)/"mobile.png"), full_page=True)
            page.get_by_role("button",name="Connection",exact=True).click()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
    print("PASS: browser authentication, library/filter, text/PDF requests, retrieval, abstention, audit review, session switch, theme, mobile layout.")

if __name__ == "__main__":
    main()
