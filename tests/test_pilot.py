import pytest
from fastapi.testclient import TestClient
from app import app, db
from assessment import questions

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'pilot.db'))
    return TestClient(app)

def start(c,token='a'*64):
    return c.post('/api/pilot/start',json={'token':token,'student':True,'consent':True})

def submit(c,token,phase,perfect=True):
    a={q['id']:(q['correct'] if perfect else (q['correct']+1)%4) for q in questions(token,phase,keys=True)}
    return c.post(f'/api/pilot/{token}/submit/{phase}',json={'answers':a,'followed_protocol':True})

def test_pilot_consent_and_stability(client):
    token='a'*64
    assert client.post('/api/pilot/start',json={'token':token,'student':True,'consent':False}).status_code==422
    r=start(client); assert r.status_code==200
    assert r.json()['cohort']==start(client).json()['cohort']
    for lang in ('uk','en'):
        q=client.get(f'/api/pilot/{token}/questions/pre?lang={lang}').json(); assert len(q)==9 and all('correct' not in x for x in q)
        assert [x['criterion'] for x in q].count('activity')==3
    assert client.get(f'/api/pilot/{token}/questions/post').status_code==409
    assert submit(client,token,'post').status_code==409

def test_pilot_flow(client):
    token='a'*64; start(client)
    assert submit(client,token,'pre',False).json()['results']['pre']['total']==0
    assert submit(client,token,'pre').status_code==409
    assert submit(client,token,'post').status_code==409
    with db() as c: c.execute("UPDATE pilot_results_v1 SET submitted=submitted-601 WHERE phase='pre'")
    assert submit(client,token,'post').json()['results']['post']['total']==9
    assert submit(client,token,'post').status_code==409
    s=client.get('/api/pilot-stats').json(); g=next(v for v in s.values() if v['paired_n']); assert g['paired_n']==1 and g['measures']['total']['pre'] is None
    assert client.delete('/api/pilot/'+token).status_code==200
    assert client.get(f'/api/pilot/{token}/state').status_code==404

def test_stats_and_independent_survey(client,monkeypatch):
    survey=client.get('/api/survey').json(); a={q['id']:0 for q in survey}
    assert client.post('/api/survey',json={'token':'z'*32,'consent':True,'answers':a}).status_code==200
    for i in range(3):
        token=str(i)*64; start(client,token); submit(client,token,'pre',False)
        with db() as c:
            c.execute("UPDATE pilot_v1 SET cohort='experimental' WHERE token=?",(token,)); c.execute("UPDATE pilot_results_v1 SET submitted=submitted-601 WHERE token=?",(token,))
        submit(client,token,'post')
    s=client.get('/api/pilot-stats').json()['experimental']; assert s['paired_n']==3 and s['measures']['total']=={'pre':0.0,'post':100.0,'delta':100.0,'sd_delta':0.0}
    assert client.get('/api/survey-stats').json()['n']==1
    assert 'experimental,total,3,3,3,3,0.0,100.0,100.0,0.0' in client.get('/api/pilot-export').text
    assert client.get('/api/pilot-export-paired').status_code==403
    monkeypatch.setenv('RESEARCH_EXPORT_KEY','test-secret')
    assert client.get('/api/pilot-export-paired',headers={'Authorization':'Bearer wrong'}).status_code==403
    r=client.get('/api/pilot-export-paired',headers={'Authorization':'Bearer test-secret'}); assert r.status_code==200 and len(r.text.splitlines())==4 and 'token' not in r.text

def test_invalid_choices(client):
    token='a'*64; start(client)
    for a in ({'0':0},{str(i):True for i in range(9)},{str(i):4 for i in range(9)}):
        assert client.post(f'/api/pilot/{token}/submit/pre',json={'answers':a}).status_code==422

def test_questions_wait_for_server_interval(client):
    token='w'*64
    start(client, token)
    state=submit(client,token,'pre').json()
    assert state['server_time'] >= state['pre_submitted']
    url=f'/api/pilot/{token}/questions/post'
    assert client.get(url).status_code==409
    with db() as c:
        c.execute("UPDATE pilot_results_v1 SET submitted=submitted-601")
    assert len(client.get(url).json())==9
