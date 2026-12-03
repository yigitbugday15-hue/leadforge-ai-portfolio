from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
from contextlib import asynccontextmanager
import csv, io
from .db import get_conn, init_db, now, score_lead

BASE = Path(__file__).resolve().parent

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield

app = FastAPI(title="LeadForge AI", version="0.1.1", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE / "templates"))

def row_to_dict(row):
    return dict(row) if row else None

@app.get("/", response_class=HTMLResponse)
def index(request: Request, q: str = ""):
    conn = get_conn()
    if q.strip():
        like = f"%{q.strip()}%"
        leads = conn.execute("""SELECT * FROM leads WHERE company LIKE ? OR need LIKE ? OR offer LIKE ? OR notes LIKE ? OR stage LIKE ?
                                ORDER BY score DESC, updated_at DESC""", (like,like,like,like,like)).fetchall()
    else:
        leads = conn.execute("SELECT * FROM leads ORDER BY score DESC, updated_at DESC").fetchall()
    stats = {
        "total": conn.execute("SELECT COUNT(*) c FROM leads").fetchone()["c"],
        "qualified": conn.execute("SELECT COUNT(*) c FROM leads WHERE stage='qualified'").fetchone()["c"],
        "proposal": conn.execute("SELECT COUNT(*) c FROM leads WHERE stage='proposal'").fetchone()["c"],
        "won": conn.execute("SELECT COUNT(*) c FROM leads WHERE stage='won'").fetchone()["c"],
        "pipeline_usd": conn.execute("SELECT COALESCE(SUM(est_value_usd),0) s FROM leads WHERE stage NOT IN ('lost','won')").fetchone()["s"],
    }
    conn.close()
    return templates.TemplateResponse(request, "index.html", {"leads": [row_to_dict(l) for l in leads], "stats": stats, "q": q})

@app.post("/leads")
def create_lead(company: str = Form(...), website: str = Form(""), contact: str = Form(""), channel: str = Form(""),
                need: str = Form(""), offer: str = Form(""), est_value_usd: float = Form(0.0), stage: str = Form("new"), notes: str = Form("")):
    s = score_lead(need, est_value_usd, stage)
    ts = now()
    conn = get_conn()
    conn.execute("""INSERT INTO leads (company,website,contact,channel,need,offer,est_value_usd,stage,score,notes,created_at,updated_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                 (company, website, contact, channel, need, offer, est_value_usd, stage, s, notes, ts, ts))
    conn.commit(); conn.close()
    return RedirectResponse("/", status_code=303)

@app.post("/leads/{lead_id}/stage")
def update_stage(lead_id: int, stage: str = Form(...)):
    conn = get_conn()
    lead = conn.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
    if not lead:
        conn.close(); return JSONResponse({"error":"not found"}, status_code=404)
    s = score_lead(lead["need"], lead["est_value_usd"], stage)
    conn.execute("UPDATE leads SET stage=?, score=?, updated_at=? WHERE id=?", (stage, s, now(), lead_id))
    conn.commit(); conn.close()
    return RedirectResponse("/", status_code=303)

@app.post("/leads/{lead_id}/outreach")
def generate_outreach(lead_id: int):
    conn = get_conn()
    lead = conn.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
    if not lead:
        conn.close(); return JSONResponse({"error":"not found"}, status_code=404)
    company = lead["company"]
    need = lead["need"] or "workflow automation"
    offer = lead["offer"] or "AI automation setup"
    subject = f"Quick idea for {company}: {offer}"
    body = (
        f"Hi {company} team,\n\n"
        f"I noticed you may be looking to improve {need}. I build practical AI automation systems that reduce manual work and speed up response times.\n\n"
        f"Based on what I can see, I can help with {offer}. A simple first step would be a small working pilot: clear scope, fixed timeline, and measurable outcome.\n\n"
        f"If useful, I can send a short demo and a 3-step implementation plan tailored to {company}.\n\n"
        f"Best,\n"
        f"AI Wealth Factory\n"
        f"(Draft generated locally - review before sending)"
    )
    conn.execute("INSERT INTO outreach (lead_id,subject,body,status,created_at) VALUES (?,?,?,?,?)",
                 (lead_id, subject, body, "draft", now()))
    conn.commit(); conn.close()
    return RedirectResponse("/", status_code=303)

@app.get("/leads/{lead_id}/outreach", response_class=HTMLResponse)
def view_outreach(request: Request, lead_id: int):
    conn = get_conn()
    lead = conn.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
    msgs = conn.execute("SELECT * FROM outreach WHERE lead_id=? ORDER BY id DESC", (lead_id,)).fetchall()
    conn.close()
    if not lead: return HTMLResponse("Not found", status_code=404)
    return templates.TemplateResponse(request, "outreach.html", {"lead": row_to_dict(lead), "messages": [row_to_dict(m) for m in msgs]})

@app.get("/api/leads")
def api_leads():
    conn = get_conn()
    leads = conn.execute("SELECT * FROM leads ORDER BY score DESC").fetchall()
    conn.close()
    return [row_to_dict(l) for l in leads]



@app.get("/leads/{lead_id}", response_class=HTMLResponse)
def lead_detail(request: Request, lead_id: int):
    conn = get_conn()
    lead = conn.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
    msgs = conn.execute("SELECT * FROM outreach WHERE lead_id=? ORDER BY id DESC", (lead_id,)).fetchall()
    conn.close()
    if not lead: return HTMLResponse("Not found", status_code=404)
    return templates.TemplateResponse(request, "detail.html", {"lead": row_to_dict(lead), "messages": [row_to_dict(m) for m in msgs]})

@app.post("/leads/{lead_id}/edit")
def edit_lead(lead_id: int, company: str = Form(...), website: str = Form(""), contact: str = Form(""), channel: str = Form(""),
              need: str = Form(""), offer: str = Form(""), est_value_usd: float = Form(0.0), stage: str = Form("new"), notes: str = Form("")):
    conn = get_conn()
    lead = conn.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
    if not lead:
        conn.close(); return JSONResponse({"error":"not found"}, status_code=404)
    s = score_lead(need, est_value_usd, stage)
    conn.execute("""UPDATE leads SET company=?,website=?,contact=?,channel=?,need=?,offer=?,est_value_usd=?,stage=?,score=?,notes=?,updated_at=? WHERE id=?""",
                 (company,website,contact,channel,need,offer,est_value_usd,stage,s,notes,now(),lead_id))
    conn.commit(); conn.close()
    return RedirectResponse(f"/leads/{lead_id}", status_code=303)

@app.get("/api/leads/export.csv")
def export_leads_csv():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM leads ORDER BY id").fetchall()
    conn.close()
    output = io.StringIO()
    cols = ["id","company","website","contact","channel","need","offer","est_value_usd","stage","score","notes","created_at","updated_at"]
    w = csv.DictWriter(output, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({k: r[k] for k in cols})
    output.seek(0)
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv", headers={"Content-Disposition":"attachment; filename=leads-export.csv"})

def _import_csv_bytes(content_bytes: bytes):
    content = content_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(content))
    required = {"company"}
    if not required.issubset(set(reader.fieldnames or [])):
        return None, "CSV must include 'company' column"
    conn = get_conn()
    imported = 0
    for row in reader:
        company = (row.get("company") or "").strip()
        if not company: continue
        website = (row.get("website") or "").strip()
        contact = (row.get("contact") or "").strip()
        channel = (row.get("channel") or "").strip()
        need = (row.get("need") or "").strip()
        offer = (row.get("offer") or "").strip()
        try: est = float(row.get("est_value_usd") or 0)
        except Exception: est = 0.0
        stage = (row.get("stage") or "new").strip() or "new"
        notes = (row.get("notes") or "").strip()
        s = score_lead(need, est, stage)
        ts = now()
        conn.execute("""INSERT INTO leads (company,website,contact,channel,need,offer,est_value_usd,stage,score,notes,created_at,updated_at)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                     (company,website,contact,channel,need,offer,est,stage,s,notes,ts,ts))
        imported += 1
    conn.commit(); conn.close()
    return imported, None

@app.post("/api/leads/import")
async def import_leads_csv(file: UploadFile = File(...)):
    imported, err = _import_csv_bytes(await file.read())
    if err: return JSONResponse({"error": err}, status_code=400)
    return {"imported": imported}

@app.post("/leads/import")
async def import_leads_csv_ui(file: UploadFile = File(...)):
    imported, err = _import_csv_bytes(await file.read())
    if err: return HTMLResponse(f"Import error: {err}", status_code=400)
    return RedirectResponse("/?q=", status_code=303)

@app.get("/health")
def health():
    return {"status": "ok"}
