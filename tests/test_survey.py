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
