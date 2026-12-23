import pytest
from fastapi.testclient import TestClient
from app import app
@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'survey.db'))
    return TestClient(app)
def payload(client,token='a'*32,role=0):
    qs=client.get('/api/survey').json(); a={q['id']:0 for q in qs}; a['role']=role
    return {'token':token,'consent':True,'answers':a}
def test_translations(client):
    a=client.get('/api/survey?lang=uk').json(); b=client.get('/api/survey?lang=en').json()
    assert len(a)==len(b)==15
    assert [(q['id'],len(q['options'])) for q in a]==[(q['id'],len(q['options'])) for q in b]
def test_aggregate(client):
    assert client.get('/api/survey-stats').json()['n']==0
    p=payload(client); assert client.post('/api/survey',json=p).status_code==200
    assert client.post('/api/survey',json=p).status_code==200
    assert client.post('/api/survey',json=payload(client,'b'*32,2)).status_code==200
    assert client.get('/api/survey-stats').json()['n']==2
    assert client.get('/api/survey-stats?group=students').json()['n']==1
    assert client.get('/api/survey-stats').json()['distributions']['identity']==[2,0,0,0]
    assert 'identity,Yes,2,2,100.0' in client.get('/api/survey-export').text
    assert client.delete('/api/survey/'+p['token']).status_code==200
    assert client.get('/api/survey-stats?group=students').json()['n']==0
def test_validation(client):
    p=payload(client); p['consent']=False
    assert client.post('/api/survey',json=p).status_code==422
    p['consent']=True; p['answers']['role']=99
    assert client.post('/api/survey',json=p).status_code==422
    assert client.get('/api/survey-stats').json()['n']==0

def test_legacy_dates(client):
    import json
    from app import db
    old=payload(client)
    with db() as c:
        c.execute("CREATE TABLE surveys_v4 (token TEXT PRIMARY KEY, answers TEXT NOT NULL)")
        c.execute("INSERT INTO surveys_v4 VALUES (?,?)",(old['token'],json.dumps(old['answers'])))
    assert client.post('/api/survey',json=old).status_code==200
    new=payload(client,'b'*32,2)
    assert client.post('/api/survey',json=new).status_code==200
    period=client.get('/api/survey-stats').json()['period']
    assert period['undated']==1 and period['first']==period['last'] and period['first']
    assert client.get('/api/survey-stats?group=students').json()['period']['first'] is None
    assert client.delete('/api/survey/'+new['token']).status_code==200
    with db() as c:
        assert c.execute('SELECT count(*) FROM survey_dates').fetchone()[0]==0

def test_no_boolean_answers(client):
    data=payload(client)
    data['answers']['role']=False
    assert client.post('/api/survey',json=data).status_code==422
