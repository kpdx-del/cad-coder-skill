"""Run this script with the CAD environment's Python; run from the benchmark directory."""
from pathlib import Path
import json, os, subprocess, sys, time, pstats
ROOT=Path(__file__).resolve().parent
SCRIPTS=("bearing_profiles","textbook_bearing_detail")
ENV=dict(os.environ, PYTHONHASHSEED="0", PYTHONUTF8="1", SOURCE_DATE_EPOCH="1700000000",
         PYTHONPATH=str(ROOT/"seed-control")+os.pathsep+os.environ.get("PYTHONPATH",""),
         MPLCONFIGDIR=str(ROOT/"mpl-cache"))
(ROOT/"mpl-cache").mkdir(exist_ok=True)

def launch(ver, script, profile=False, imports=False):
    args=[sys.executable]
    if profile: args+=["-m","cProfile","-o",str(ROOT/(script+".prof"))]
    if imports: args+=["-c","import sys;sys.path.insert(0,'examples');import "+script]
    else: args+=["examples/"+script+".py"]
    t=time.perf_counter()
    proc=subprocess.run(args,cwd=ROOT/ver,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    dt=time.perf_counter()-t
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode("utf8","replace"))
    return dt

def main():
    mode=sys.argv[1]
    if mode=="baseline":
        for s in SCRIPTS:
            print(s,"first",launch("baseline",s),flush=True)
            print(s,"warm-fs",launch("baseline",s),flush=True)
            launch("baseline",s,profile=True)
            stats=pstats.Stats(str(ROOT/(s+".prof"))).strip_dirs().sort_stats("cumulative")
            with (ROOT/(s+"-profile.txt")).open("w",encoding="utf8") as out:
                stats.stream=out
                stats.print_stats(110)
    elif mode=="compare":
        n=int(sys.argv[2]) if len(sys.argv)>2 else 7
        allrows=[]
        for v in ("candidate","baseline"):
            for s in SCRIPTS: launch(v,s)
        for i in range(n):
            for s in (SCRIPTS if i%2==0 else SCRIPTS[::-1]):
                for v in (("baseline","candidate") if i%2==0 else ("candidate","baseline")):
                    sec=launch(v,s)
                    allrows.append(dict(round=i+1,version=v,script=s,seconds=sec))
                    (ROOT/"timings.json").write_text(json.dumps(allrows,indent=2))
                    print(i+1,s,v,round(sec,4),flush=True)
    elif mode=="batch":
        # One interpreter per example, same input; regenerate all four files per job.
        code = """import importlib,json,sys,time
sys.path.insert(0,'examples')
t=time.perf_counter()
module=importlib.import_module(sys.argv[1])
load_s=time.perf_counter()-t
jobs=[]
for _ in range(6):
    import random
    random.seed(233)
    t=time.perf_counter()
    module.main()
    jobs.append(time.perf_counter()-t)
print(json.dumps(dict(import_s=load_s, jobs_s=jobs)))"""
        results={}
        for s in SCRIPTS:
            start=time.perf_counter()
            out=subprocess.check_output([sys.executable,"-c",code,s],cwd=ROOT/"candidate",env=ENV)
            results[s]=json.loads(out)
            results[s]["wall_s"]=time.perf_counter()-start
        (ROOT/"batch.json").write_text(json.dumps(results,indent=2))
        print(json.dumps(results))
    elif mode=="imports":
        print(json.dumps({s:[launch("baseline",s,imports=True) for i in range(5)] for s in SCRIPTS}))
if __name__=="__main__": main()
