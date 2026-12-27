from pathlib import Path
from datetime import date,timedelta
import csv,io,json
from fastapi import FastAPI,HTTPException,Query
from fastapi.responses import FileResponse,StreamingResponse
from typing import Literal
from lifecycle import snapshot,summarize,AS_OF,HOLDS
ROOT=Path(__file__).resolve().parent
app=FastAPI(title='Retention & Hold Disposition Workbench')
def valid(d):
    if not AS_OF<=d<=AS_OF+timedelta(days=365):raise HTTPException(422,'As-of date outside fictional planning window')
    return snapshot(d)
@app.get('/')
def home():return FileResponse(ROOT/'index.html')
@app.get('/style.css')
def style():return FileResponse(ROOT/'style.css',media_type='text/css')
@app.get('/ui.js')
def js():return FileResponse(ROOT/'ui.js',media_type='text/javascript')
@app.get('/api/summary')
def summary(as_of:date=AS_OF):return summarize(valid(as_of),as_of)
def filtered(d,status,category):
    return [r for r in valid(d) if (status=='ALL' or r['disposition']==status) and (not category or r['category']==category)]
@app.get('/api/records')
def records(as_of:date=AS_OF,status:Literal['ALL','PRESERVE','REVIEW_CANDIDATE']='ALL',category:str='',offset:int=Query(0,ge=0),limit:int=Query(24,ge=1,le=100)):
    rr=filtered(as_of,status,category);return {'total':len(rr),'rows':rr[offset:offset+limit]}
@app.get('/api/records/{record_id}')
def detail(record_id:str,as_of:date=AS_OF):
    by={r['id']:r for r in valid(as_of)}
    if record_id not in by:raise HTTPException(404,'Unknown record')
    r=by[record_id];return {'record':r,'path_evidence':[by[k] for k in r['preservation_path']],'hold_history':[dict(id=h.id,issued=h.issued,released=h.released,reason=h.reason) for h in HOLDS if h.record_id==record_id]}
@app.get('/api/export')
def export(as_of:date=AS_OF,status:Literal['ALL','PRESERVE','REVIEW_CANDIDATE']='ALL',category:str=''):
    rr=filtered(as_of,status,category);s=io.StringIO();w=csv.writer(s)
    w.writerow(['id','category','owner','expiry','disposition','reasons','active_holds','preservation_path','copies','logical_mb'])
    for r in rr:w.writerow([r['id'],r['category'],r['owner'],r['expiry'],r['disposition'],' | '.join(r['reasons']),' | '.join(r['direct_holds']),' > '.join(r['preservation_path']),' | '.join(r['copies']),r['size_mb']])
    return StreamingResponse(iter([s.getvalue()]),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=synthetic-disposition-review.csv'})
@app.get('/api/benchmark')
def benchmark():return json.loads((ROOT/'benchmark_results.json').read_text())
if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=8018)
