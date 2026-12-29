import argparse, csv, json, os, subprocess, sys
from pathlib import Path
from datetime import datetime

ROOT=Path(__file__).resolve().parent
COLORS=["red","green","blue"]
ZH={"red":"紅色","green":"綠色","blue":"藍色"}
def move(a,b): return dict(action="move",object=a,destination=b)
def cases():
    for level in (1,2,3):
        for i in range(20):
            a=COLORS[i%3]; b=COLORS[(i+1+(i//3)%2)%3]; c=next(x for x in COLORS if x not in (a,b))
            if level==1:
                command=f"Move the {a} block to the {b} zone."
                expected=[move(a,b)]
            elif level==2:
                command=[f"Could you put the {a} cube onto the {b} square?",f"請把{ZH[a]}方塊移到{ZH[b]}區域。",f"The {b} zone should receive the {a} block.",f"Place the {a} cube on the {b} area, please."][i%4]
                expected=[move(a,b)]
            else:
                command=[f"First move the {a} block to the {b} zone, then move the {c} block to the {a} zone.",f"Move the {a} block to the {b} zone, then return that same block to its original position.",f"先將{ZH[a]}方塊移到{ZH[b]}區域，再將{ZH[c]}方塊移到{ZH[a]}區域。",f"Move the {a} block to the {b} zone, but do not move the {c} block."][i%4]
                expected=[move(a,b)]
                if i%4 in (0,2): expected.append(move(c,a))
                elif i%4==1: expected.append(dict(action="restore",object=a,destination="original"))
            yield dict(case_id=f"L{level}_{i+1:02}",difficulty=level,seed=101+i,command=command,expected=expected)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--mode",choices=["smoke","full"],default="smoke"); args=ap.parse_args()
    if not os.environ.get("GEMINI_API_KEY"): sys.exit("Set GEMINI_API_KEY first.")
    folder=ROOT/"benchmark_results"/(args.mode+"_"+datetime.now().strftime("%Y%m%d_%H%M%S")); folder.mkdir(parents=True)
    selected=list(cases()); selected=selected if args.mode=="full" else [selected[i] for i in (0,21,40)]
    (folder/"cases.json").write_text(json.dumps(selected,ensure_ascii=False,indent=2),encoding="utf-8")
    env=dict(os.environ,BENCHMARK_DIR=str(folder),PYTHONIOENCODING="utf-8")
    total=len(selected)*2; n=0
    for i,case in enumerate(selected):
        for method in (["rule","gemini"] if i%2==0 else ["gemini","rule"]):
            n+=1; print(f"[{n}/{total}] {case['case_id']} {method}",flush=True)
            payload=dict(case,method=method)
            with (folder/f"{case['case_id']}_{method}.log").open("w",encoding="utf-8") as f:
                result=subprocess.run([sys.executable,str(ROOT/"benchmark_worker.py"),json.dumps(payload,ensure_ascii=True)],cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT)
            if result.returncode: sys.exit(f"Worker failed. Check logs in {folder}")
    print("Finished:",folder)
if __name__=="__main__": main()
