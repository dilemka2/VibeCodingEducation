"""Separate, versioned pilot assessment; does not modify survey records."""
import csv, io, json, random, secrets, time, statistics, os, hmac
from typing import Literal
from fastapi import HTTPException, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StrictInt

CRITERIA = ('cognitive','activity','reflective')
# Each form has three scenario-based items per criterion. First option is the key.
# These are pilot indicators, not validated measures of practical proficiency.
ITEMS = [
('cognitive', ('Який компонент перевіряє права доступу до приватних записів?', 'Which component must enforce access to private records?'), [('Серверний API','Server API'),('CSS','CSS'),('Браузерна кнопка','Browser button'),('README','README')], ('Де потрібно перевірити право змінювати запис іншого користувача?', 'Where must permission to edit another user’s record be checked?'), [('На сервері перед зміною','On the server before editing'),('У кольорі кнопки','In the button colour'),('У назві гілки Git','In the Git branch name'),('У документації','In the documentation')]),
('cognitive', ('Після клонування застосунок не запускається через відсутню бібліотеку. Що описує залежності Python?', 'After cloning, a missing library prevents startup. What specifies Python dependencies?'), [('requirements.txt','requirements.txt'),('README зі скриншотом','README with a screenshot'),('Історія браузера','Browser history'),('CSS-файл','CSS file')], ('Який файл описує кроки створення контейнерного образу?', 'Which file specifies the steps to build a container image?'), [('Dockerfile','Dockerfile'),('HTML-шаблон','HTML template'),('CSV-звіт','CSV report'),('Лог комітів','Commit log')]),
('cognitive', ('Яка перевірка найкраще виявить помилку ділення на нуль у функції середнього?', 'Which check best detects division by zero in an averaging function?'), [('Тест із порожнім списком','A test with an empty list'),('Тест лише зі списком [2,4]','A test only with [2,4]'),('Зміна назви функції','Renaming the function'),('Зміна кольору сторінки','Changing the page colour')], ('Функція читає перший елемент списку. Який тест перевірить граничний випадок?', 'A function reads the first element of a list. Which test checks a boundary case?'), [('Передати порожній список','Pass an empty list'),('Передати тільки [1,2,3]','Pass only [1,2,3]'),('Перейменувати змінну','Rename the variable'),('Змінити README','Edit the README')]),
('activity', ('Який промпт краще задає вимоги до нового маршруту API?', 'Which prompt best specifies a new API endpoint?'), [('Додай GET /health, JSON status=ok і тест HTTP 200; не змінюй інші маршрути','Add GET /health, JSON status=ok and an HTTP 200 test; leave other routes unchanged'),('Зроби все краще','Make everything better'),('Перепиши весь код','Rewrite all code'),('Зроби API красивим','Make the API beautiful')], ('Який промпт найкраще обмежує виправлення помилки?', 'Which prompt best constrains a bug fix?'), [('Виправ обробку порожнього списку; додай тест, збережи чинний API','Fix empty-list handling; add a test and preserve the API'),('Оптимізуй усе','Optimize everything'),('Створи інший проєкт','Create a different project'),('Зміни всі функції','Change all functions')]),
('activity', ('ШІ запропонував дублювати однакову валідацію в трьох функціях. Яка зміна зменшує борг?', 'AI duplicates the same validation in three functions. Which change reduces debt?'), [('Винести спільну перевірку у функцію та додати тести','Extract shared validation and add tests'),('Скопіювати її ще раз','Copy it again'),('Видалити всі перевірки','Remove all checks'),('Приховати дублікати коментарями','Hide duplication with comments')], ('Два маршрути містять однакову бізнес-логіку. Що зробити?', 'Two endpoints contain identical business logic. What should you do?'), [('Винести спільну логіку та перевірити поведінку тестами','Extract shared logic and test behaviour'),('Дублювати третій раз','Duplicate a third time'),('Видалити один маршрут без перевірки','Remove one endpoint without checks'),('Змінити лише назви','Only rename variables')]),
('activity', ('У pull request ШІ змінив зайві файли. Яка наступна дія?', 'AI changed unrelated files in a pull request. What next?'), [('Переглянути diff, прибрати зайве, запустити тести','Review the diff, remove unrelated changes, run tests'),('Одразу злити PR','Merge immediately'),('Видалити історію Git','Delete Git history'),('Вимкнути CI','Disable CI')], ('CI впав після згенерованого виправлення. Що зробити?', 'CI fails after a generated fix. What should you do?'), [('Прочитати лог, відтворити помилку, виправити й повторити тести','Read the log, reproduce, fix and rerun tests'),('Ігнорувати збій','Ignore the failure'),('Видалити тести','Delete tests'),('Злити зміни без перевірки','Merge without verification')]),
('reflective', ('ШІ пропонує метод бібліотеки, якого немає у встановленій версії. Що перевірити?', 'AI suggests a library method missing from the installed version. What should you check?'), [('Офіційну документацію саме цієї версії','Official documentation for the installed version'),('Тільки впевненість відповіді ШІ','Only AI confidence'),('Кількість рядків коду','Number of code lines'),('Колір термінала','Terminal colour')], ('ШІ вигадує параметр API. Як підтвердити його існування?', 'AI invents an API parameter. How can you verify it exists?'), [('Зіставити з документацією версії та мінімальним тестом','Check versioned documentation and a minimal test'),('Попросити ШІ повторити назву','Ask AI to repeat the name'),('Перейменувати репозиторій','Rename the repository'),('Вважати його правильним через правдоподібність','Assume it is right because it sounds plausible')]),
('reflective', ('ШІ вставив секретний ключ у frontend. Який ризик головний?', 'AI put a secret key in frontend code. What is the main risk?'), [('Користувачі можуть прочитати ключ; треба відкликати його та зберігати на сервері','Users can read it; revoke it and store secrets on the server'),('Зростає розмір шрифту','Font size increases'),('Git перестає працювати','Git stops working'),('Ключ стає безпечним після minify','Minification makes the key safe')], ('У публічний GitHub випадково закомічено токен. Що потрібно зробити?', 'A token was accidentally committed to public GitHub. What should be done?'), [('Відкликати токен, замінити його та очистити витік','Revoke and replace the token and address the leak'),('Лише перейменувати файл','Only rename the file'),('Змінити тему IDE','Change the IDE theme'),('Додати коментар до токена','Add a comment to the token')]),
('reflective', ('Згенерований застосунок працює на одному прикладі. Який висновок обґрунтований?', 'A generated app works on one example. Which conclusion is justified?'), [('Підтверджено лише цей сценарій; інші ще потрібно перевірити','Only this case is confirmed; other cases need testing'),('Доведено повну безпеку','Complete security is proven'),('Помилки неможливі','Errors are impossible'),('Тестування не потрібне','Testing is unnecessary')], ('Усі наявні тести пройшли. Що це означає?', 'All existing tests pass. What does that mean?'), [('Перевірені сценарії пройшли; неперевірені ризики залишаються','Tested scenarios pass; untested risks remain'),('Код гарантовано без вразливостей','The code is guaranteed vulnerability-free'),('Рефакторинг більше ніколи не потрібен','Refactoring will never be needed'),('Не потрібно читати код','There is no need to review code')]),
]

def questions(token, phase, lang='uk', keys=False):
    l=int(lang=='en'); output=[]
    for i,(criterion,pre,po,post,qo) in enumerate(ITEMS):
        question, options=(pre,po) if phase=='pre' else (post,qo)
        order=list(range(4)); random.Random(f'pilot-v1:{token}:{phase}:{i}').shuffle(order)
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
        c.execute('CREATE TABLE IF NOT EXISTS pilot_v1 (token TEXT PRIMARY KEY, cohort TEXT NOT NULL, created REAL NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS pilot_results_v1 (token TEXT, phase TEXT, scores TEXT, submitted REAL, protocol INTEGER, PRIMARY KEY(token,phase))')
    def lookup(c,token):
        tables(c); r=c.execute('SELECT * FROM pilot_v1 WHERE token=?',(token,)).fetchone()
        if not r: raise HTTPException(404,'Pilot session not found')
        return r
    def state(c,token):
        r=lookup(c,token); rows=c.execute('SELECT * FROM pilot_results_v1 WHERE token=?',(token,)).fetchall()
        return {'server_time':time.time(),'cohort':r['cohort'],'results':{x['phase']:json.loads(x['scores']) for x in rows},'pre_submitted':next((x['submitted'] for x in rows if x['phase']=='pre'),None)}
    @app.post('/api/pilot/start')
    def start(x:StartPilot):
        if not x.consent or not x.student: raise HTTPException(422,'Voluntary student participation required')
        with db() as c:
            tables(c); c.execute('INSERT OR IGNORE INTO pilot_v1 VALUES (?,?,?)',(x.token,secrets.choice(['control','experimental']),time.time()))
            return state(c,x.token)
    @app.get('/api/pilot/{token}/state')
    def get_state(token:str):
        with db() as c: return state(c,token)
    @app.get('/api/pilot/{token}/questions/{phase}')
    def get_questions(token:str,phase:Literal['pre','post'],lang:Literal['uk','en']='uk'):
        with db() as c:
            s=state(c,token)
            if phase in s['results'] or (phase=='post' and 'pre' not in s['results']): raise HTTPException(409,'Phase unavailable')
            if phase=='post' and time.time()-s['pre_submitted']<600:
                raise HTTPException(409,'The 10-minute interval has not elapsed')
        return questions(token,phase,lang)
    @app.post('/api/pilot/{token}/submit/{phase}')
    def submit(token:str,phase:Literal['pre','post'],x:PilotAnswer):
        qs=questions(token,phase,keys=True)
        if set(x.answers)!={q['id'] for q in qs} or any(v not in range(4) for v in x.answers.values()): raise HTTPException(422,'Answer all questions')
        with db() as c:
            s=state(c,token)
            if phase in s['results'] or (phase=='post' and 'pre' not in s['results']): raise HTTPException(409,'Phase unavailable')
            if phase=='post' and time.time()-s['pre_submitted']<600: raise HTTPException(409,'The 10-minute interval has not elapsed')
            scores={k:sum(int(x.answers[q['id']]==q['correct']) for q in qs if q['criterion']==k) for k in CRITERIA}
            scores['total']=sum(scores.values())
            try: c.execute('INSERT INTO pilot_results_v1 VALUES (?,?,?,?,?)',(token,phase,json.dumps(scores),time.time(),int(x.followed_protocol)))
            except Exception as e:
                import sqlite3
                if isinstance(e,sqlite3.IntegrityError): raise HTTPException(409,'Already submitted')
                raise
            return state(c,token)
    @app.delete('/api/pilot/{token}')
    def delete(token:str):
        with db() as c:
            tables(c); c.execute('DELETE FROM pilot_results_v1 WHERE token=?',(token,)); c.execute('DELETE FROM pilot_v1 WHERE token=?',(token,))
        return {'deleted':True}
    def rows():
        with db() as c:
            tables(c); return [dict(r) for r in c.execute('SELECT p.cohort,p.token,a.phase,a.scores,a.protocol,a.submitted FROM pilot_v1 p LEFT JOIN pilot_results_v1 a ON p.token=a.token')]
    def pairs_data():
        pairs={}
        for r in rows():
            p=pairs.setdefault(r['token'],{'cohort':r['cohort']})
            if r['phase']: p[r['phase']]=json.loads(r['scores']); p[r['phase']+'_time']=r['submitted']; p[r['phase']+'_protocol']=bool(r['protocol'])
        return list(pairs.values())
    @app.get('/api/pilot-stats')
    def stats():
        pairs=pairs_data(); result={}
        for group in ['control','experimental']:
            subset=[p for p in pairs if p['cohort']==group]; matched=[p for p in subset if 'pre' in p and 'post' in p]; n=len(matched)
            measures={}
            for k in (*CRITERIA,'total'):
                maximum=9 if k=='total' else 3
                a=[p['pre'][k]*100/maximum for p in matched]; b=[p['post'][k]*100/maximum for p in matched]; d=[y-x for x,y in zip(a,b)]
                measures[k]={'pre':round(statistics.mean(a),2) if n>=3 else None,'post':round(statistics.mean(b),2) if n>=3 else None,'delta':round(statistics.mean(d),2) if n>=3 else None,'sd_delta':round(statistics.stdev(d),3) if n>=3 else None}
            result[group]={'enrolled':len(subset),'pre_n':sum('pre' in p for p in subset),'paired_n':n,'protocol_n':sum(p['post_protocol'] for p in matched),'measures':measures}
        return result
    def csv_response(out,name):
        return StreamingResponse(iter(['\ufeff'+out.getvalue()]),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename={name}'})
    @app.get('/api/pilot-export')
    def export():
        out=io.StringIO(); w=csv.writer(out); w.writerow(['group','criterion','enrolled','pre_n','paired_n','protocol_n','pre_mean_percent','post_mean_percent','change_pp','sd_change_pp'])
        for group,s in stats().items():
            for k,m in s['measures'].items(): w.writerow([group,k,s['enrolled'],s['pre_n'],s['paired_n'],s['protocol_n'],m['pre'],m['post'],m['delta'],m['sd_delta']])
        return csv_response(out,'pilot-aggregate.csv')
    @app.get('/api/pilot-export-paired')
    def export_paired(authorization:str|None=Header(default=None)):
        key=os.getenv('RESEARCH_EXPORT_KEY','')
        if not key or not hmac.compare_digest(authorization or '', 'Bearer '+key): raise HTTPException(403,'Research export requires a configured access key')
        out=io.StringIO(); w=csv.writer(out); w.writerow(['group','protocol_followed','interval_seconds']+[f'{phase}_{k}' for phase in ['pre','post'] for k in (*CRITERIA,'total')])
        paired=[p for p in pairs_data() if 'pre' in p and 'post' in p]; random.SystemRandom().shuffle(paired)
        for p in paired: w.writerow([p['cohort'],int(p['post_protocol']),round(p['post_time']-p['pre_time'])]+[p[phase][k] for phase in ['pre','post'] for k in (*CRITERIA,'total')])
        return csv_response(out,'pilot-paired.csv')
