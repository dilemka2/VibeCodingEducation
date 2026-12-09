"""Run from project root after installing requirements-dev.txt. No research DB is touched."""
import argparse,csv,os,platform,socket,statistics,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',required=True);parser.add_argument('--runs',type=int,default=5);parser.add_argument('--output',default='benchmark.csv');args=parser.parse_args()
    if not 1<=args.runs<=50: parser.error('runs must be 1..50')
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        env={**os.environ,'DB_PATH':str(Path(d)/'bench.db')}
        for i in range(args.runs):
            with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
            t=time.perf_counter();p=subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(port),'--no-access-log'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                while True:
                    if p.poll() is not None or time.perf_counter()-t>30:raise RuntimeError('Server failed to start')
                    try:
                        with urllib.request.urlopen(f'http://127.0.0.1:{port}/health',timeout=.5) as r:
                            if r.status==200:break
                    except OSError: time.sleep(.02)
                rows.append((args.label,'startup_to_health',i+1,round(time.perf_counter()-t,4)))
            finally:p.terminate();p.wait(timeout=10)
            t=time.perf_counter();subprocess.run([sys.executable,'-m','pytest','-q'],check=True,env=env,stdout=subprocess.DEVNULL);rows.append((args.label,'pytest_process',i+1,round(time.perf_counter()-t,4)))
    with open(args.output,'w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['environment','metric','run','seconds','platform','python']);w.writerows([(*r,platform.platform(),platform.python_version()) for r in rows])
    for metric in ('startup_to_health','pytest_process'):
        vals=[r[3] for r in rows if r[1]==metric];print(metric,'median=',statistics.median(vals),'min=',min(vals),'max=',max(vals),'seconds')
if __name__=='__main__':main()
