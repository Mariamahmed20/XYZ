from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from database import Base, engine, get_db
from models import Promise, Indicator, Source, Evidence, AuditLog
from schemas import PromiseCreate, IndicatorCreate, EvidenceCreate, ReviewUpdate
from services import fetch_page

Base.metadata.create_all(bind=engine)
app = FastAPI(title="BLIND SPOT API", version="0.1.0", description="Public promise and evidence accountability tracker")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

@app.get("/api/health")
def health(): return {"status":"ok", "app":"BLIND SPOT", "version":"0.1.0"}

def log(db, action, entity_type, entity_id, details=""):
    db.add(AuditLog(action=action, entity_type=entity_type, entity_id=entity_id, details=details))

@app.get("/api/promises")
def list_promises(db: Session = Depends(get_db)):
    rows = db.query(Promise).options(joinedload(Promise.indicators), joinedload(Promise.evidence)).all()
    return [{"id":p.id,"title":p.title,"authority":p.authority,"description":p.description,"target_value":p.target_value,"target_unit":p.target_unit,"target_label":p.target_label,"deadline":p.deadline,"baseline_date":p.baseline_date,"baseline_value":p.baseline_value,"indicators":[{"id":i.id,"name":i.name,"kind":i.kind,"unit":i.unit,"target_value":i.target_value} for i in p.indicators],"evidence_count":len(p.evidence)} for p in rows]

@app.post("/api/promises")
def create_promise(payload: PromiseCreate, db: Session = Depends(get_db)):
    p=Promise(**payload.model_dump()); db.add(p); db.commit(); db.refresh(p); log(db,"created","promise",p.id,p.title); db.commit(); return {"id":p.id,"title":p.title}

@app.get("/api/promises/{promise_id}")
def get_promise(promise_id:int, db:Session=Depends(get_db)):
    p=db.query(Promise).filter(Promise.id==promise_id).first()
    if not p: raise HTTPException(404,"Promise not found")
    return {"id":p.id,"title":p.title,"authority":p.authority,"description":p.description,"deadline":p.deadline,"indicators":[{"id":i.id,"name":i.name,"kind":i.kind,"unit":i.unit,"target_value":i.target_value} for i in p.indicators]}

@app.post("/api/promises/{promise_id}/indicators")
def add_indicator(promise_id:int,payload:IndicatorCreate,db:Session=Depends(get_db)):
    if not db.get(Promise,promise_id): raise HTTPException(404,"Promise not found")
    item=Indicator(promise_id=promise_id,**payload.model_dump()); db.add(item); db.commit(); db.refresh(item); log(db,"created","indicator",item.id,item.name); db.commit(); return {"id":item.id}

@app.get("/api/evidence")
def list_evidence(promise_id:int|None=None, status:str|None=None, db:Session=Depends(get_db)):
    q=db.query(Evidence).options(joinedload(Evidence.source),joinedload(Evidence.promise))
    if promise_id: q=q.filter(Evidence.promise_id==promise_id)
    if status: q=q.filter(Evidence.verification_status==status)
    return [{"id":e.id,"promise_id":e.promise_id,"promise_title":e.promise.title,"indicator_id":e.indicator_id,"claim":e.claim,"value":e.extracted_value,"unit":e.unit,"publication_date":e.publication_date,"data_date":e.data_date,"type":e.evidence_type,"status":e.verification_status,"confidence_note":e.confidence_note,"source":{"url":e.source.url,"publisher":e.source.publisher,"original_source_url":e.source.original_source_url}} for e in q.order_by(Evidence.created_at.desc()).all()]

@app.post("/api/evidence")
def create_evidence(payload:EvidenceCreate,db:Session=Depends(get_db)):
    if not db.get(Promise,payload.promise_id): raise HTTPException(404,"Promise not found")
    if payload.indicator_id and not db.get(Indicator,payload.indicator_id): raise HTTPException(404,"Indicator not found")
    url=str(payload.url); source=db.query(Source).filter_by(url=url).first()
    if not source:
        source=Source(url=url,publisher=payload.publisher,source_type=payload.source_type); db.add(source); db.flush()
    e=Evidence(promise_id=payload.promise_id,indicator_id=payload.indicator_id,source_id=source.id,claim=payload.claim,extracted_value=payload.extracted_value,unit=payload.unit,publication_date=payload.publication_date,data_date=payload.data_date,evidence_type=payload.evidence_type,confidence_note=payload.confidence_note,verification_status="pending")
    db.add(e); db.flush(); log(db,"created","evidence",e.id,"Pending human review"); db.commit(); return {"id":e.id,"status":"pending"}

@app.post("/api/discover")
def discover(payload:dict, db:Session=Depends(get_db)):
    url=payload.get("url","")
    try: result=fetch_page(url)
    except Exception as ex: raise HTTPException(400,str(ex))
    # Discovery stores a source record but does not create or verify a claim.
    source=db.query(Source).filter_by(url=url).first()
    if not source: source=Source(url=url,publisher=result["publisher"]); db.add(source); db.commit(); db.refresh(source)
    return {**result,"source_id":source.id,"notice":"Extracted candidates are unverified. A human must create and review an evidence record."}

@app.patch("/api/evidence/{evidence_id}/review")
def review_evidence(evidence_id:int,payload:ReviewUpdate,db:Session=Depends(get_db)):
    e=db.get(Evidence,evidence_id)
    if not e: raise HTTPException(404,"Evidence not found")
    e.verification_status=payload.status; e.confidence_note=(e.confidence_note+"\nReview: "+payload.review_note).strip(); e.reviewed_at=datetime.now(timezone.utc)
    log(db,"reviewed","evidence",e.id,f"{payload.status}: {payload.review_note}"); db.commit(); return {"id":e.id,"status":e.verification_status}

@app.get("/api/dashboard/{promise_id}")
def dashboard(promise_id:int,db:Session=Depends(get_db)):
    p=db.get(Promise,promise_id)
    if not p: raise HTTPException(404,"Promise not found")
    verified=db.query(Evidence).filter(Evidence.promise_id==promise_id,Evidence.verification_status=="verified",Evidence.extracted_value.isnot(None)).order_by(Evidence.data_date.asc()).all()
    pending=db.query(func.count(Evidence.id)).filter(Evidence.promise_id==promise_id,Evidence.verification_status=="pending").scalar()
    rejected=db.query(func.count(Evidence.id)).filter(Evidence.promise_id==promise_id,Evidence.verification_status=="rejected").scalar()
    latest=verified[-1] if verified else None
    progress=None; pace=None; required_pace=None; note="No verified numeric evidence yet; progress is not calculated."
    if latest and p.target_value and p.target_value>0:
        progress=round(latest.extracted_value/p.target_value*100,2)
        note="Progress is calculated from the latest verified numeric evidence only. Check that the indicator, unit and cumulative basis match the target."
        if p.baseline_date and p.deadline and latest.data_date:
            try:
                start=datetime.fromisoformat(p.baseline_date); current=datetime.fromisoformat(latest.data_date); end=datetime.fromisoformat(p.deadline)
                elapsed=max((current-start).days,1); remaining=(end-current).days
                if remaining>0: pace=round((latest.extracted_value-(p.baseline_value or 0))/elapsed,2); required_pace=round(max(p.target_value-latest.extracted_value,0)/remaining,2)
            except ValueError: pass
    return {"promise_id":p.id,"title":p.title,"target_value":p.target_value,"target_unit":p.target_unit,"verified_evidence_count":len(verified),"pending_count":pending,"rejected_count":rejected,"latest_verified":{"value":latest.extracted_value,"date":latest.data_date,"claim":latest.claim} if latest else None,"progress_percent":progress,"observed_daily_pace":pace,"required_daily_pace":required_pace,"calculation_note":note,"warning":"Activity/output indicators do not prove outcome or impact. Missing reports are not zero and are not proof of failure."}

@app.get("/api/audit")
def audit(db:Session=Depends(get_db)):
    return [{"id":a.id,"action":a.action,"entity_type":a.entity_type,"entity_id":a.entity_id,"details":a.details,"created_at":a.created_at.isoformat()} for a in db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()]

@app.post("/api/seed")
def seed(db:Session=Depends(get_db)):
    existing=db.query(Promise).filter_by(title="Egypt's Rabies-Free 2030 promise").first()
    if existing: return {"message":"Starter case already exists","promise_id":existing.id}
    p=Promise(title="Egypt's Rabies-Free 2030 promise",authority="Ministry of Agriculture and Land Reclamation",description="Reach a rabies-free Egypt by 2030. The supplied prototype describes a 70% vaccination target against an estimated 10–11 million stray dogs; its interpretation and deadline assumptions need primary-source confirmation.",target_value=7350000,target_unit="dogs vaccinated",target_label="70% of an estimated 10.5 million stray dogs (prototype assumption)",deadline="2030-12-31",baseline_date="2026-01-01",baseline_value=0)
    db.add(p); db.flush()
    vaccination=Indicator(promise_id=p.id,name="Dogs vaccinated (reported output)",kind="output",unit="dogs",target_value=7350000)
    sterilized=Indicator(promise_id=p.id,name="Dogs sterilized (reported output)",kind="output",unit="dogs")
    rabies=Indicator(promise_id=p.id,name="Rabies incidence / transmission",kind="outcome",unit="cases")
    db.add_all([vaccination,sterilized,rabies]); db.flush()
    rows=[
    ("2026-01-14",2538,162,"Al-Ahram Online","https://english.ahram.org.eg/NewsContent/1/2/560499/Egypt/Society/Egypt-vaccinates,-neuters-over-,-stray-dogs-in--da.aspx"),
    ("2026-02-10",8254,1122,"Al-Ahram Online","https://english.ahram.org.eg/NewsContent/1/2/562111/Egypt/Society/Egypt-vaccinates,-neuters-thousands-of-stray-dogs-.aspx"),
    ("2026-02-16",10282,1360,"Al-Ahram Online","https://english.ahram.org.eg/UI/Front/Inner.aspx?NewsContentID=562465"),
    ("2026-02-25",12665,1593,"Al-Ahram Online","https://english.ahram.org.eg/News/562995.aspx"),
    ("2026-03-10",16311,1660,"Al-Ahram Online","https://english.ahram.org.eg/NewsContent/1/2/563764/Egypt/Society/Egypt-vaccinates-,-stray-dogs,-sterilizes-,-in-rab.aspx")]
    for date,v,s,publisher,url in rows:
        source=db.query(Source).filter_by(url=url).first()
        if not source: source=Source(url=url,publisher=publisher,source_type="news"); db.add(source); db.flush()
        db.add(Evidence(promise_id=p.id,indicator_id=vaccination.id,source_id=source.id,claim=f"Prototype research input: {v:,} dogs vaccinated and {s:,} sterilized reported as of {date}.",extracted_value=float(v),unit="dogs",publication_date=date,data_date=date,evidence_type="reported",verification_status="pending",confidence_note="Imported from the supplied HTML prototype. Multiple outlets may repeat one ministry statement; independent verification is not established. Human review required."))
    log(db,"seeded","promise",p.id,"Imported prototype case data as pending evidence; no values are pre-verified."); db.commit()
    return {"message":"Starter case seeded. All imported evidence is pending review.","promise_id":p.id,"evidence_rows":len(rows)}
