import os, sqlite3, json, random, secrets, csv, io, time
from pathlib import Path
from contextlib import contextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StrictInt
from typing import Literal
from content import MODULES, BANK, POST_BANK
from content_en import MODULES_EN, PRE_EN, POST_EN
ROOT=Path(__file__).parent
app=FastAPI(title='VibeCoding Education')
@app.middleware('http')
async def security_headers(request, call_next):
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['X-Frame-Options']='DENY'
    if request.url.path.startswith('/api/'): response.headers['Cache-Control']='no-store'
    return response
@contextmanager
def db():
    path=Path(os.getenv('DB_PATH',str(ROOT/'data'/'education-v4.db'))); path.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(path,timeout=15); c.row_factory=sqlite3.Row
    try:
        c.execute('CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, consent INTEGER, experience TEXT, usage TEXT, confidence INTEGER, created REAL)')
        c.execute('CREATE TABLE IF NOT EXISTS results (sid TEXT, phase TEXT, score INTEGER, categories TEXT, answers TEXT, duration INTEGER, PRIMARY KEY(sid,phase))')
        if 'identity' not in {r[1] for r in c.execute('PRAGMA table_info(sessions)')}:
            c.execute("ALTER TABLE sessions ADD COLUMN identity TEXT NOT NULL DEFAULT 'unspecified'")
        if "language" not in {r[1] for r in c.execute("PRAGMA table_info(sessions)")}:
            c.execute("ALTER TABLE sessions ADD COLUMN language TEXT NOT NULL DEFAULT 'general'")
        yield c; c.commit()
    finally: c.close()
class Start(BaseModel):
    consent: bool=False
    experience: Literal['none','beginner','intermediate','advanced']
    usage: Literal['rare','sometimes','often','always']
    identity: Literal['vibe','assisted','manual','unsure','unspecified']='unspecified'
    language: Literal['python','javascript','typescript','c','cpp','csharp','java','php','go','general']='general'
    confidence: int=Field(ge=0,le=100)
class Submit(BaseModel):
    sid: str=Field(min_length=20,max_length=100)
    phase: Literal['pre','post']
    answers: dict[str,int]
    duration: int=Field(ge=0,le=86400)
from adaptive import code_items, COMMON

def questions(sid,phase,lang="uk",language=None):
    if language is None:
        with db() as c:
            row=c.execute('SELECT language FROM sessions WHERE id=?',(sid,)).fetchone()
        language=row['language'] if row else 'general'
    out=[]
    for i in COMMON:
        item=(BANK if phase=='pre' else POST_BANK)[i]
        cat, question, *opts = (item[0],item[1],*item[3:]) if phase=='pre' else item
        if lang=="en": question,*opts=(PRE_EN if phase=="pre" else POST_EN)[i]
        out.append((str(i),cat,question,opts))
    for i,(question,opts) in enumerate(code_items(language,phase,lang)):
        out.append(('code'+str(i),'code',question,opts))
    result=[]
    for id,cat,question,opts in out:
        order=list(range(4)); random.Random(f'{sid}:{phase}:{id}').shuffle(order)
        result.append({'id':id,'category':cat,'question':question,'options':[opts[j] for j in order],'correct':order.index(0)})
    return result
@app.get('/health')
def health(): return {'status':'ok'}
@app.get('/api/modules')
def modules(lang:Literal['uk','en']='uk'): return [dict(zip(['id','title','theory','practice','code'],m)) for m in (MODULES_EN if lang=='en' else MODULES)]
@app.post('/api/session')
def start(x:Start):
    sid=secrets.token_urlsafe(24)
    with db() as c: c.execute('INSERT INTO sessions (id,consent,experience,usage,confidence,created,identity,language) VALUES(?,?,?,?,?,?,?,?)',(sid,int(x.consent),x.experience,x.usage,x.confidence,time.time(),x.identity,x.language))
    return {'sid':sid}
@app.get('/api/quiz/{sid}/{phase}')
def quiz(sid:str,phase:Literal['pre','post'],lang:Literal['uk','en']='uk'):
    with db() as c:
        if not c.execute('SELECT 1 FROM sessions WHERE id=?',(sid,)).fetchone(): raise HTTPException(404,'Session not found')
        if phase=='post' and not c.execute("SELECT 1 FROM results WHERE sid=? AND phase='pre'",(sid,)).fetchone(): raise HTTPException(409,'Complete pre-test first')
    return [{k:v for k,v in q.items() if k!='correct'} for q in questions(sid,phase,lang)]
@app.post('/api/submit')
def submit(x:Submit):
    qs=questions(x.sid,x.phase)
    if set(x.answers)!=set(q['id'] for q in qs) or any(v not in range(4) for v in x.answers.values()): raise HTTPException(422,'Answer all questions')
    cats={}; totals={}; correct=[]
    for q in qs:
        good=int(x.answers[q['id']]==q['correct']); correct.append(good); cats[q['category']]=cats.get(q['category'],0)+good; totals[q['category']]=totals.get(q['category'],0)+1
    score=round(sum(correct)/len(qs)*100)
    cats={k:round(v/totals[k]*100) for k,v in cats.items()}
    with db() as c:
        if not c.execute('SELECT 1 FROM sessions WHERE id=?',(x.sid,)).fetchone(): raise HTTPException(404,'Session not found')
        if x.phase=='post' and not c.execute("SELECT 1 FROM results WHERE sid=? AND phase='pre'",(x.sid,)).fetchone(): raise HTTPException(409,'Complete pre-test first')
        try: c.execute('INSERT INTO results VALUES(?,?,?,?,?,?)',(x.sid,x.phase,score,json.dumps(cats),json.dumps(correct),x.duration))
        except sqlite3.IntegrityError: raise HTTPException(409,'Already submitted')
    return {'score':score,'categories':cats,'count':sum(correct)}
@app.delete('/api/session/{sid}')
def delete_session(sid:str):
    with db() as c:
        c.execute('DELETE FROM results WHERE sid=?',(sid,))
        c.execute('DELETE FROM sessions WHERE id=?',(sid,))
    return {'deleted':True}
@app.get('/api/progress/{sid}')
def progress(sid:str):
    with db() as c:
        if not c.execute('SELECT 1 FROM sessions WHERE id=?',(sid,)).fetchone(): raise HTTPException(404,'Session not found')
        rows=c.execute('SELECT phase,score,categories FROM results WHERE sid=?',(sid,)).fetchall()
    return {r['phase']:{'score':r['score'],'categories':json.loads(r['categories'])} for r in rows}
def level(score): return 0 if score<40 else 1 if score<60 else 2 if score<80 else 3
@app.get('/api/stats')
def stats(lang:Literal['uk','en']='uk'):
    with db() as c: rows=[dict(r) for r in c.execute('SELECT r.*,s.experience,s.usage,s.confidence,s.identity,s.language FROM results r JOIN sessions s ON s.id=r.sid WHERE s.consent=1')]
    pre=[r for r in rows if r['phase']=='pre']; post={r['sid']:r for r in rows if r['phase']=='post'}; pairs=[(r,post[r['sid']]) for r in pre if r['sid'] in post]
    def avg(vals): return round(sum(vals)/len(vals),1) if vals else None
    def groups(key):
        return {k:{'n':len(v),'mean':avg([r['score'] for r in v])} for k in sorted({r[key] for r in pre}) if len(v:=[r for r in pre if r[key]==k])>=3}
    errors=sorted([{'question':PRE_EN[i][0] if lang=='en' else BANK[i][1],'rate':round(100*(1-sum(json.loads(r['answers'])[j] for r in pre)/len(pre)))} for j,i in enumerate(COMMON)],key=lambda x:x['rate'],reverse=True)[:5] if len(pre)>=3 else []
    vibe=[r for r in pre if r['identity']=='vibe']
    vibe_initial=round(100*sum(level(r['score'])==0 for r in vibe)/len(vibe),1) if len(vibe)>=3 else None
    return {'vibe_initial':vibe_initial,'vibe_n':len(vibe),'errors':errors,'n':len(pre),'mean':avg([r['score'] for r in pre]),'levels':[sum(level(r['score'])==i for r in pre) for i in range(4)],'categories':{k:avg([json.loads(r['categories'])[k] for r in pre]) for k in ['ai','code','git','cloud','ci','security']},'identity':groups('identity'),'language':groups('language'),'usage':groups('usage'),'experience':groups('experience'),'paired':{'n':len(pairs),'pre':avg([a['score'] for a,b in pairs]),'post':avg([b['score'] for a,b in pairs])},'confidence_gap':avg([r['confidence']-r['score'] for r in pre]),'duration':avg([r['duration'] for r in pre])}
@app.get('/api/export')
def export():
    # Aggregate only, no individual identifiers.
    s=stats(); out=io.StringIO(); w=csv.writer(out); w.writerow(['metric','value','n']); w.writerow(['mean',s['mean'],s['n']]); w.writerow(['paired_pre',s['paired']['pre'],s['paired']['n']]); w.writerow(['paired_post',s['paired']['post'],s['paired']['n']]);
    for k,v in s['categories'].items(): w.writerow([k,v,s['n']])
    for i,v in enumerate(s['levels']): w.writerow([f'level_{i}',v,s['n']])
    for key in ['usage','experience','identity','language']:
        for group,v in s[key].items(): w.writerow([f'{key}_{group}',v['mean'],v['n']])
    w.writerow(['vibe_initial_percent',s['vibe_initial'],s['vibe_n']])
    for key in ['confidence_gap','duration']: w.writerow([key,s[key],s['n']])
    for e in s['errors']: w.writerow(['error: '+e['question'],e['rate'],s['n']])
    return StreamingResponse(iter(['\ufeff'+out.getvalue()]),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=statistics.csv'})
from survey import QUESTIONS
class SurveySubmission(BaseModel):
    token: str=Field(min_length=24,max_length=100,pattern=r'^[a-zA-Z0-9_-]+$')
    consent: bool
    answers: dict[str,StrictInt]

def survey_table(c):
    c.execute('CREATE TABLE IF NOT EXISTS surveys_v4 (token TEXT PRIMARY KEY, answers TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS survey_dates (token TEXT PRIMARY KEY, day TEXT NOT NULL)')

@app.get('/api/survey')
def survey_questions(lang:Literal['uk','en']='uk'):
    return [{'id':k,'question':en if lang=='en' else uk,'options':oe if lang=='en' else ou} for k,uk,en,ou,oe in QUESTIONS]

@app.post('/api/survey')
def survey_submit(x:SurveySubmission):
    if not x.consent: raise HTTPException(422,'Consent required to store answers')
    if set(x.answers)!={q[0] for q in QUESTIONS} or any(not 0<=x.answers[q[0]]<len(q[3]) for q in QUESTIONS): raise HTTPException(422,'Invalid survey answers')
    with db() as c:
        survey_table(c)
        inserted=c.execute('INSERT OR IGNORE INTO surveys_v4 VALUES (?,?)',(x.token,json.dumps(x.answers))).rowcount
        if inserted:
            c.execute("INSERT INTO survey_dates VALUES (?,date('now'))",(x.token,))
        old=c.execute('SELECT answers FROM surveys_v4 WHERE token=?',(x.token,)).fetchone()
        if old and json.loads(old[0])!=x.answers: raise HTTPException(409,'Survey already submitted')

    return {'saved':True}

@app.delete('/api/survey/{token}')
def survey_delete(token:str):
    with db() as c:
        survey_table(c); c.execute('DELETE FROM survey_dates WHERE token=?',(token,)); c.execute('DELETE FROM surveys_v4 WHERE token=?',(token,))
    return {'deleted':True}

@app.get('/api/survey-stats')
def survey_stats(group:Literal['all','students']='all'):
    with db() as c:
        survey_table(c)
        records=[(json.loads(r[0]),r[1]) for r in c.execute('SELECT answers,day FROM surveys_v4 LEFT JOIN survey_dates USING(token)')]
    if group=='students': records=[r for r in records if r[0]['role'] in (0,1)]
    rows=[r for r,day in records]
    days=[day for r,day in records if day]
    n=len(rows)
    period={'first':min(days,default=None),'last':max(days,default=None),'undated':n-len(days)}
    return {'n':n,'period':period,'distributions':{k:[sum(r[k]==i for r in rows) for i in range(len(ou))] for k,uk,en,ou,oe in QUESTIONS}}

@app.get('/api/survey-export')
def survey_export(group:Literal['all','students']='all'):
    s=survey_stats(group); out=io.StringIO(); w=csv.writer(out); w.writerow(['question','option','count','denominator','percent'])
    for k,uk,en,ou,oe in QUESTIONS:
        for label,count in zip(oe,s['distributions'][k]): w.writerow([k,label,count,s['n'],round(100*count/s['n'],2) if s['n'] else ''])
    return StreamingResponse(iter(['\ufeff'+out.getvalue()]),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=survey.csv'})

from assessment import register as register_pilot
register_pilot(app, db)
from study import register as register_study
register_study(app, db)

app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/')
def index(): return FileResponse(ROOT/'static'/'index.html')
