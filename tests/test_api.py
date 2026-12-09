import pytest
from fastapi.testclient import TestClient
from app import app, questions, BANK, POST_BANK
from collections import Counter

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'test.db'))
    return TestClient(app)

def start(client,consent=True):
    r=client.post('/api/session',json={'consent':consent,'experience':'beginner','usage':'often','confidence':75})
    assert r.status_code==200
    return r.json()['sid']

def send(client,sid,phase='pre',perfect=True):
    answers={q['id']:q['correct'] if perfect else (q['correct']+1)%4 for q in questions(sid,phase)}
    return client.post('/api/submit',json={'sid':sid,'phase':phase,'answers':answers,'duration':60})

def test_root_and_assets(client):
    assert client.get('/').status_code==200
    assert client.get('/static/app.js').status_code==200
    assert client.get('/static/style.css').status_code==200
    assert client.get('/health').json()=={'status':'ok'}

def test_content(client):
    assert len(client.get('/api/modules').json())==8
    assert len(BANK)==len(POST_BANK)==30
    assert [x[0] for x in BANK]==[x[0] for x in POST_BANK]
    assert all(len(set(x[2:]))==4 for x in POST_BANK)
    assert set(Counter(x[0] for x in BANK).values())=={5}
    assert all(len(set(x[3:]))==4 for x in BANK)

def test_empty_stats(client):
    s=client.get('/api/stats').json()
    assert s['n']==0 and s['mean'] is None and s['paired']['pre'] is None

def test_quiz_key_hidden_and_stable(client):
    sid=start(client)
    a=client.get(f'/api/quiz/{sid}/pre').json()
    assert len(a)==15 and all('correct' not in q for q in a)
    assert a==client.get(f'/api/quiz/{sid}/pre').json()

def test_post_requires_pre(client):
    sid=start(client)
    assert client.get(f'/api/quiz/{sid}/post').status_code==409
    assert send(client,sid,'post').status_code==409

def test_full_flow(client):
    sid=start(client)
    assert send(client,sid,perfect=False).json()['score']==0
    assert send(client,sid,'post').json()['score']==100
    p=client.get(f'/api/progress/{sid}').json()
    assert p['pre']['score']==0 and p['post']['score']==100
    assert client.get('/api/stats').json()['paired']=={'n':1,'pre':0.0,'post':100.0}

def test_duplicate_rejected(client):
    sid=start(client)
    assert send(client,sid).status_code==200
    assert send(client,sid).status_code==409

def test_invalid_answers(client):
    sid=start(client)
    assert client.post('/api/submit',json={'sid':sid,'phase':'pre','answers':{'0':0},'duration':1}).status_code==422

def test_consent(client):
    sid=start(client,False)
    assert send(client,sid).status_code==200
    assert client.get('/api/stats').json()['n']==0
    assert client.get(f'/api/progress/{sid}').json()['pre']['score']==100

def test_delete(client):
    sid=start(client)
    send(client,sid)
    assert client.delete(f'/api/session/{sid}').json()['deleted']
    assert client.get('/api/stats').json()['n']==0
    assert client.get(f'/api/quiz/{sid}/pre').status_code==404

def test_groups_and_export(client):
    for i in range(3): send(client,start(client))
    s=client.get('/api/stats').json()
    assert s['usage']['often']=={'n':3,'mean':100.0}
    assert len(s['errors'])==5 and s['errors'][0]['rate']==0
    assert 'metric,value,n' in client.get('/api/export').text

def test_invalid_survey(client):
    assert client.post('/api/session',json={'consent':True,'experience':'invalid','usage':'often','confidence':200}).status_code==422

def test_bilingual_keys_and_modules(client):
    sid=start(client)
    for phase in ['pre','post']:
        uk=questions(sid,phase,'uk'); en=questions(sid,phase,'en')
        assert len(uk)==len(en)==15
        assert [(q['id'],q['category'],q['correct']) for q in uk]==[(q['id'],q['category'],q['correct']) for q in en]
    a=client.get(f'/api/quiz/{sid}/pre?lang=en').json()
    assert a[10]['question'].startswith('What') and 'correct' not in a[5]
    assert client.get('/api/modules?lang=en').json()[0]['title']=='Working with AI'

def test_vibe_stats(client):
    for _ in range(3):
        r=client.post('/api/session',json={'consent':True,'experience':'beginner','usage':'often','identity':'vibe','confidence':75})
        assert r.status_code==200
        assert send(client,r.json()['sid'],perfect=False).status_code==200
    s=client.get('/api/stats?lang=en').json()
    assert s['identity']['vibe']['n']==3 and s['vibe_initial']==100 and s['vibe_n']==3
    assert 'vibe_initial_percent,100.0,3' in client.get('/api/export').text

@pytest.mark.parametrize('language',['python','javascript','typescript','c','cpp','csharp','java','php','go','general'])
def test_adaptive_language(client,language):
    sid=client.post('/api/session',json={'experience':'beginner','usage':'often','confidence':50,'language':language}).json()['sid']
    for phase in ['pre','post']:
        uk=questions(sid,phase,'uk'); en=questions(sid,phase,'en')
        assert len(uk)==15 and sum(q['category']=='code' for q in uk)==5
        assert all(len(set(q['options']))==4 for q in uk)
        assert [(q['id'],q['correct']) for q in uk]==[(q['id'],q['correct']) for q in en]
        assert send(client,sid,phase).json()['score']==100
    assert questions(sid,'pre')[-1]['question'] != questions(sid,'pre',language='python' if language!='python' else 'javascript')[-1]['question']
