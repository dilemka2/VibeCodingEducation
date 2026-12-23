import pytest
from fastapi.testclient import TestClient
from app import app
from study import questions
@pytest.mark.parametrize('group',['control','experimental'])
def test_flow(group,tmp_path,monkeypatch):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'study.db'))
    monkeypatch.setattr('study.secrets.choice',lambda options:group)
    c=TestClient(app)
    for i in range(3):
        token=str(i)*64
        base='/api/study/'+token
        start=lambda:c.post('/api/study/start',json=dict(token=token,consent=True,student=True))
        assert start().json()['cohort']==group
        def submit(phase):
            return c.post(base+'/submit/'+phase,json={'answers':{q['id']:(q['correct']+int(phase=='pre'))%4 for q in questions(token,phase,keys=True)}})
        def step(j,value):
            return c.post(base+'/lesson',json=dict(index=j,choice=value))
        choice=1 if group=='experimental' else None
        assert step(0,choice).status_code==409
        for lang in ('uk','en'):
            qs=c.get(base+'/questions/pre?lang='+lang).json()
            assert len(qs)==9 and all('correct' not in q for q in qs)
        assert submit('pre').json()['results']['pre']['total']==0
        assert step(1,choice).status_code==409
        assert step(0,None if choice else 1).status_code==422
        for j in range(3):
            assert c.get(base+'/questions/post').status_code==409
            assert submit('post').status_code==409
            assert step(j,choice).json()['steps']==j+1
            assert step(j,choice).status_code==409
            assert start().json()['steps']==j+1
        assert len(c.get(base+'/questions/post').json())==9
        assert submit('post').json()['results']['post']['total']==9
        assert submit('post').status_code==409
    data=c.get('/api/study-stats').json()[group]
    assert data['paired_n']==3 and data['median_seconds']>=0 and data['measures']['total']['delta']==100
    assert c.get('/api/pilot-stats').json()[group]['paired_n']==0
    assert 'median_lesson_seconds' in c.get('/api/study-export').text
    assert c.get('/api/study-export-paired').status_code==403
    assert c.delete(base).status_code==200
    assert c.get('/api/study-stats').json()[group]['median_seconds'] is None
    assert start().json()['steps']==0
