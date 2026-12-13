from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app import store
from app.engine import create_request, reply, approve, update_status, record_test_result
from pathlib import Path

@asynccontextmanager
async def lifespan(app):
    store.init_db()
    yield

app=FastAPI(title="Autonomous AI Product & Engineering Agent",version="0.1.0",lifespan=lifespan)
app.mount("/static",StaticFiles(directory="app/static"),name="static")

def role(x_role: str="requester"):
    allowed={"requester","product","engineering","admin"}
    if x_role not in allowed: raise HTTPException(403,"Unknown role")
    return x_role

class NewRequest(BaseModel):
    description:str=Field(min_length=8,max_length=5000)
class Reply(BaseModel):
    message:str=Field(min_length=2,max_length=3000)
class Approval(BaseModel):
    decision:str
    note:str=""
class Status(BaseModel):
    status:str
    note:str=""
class TestResult(BaseModel):
    passed:bool
    summary:str=Field(min_length=2,max_length=1000)
    details:str=""

@app.get("/",response_class=HTMLResponse)
def home():
    return Path("app/static/index.html").read_text()

@app.get("/api/health")
def health(): return {"ok":True,"service":"autonomous-agent"}

@app.get("/api/requests")
def requests_list():
    return store.list_requests()

@app.post("/api/requests")
async def new_request(body:NewRequest,x_role:str=Header(default="requester")):
    actor=role(x_role)
    return await create_request(body.description,actor)

@app.get("/api/requests/{rid}")
def request_detail(rid:str):
    item=store.get_request(rid)
    if not item: raise HTTPException(404,"Request not found")
    item["events"]=store.history(rid)
    return item

@app.post("/api/requests/{rid}/reply")
async def add_reply(rid:str,body:Reply,x_role:str=Header(default="requester")):
    item=await reply(rid,body.message,role(x_role))
    if not item: raise HTTPException(404,"Request not found")
    return item

@app.post("/api/requests/{rid}/approval")
def approval(rid:str,body:Approval,x_role:str=Header(default="product")):
    actor=role(x_role)
    if actor not in ("product","admin"): raise HTTPException(403,"Product or admin role required")
    if body.decision not in ("approve","reject"): raise HTTPException(400,"Decision must be approve or reject")
    item=approve(rid,actor,body.decision,body.note)
    if not item: raise HTTPException(404,"Request not found")
    return item

@app.post("/api/requests/{rid}/status")
def status(rid:str,body:Status,x_role:str=Header(default="engineering")):
    actor=role(x_role)
    if actor not in ("engineering","admin"): raise HTTPException(403,"Engineering or admin role required")
    try:item=update_status(rid,actor,body.status,body.note)
    except ValueError as e:raise HTTPException(400,str(e))
    if not item:raise HTTPException(404,"Request not found")
    return item

@app.get("/api/dashboard")
def dashboard():
    items=store.list_requests()
    return {"total":len(items),"by_status":{s:sum(x["status"]==s for x in items) for s in sorted({x["status"] for x in items})},
            "by_category":{c:sum(x["category"]==c for x in items) for c in sorted({x["category"] for x in items})}}

@app.get("/api/evaluate")
def evaluate():
    from app.evaluation import CASES
    return {"cases":CASES,"note":"Run python -m app.run_eval for deterministic evaluation results."}


@app.post("/api/requests/{rid}/test-result")
def test_result(rid:str,body:TestResult,x_role:str=Header(default="engineering")):
    actor=role(x_role)
    if actor not in ("engineering","admin"): raise HTTPException(403,"Engineering or admin role required")
    item=record_test_result(rid,actor,body.passed,body.summary,body.details)
    if not item: raise HTTPException(404,"Request not found")
    return item
