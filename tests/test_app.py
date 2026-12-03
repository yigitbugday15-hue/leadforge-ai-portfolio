import os, tempfile, importlib
from pathlib import Path
from fastapi.testclient import TestClient

def make_client():
    tmp = tempfile.mkdtemp()
    os.environ["LEADFORGE_DB"] = str(Path(tmp) / "test.db")
    import app.db as db
    importlib.reload(db)
    db.DB_PATH = Path(os.environ["LEADFORGE_DB"])
    db.init_db()
    import app.main as main
    importlib.reload(main)
    return TestClient(main.app)

def test_health():
    client = make_client()
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_create_and_list_lead():
    client = make_client()
    r = client.post("/leads", data={"company":"Acme","website":"https://acme.test","contact":"","channel":"email","need":"crm automation","offer":"AI lead workflow","est_value_usd":"1000","stage":"new","notes":""}, follow_redirects=False)
    assert r.status_code == 303
    r2 = client.get("/api/leads")
    assert r2.status_code == 200
    data = r2.json()
    assert len(data) == 1
    assert data[0]["company"] == "Acme"
    assert data[0]["score"] > 0

def test_generate_outreach():
    client = make_client()
    client.post("/leads", data={"company":"Beta","need":"lead follow-up automation","offer":"n8n workflow","est_value_usd":"500","stage":"qualified"}, follow_redirects=False)
    leads = client.get("/api/leads").json()
    lead_id = leads[0]["id"]
    r = client.post(f"/leads/{lead_id}/outreach", follow_redirects=False)
    assert r.status_code == 303
    page = client.get(f"/leads/{lead_id}/outreach")
    assert page.status_code == 200
    assert "Quick idea for Beta" in page.text
import io

def test_csv_export_import():
    client = make_client()
    # create a lead
    client.post("/leads", data={"company":"Acme","need":"crm automation","offer":"pilot","est_value_usd":"500","stage":"new"}, follow_redirects=False)
    r = client.get("/api/leads/export.csv")
    assert r.status_code == 200
    assert "text/csv" in r.headers.get("content-type","")
    assert "Acme" in r.text
    # import
    csv_content = "company,website,contact,channel,need,offer,est_value_usd,stage,notes\nBeta,https://beta.test,,email,lead follow-up,workflow,300,qualified,imported\n"
    files = {"file": ("leads.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    r2 = client.post("/api/leads/import", files=files)
    assert r2.status_code == 200
    assert r2.json()["imported"] == 1
    leads = client.get("/api/leads").json()
    companies = {l["company"] for l in leads}
    assert "Beta" in companies

def test_search_and_ui_import():
    client = make_client()
    client.post("/leads", data={"company":"Alpha HVAC","need":"lead follow-up","offer":"pilot","est_value_usd":"100","stage":"new"}, follow_redirects=False)
    client.post("/leads", data={"company":"Beta Dental","need":"appointment reminders","offer":"pilot","est_value_usd":"100","stage":"new"}, follow_redirects=False)
    r = client.get("/?q=Alpha")
    assert r.status_code == 200
    assert "Alpha HVAC" in r.text
    assert "Beta Dental" not in r.text
    csv_content = "company,need,offer,est_value_usd,stage\nGamma Co,crm automation,pilot,200,new\n"
    files = {"file": ("leads.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    r2 = client.post("/leads/import", files=files, follow_redirects=False)
    assert r2.status_code == 303
    all_leads = client.get("/api/leads").json()
    assert any(l["company"]=="Gamma Co" for l in all_leads)

def test_lead_detail_edit():
    client = make_client()
    client.post("/leads", data={"company":"OldCo","need":"crm","offer":"pilot","est_value_usd":"100","stage":"new"}, follow_redirects=False)
    lead_id = client.get("/api/leads").json()[0]["id"]
    r = client.get(f"/leads/{lead_id}")
    assert r.status_code == 200
    assert "OldCo" in r.text
    r2 = client.post(f"/leads/{lead_id}/edit", data={"company":"NewCo","website":"https://new.co","contact":"","channel":"email","need":"crm automation","offer":"pilot","est_value_usd":"500","stage":"qualified","notes":"updated"}, follow_redirects=False)
    assert r2.status_code == 303
    lead = client.get("/api/leads").json()[0]
    assert lead["company"] == "NewCo"
    assert lead["stage"] == "qualified"
