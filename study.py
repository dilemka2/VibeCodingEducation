"""Separate, versioned pilot assessment; does not modify survey records."""
import csv, io, json, random, secrets, time, statistics, os, hmac
from typing import Literal
from fastapi import HTTPException, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StrictInt

CRITERIA = ('cognitive','activity','reflective')
from study_bank import ITEMS

class Step(BaseModel):
    index: StrictInt = Field(ge=0,le=2)
    choice: StrictInt | None = Field(default=None,ge=0,le=2)

def questions(token, phase, lang='uk', keys=False):
    l=int(lang=='en'); output=[]
    for i,(criterion,pre,po,post,qo) in enumerate(ITEMS):
        question, options=(pre,po) if phase=='pre' else (post,qo)
        order=list(range(4)); random.Random(f'pilot-v2:{token}:{phase}:{i}').shuffle(order)
        q={'id':str(i),'criterion':criterion,'question':question[l],'options':[options[j][l] for j in order]}
        if keys: q['correct']=order.index(0)
        output.append(q)
    return output

class StartPilot(BaseModel):
    consent: bool
    student: bool
    token: str=Field(min_length=32,max_length=100,pattern=r'^[a-zA-Z0-9_-]+$')
class PilotAnswer(BaseModel):
    answers: dict[str,StrictInt]
    followed_protocol: bool=False


def register(app, db):
    def tables(c):
        c.execute('CREATE TABLE IF NOT EXISTS pilot_v2 (token TEXT PRIMARY KEY, cohort TEXT NOT NULL, created REAL NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS pilot_results_v2 (token TEXT, phase TEXT, scores TEXT, submitted REAL, protocol INTEGER, PRIMARY KEY(token,phase))')
        c.execute("CREATE TABLE IF NOT EXISTS lessons_v2 (token TEXT, idx INTEGER, finished REAL, PRIMARY KEY(token,idx))")
    def lookup(c,token):
        tables(c); r=c.execute('SELECT * FROM pilot_v2 WHERE token=?',(token,)).fetchone()
        if not r: raise HTTPException(404,'Pilot session not found')
        return r
    def state(c,token):
        r=lookup(c,token); rows=c.execute('SELECT * FROM pilot_results_v2 WHERE token=?',(token,)).fetchall()
        steps=c.execute('SELECT COUNT(*) FROM lessons_v2 WHERE token=?',(token,)).fetchone()[0]
        return {'steps':steps,'cohort':r['cohort'],'results':{x['phase']:json.loads(x['scores']) for x in rows},'pre_submitted':next((x['submitted'] for x in rows if x['phase']=='pre'),None)}
    @app.post('/api/study/start')
    def start(x:StartPilot):
        if not x.consent or not x.student: raise HTTPException(422,'Voluntary student participation required')
        with db() as c:
            tables(c); c.execute('INSERT OR IGNORE INTO pilot_v2 VALUES (?,?,?)',(x.token,secrets.choice(['control','experimental']),time.time()))
            return state(c,x.token)
    @app.get('/api/study/{token}/state')
    def get_state(token:str):
        with db() as c: return state(c,token)
    @app.post('/api/study/{token}/lesson')
    def lesson(token:str,x:Step):
        with db() as c:
            tables(c)
            c.execute("BEGIN IMMEDIATE")
            s=state(c,token)
            if 'pre' not in s['results'] or 'post' in s['results'] or x.index!=s['steps']:
                raise HTTPException(409,'Reload to resume your current step')
            if (s['cohort']=='experimental') != (x.choice is not None):
                raise HTTPException(422,'Check the activity for your group')
            c.execute('INSERT INTO lessons_v2 VALUES (?,?,?)',(token,x.index,time.time()))
            return state(c,token)
    @app.get('/api/study/{token}/questions/{phase}')
    def get_questions(token:str,phase:Literal['pre','post'],lang:Literal['uk','en']='uk'):
        with db() as c:
            s=state(c,token)
            if phase in s['results'] or (phase=='post' and 'pre' not in s['results']): raise HTTPException(409,'Phase unavailable')
            if phase=='post' and s['steps']!=3:
                raise HTTPException(409,'Complete the three lessons first')
        return questions(token,phase,lang)
    @app.post('/api/study/{token}/submit/{phase}')
    def submit(token:str,phase:Literal['pre','post'],x:PilotAnswer):
        qs=questions(token,phase,keys=True)
        if set(x.answers)!={q['id'] for q in qs} or any(v not in range(4) for v in x.answers.values()): raise HTTPException(422,'Answer all questions')
        with db() as c:
            s=state(c,token)
            if phase in s['results'] or (phase=='post' and 'pre' not in s['results']): raise HTTPException(409,'Phase unavailable')
            if phase=='post' and s['steps']!=3: raise HTTPException(409,'Complete the three lessons first')
            scores={k:sum(int(x.answers[q['id']]==q['correct']) for q in qs if q['criterion']==k) for k in CRITERIA}
            scores['total']=sum(scores.values())
            try: c.execute('INSERT INTO pilot_results_v2 VALUES (?,?,?,?,?)',(token,phase,json.dumps(scores),time.time(),int(x.followed_protocol)))
            except Exception as e:
                import sqlite3
                if isinstance(e,sqlite3.IntegrityError): raise HTTPException(409,'Already submitted')
                raise
            return state(c,token)
    @app.delete('/api/study/{token}')
    def delete(token:str):
        with db() as c:
            tables(c); c.execute('DELETE FROM lessons_v2 WHERE token=?',(token,)); c.execute('DELETE FROM pilot_results_v2 WHERE token=?',(token,)); c.execute('DELETE FROM pilot_v2 WHERE token=?',(token,))
        return {'deleted':True}
    def rows():
        with db() as c:
            tables(c); return [dict(r) for r in c.execute('SELECT p.cohort,p.token,l.finished,a.phase,a.scores,a.protocol,a.submitted FROM pilot_v2 p LEFT JOIN lessons_v2 l ON p.token=l.token AND l.idx=2 LEFT JOIN pilot_results_v2 a ON p.token=a.token')]
    def pairs_data():
        pairs={}
        for r in rows():
            p=pairs.setdefault(r['token'],{'cohort':r['cohort'],'finished':r['finished']})
            if r['phase']: p[r['phase']]=json.loads(r['scores']); p[r['phase']+'_time']=r['submitted']; p[r['phase']+'_protocol']=bool(r['protocol'])
        return list(pairs.values())
    @app.get('/api/study-stats')
    def stats():
        pairs=pairs_data(); result={}
        for group in ['control','experimental']:
            subset=[p for p in pairs if p['cohort']==group]; matched=[p for p in subset if 'pre' in p and 'post' in p]; n=len(matched)
            measures={}
            for k in (*CRITERIA,'total'):
                maximum=9 if k=='total' else 3
                a=[p['pre'][k]*100/maximum for p in matched]; b=[p['post'][k]*100/maximum for p in matched]; d=[y-x for x,y in zip(a,b)]
                measures[k]={'pre':round(statistics.mean(a),2) if n>=3 else None,'post':round(statistics.mean(b),2) if n>=3 else None,'delta':round(statistics.mean(d),2) if n>=3 else None,'sd_delta':round(statistics.stdev(d),3) if n>=3 else None}
            result[group]={'enrolled':len(subset),'pre_n':sum('pre' in p for p in subset),'paired_n':n,'protocol_n':sum(p['post_protocol'] for p in matched),'median_seconds':round(statistics.median(p['finished']-p['pre_time'] for p in matched)) if n>=3 else None,'measures':measures}
        return result
    def csv_response(out,name):
        return StreamingResponse(iter(['\ufeff'+out.getvalue()]),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename={name}'})
    @app.get('/api/study-export')
    def export():
        out=io.StringIO(); w=csv.writer(out); w.writerow(['group','criterion','enrolled','pre_n','paired_n','protocol_n','pre_mean_percent','post_mean_percent','change_pp','sd_change_pp','median_lesson_seconds'])
        for group,s in stats().items():
            for k,m in s['measures'].items(): w.writerow([group,k,s['enrolled'],s['pre_n'],s['paired_n'],s['protocol_n'],m['pre'],m['post'],m['delta'],m['sd_delta'],s['median_seconds']])
        return csv_response(out,'pilot-aggregate.csv')
    @app.get('/api/study-export-paired')
    def export_paired(authorization:str|None=Header(default=None)):
        key=os.getenv('RESEARCH_EXPORT_KEY','')
        if not key or not hmac.compare_digest(authorization or '', 'Bearer '+key): raise HTTPException(403,'Research export requires a configured access key')
        out=io.StringIO(); w=csv.writer(out); w.writerow(['group','protocol_followed','interval_seconds','lesson_seconds']+[f'{phase}_{k}' for phase in ['pre','post'] for k in (*CRITERIA,'total')])
        paired=[p for p in pairs_data() if 'pre' in p and 'post' in p]; random.SystemRandom().shuffle(paired)
        for p in paired: w.writerow([p['cohort'],int(p['post_protocol']),round(p['post_time']-p['pre_time']),round(p['finished']-p['pre_time'])]+[p[phase][k] for phase in ['pre','post'] for k in (*CRITERIA,'total')])
        return csv_response(out,'pilot-paired.csv')
