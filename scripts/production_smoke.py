"""Live HTTPS production settings smoke for disposable Compose environment."""
import hashlib, io, zipfile, os
from playwright.sync_api import sync_playwright
base=os.environ.get("CI_HTTPS_BASE_URL","https://localhost")
b=io.BytesIO()
with zipfile.ZipFile(b,"w") as z: z.writestr("fixture.txt","Synthetic test artifact, no real research data")
data=b.getvalue()
with sync_playwright() as p:
    browser=p.chromium.launch()
    # TLS independently verified with the disposable CA via curl. Chromium's trust
    # store lacks this self-signed test cert; ignore only inside this CI fixture.
    contexts=[browser.new_context(ignore_https_errors=True,viewport={"width":390,"height":844}),
              browser.new_context(ignore_https_errors=True),browser.new_context(ignore_https_errors=True)]
    a,r,o=[ctx.new_page() for ctx in contexts]
    for page,ctx,name in zip((a,r,o),contexts,("synthetic-owner","synthetic-reviewer","synthetic-outsider")):
        page.goto(base+"/login/")
        page.get_by_label("Username").fill(name)
        page.get_by_label("Password").fill("synthetic-only-strong-password")
        page.get_by_role("button",name="Sign in").click()
        page.wait_for_url(base+"/")
        assert any(c["name"]=="sessionid" and c["secure"] and c["httpOnly"] for c in ctx.cookies())
    a.get_by_role("link",name="Submit artifact").click()
    a.get_by_label("Title").fill("Synthetic Algorithm")
    a.get_by_label("Description").fill("Synthetic research fixture")
    a.get_by_label("Artifact").set_input_files({"name":"fixture.zip","mimeType":"application/zip","buffer":data})
    a.get_by_role("button",name="Submit for review").click()
    a.get_by_text("Awaiting review").wait_for()
    url=a.url
    with a.expect_download() as d: a.get_by_role("link",name="Download ZIP").click()
    assert hashlib.sha256(d.value.path().read_bytes()).digest()==hashlib.sha256(data).digest()
    assert o.goto(url).status==404
    r.goto(url)
    for label,value in [("accuracy","93"),("latency_ms","27"),("memory_mb","8"),("provenance","synthetic-v1"),("notes","Synthetic benchmark evidence")]:
        r.locator(f"#id_{label}").fill(value)
    r.get_by_role("button",name="Record review").click()
    r.get_by_role("button",name="Publish verified result").click()
    a.goto(base+"/")
    a.get_by_role("link",name="Leaderboard").click()
    a.get_by_text("93.000").wait_for()
    a.reload(); a.get_by_text("Synthetic Algorithm").wait_for()
    print("HTTPS browser smoke: authenticated, uploaded, hash verified, isolated, reviewed, published, persisted.")
    browser.close()
