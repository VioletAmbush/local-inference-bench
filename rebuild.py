"""Recompute the benchmark from sanitized measurements. No GPU, engine or network required."""
import csv
import hashlib
import json
from pathlib import Path
from statistics import median
from bisect import bisect_left, bisect_right

from retrieval_stats import groups, scored, items
from retrieval_workload import cases

ROOT = Path(__file__).resolve().parent
DEST = ROOT/"derived"
NAMES = {"base":"ISTA-DASLab IQ3_S", "v1":"DavidAU V1 IQ3_S", "d3":"DavidAU V2 IQ3_S",
         "v2":"DavidAU V2 UD-IQ4_XS", "u4":"Unsloth UD-IQ4_XS"}
SIZES = (4096,16384,32768,65536,128000,256000)
PROFILES = ("stock","uv")


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    return json.loads(path.read_bytes())


def data(path):
    with path.open(newline="",encoding="utf8") as f:
        return list(csv.DictReader(f))


def table(name, items):
    with (DEST/name).open("w",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(items[0]))
        writer.writeheader()
        for row in items:
            writer.writerow({k:round(v,6) if type(v)==float else v for k,v in row.items()})


def body(case):
    return dict(messages=[dict(role="user",content=case["content"])],max_tokens=case["max_tokens"],
                stream=True,stream_options=dict(include_usage=True))


def inputs():
    corp=ROOT/"corpus"
    docs=read(corp/"original-v1.json")["cases"]+read(corp/"context-256k/prompts.json")["cases"][1:]
    plans={"B":read(corp/"sustained.json"),"D":{},"CE":{},"F":{}}
    for case in docs:
        for tag,allowed in (("D",("warmup","D")),("CE",("warmup","C","E"))):
            if case["stage"] in allowed:
                plans[tag][case["label"]]=body(case)
    f={r["label"]:r for r in cases()}
    plans["F"]={k:body(v) for k,v in f.items()}
    return plans,f


def joules(times,power,a,b):
    # Midpoints of one-second average readings. Integrate piecewise linearly.
    if b-a<4 or times[0]>a or times[-1]<b:
        return None
    energy=0.
    for i in range(bisect_right(times,a)-1,bisect_left(times,b)):
        x,y=times[i:i+2]
        if not 0<y-x<=1.6:
            return None
        u,v=max(a,x),min(b,y)
        energy+=(v-u)*(power[i]+(power[i+1]-power[i])*((u+v)/2-x)/(y-x))
    return energy


def stream(path,model,plans,phases):
    meta=read(path/"run.json")
    key,cond,tag=(meta[x] for x in ("model","profile","stage"))
    require(path==ROOT/"data"/key/cond/tag and meta["window"]==(262144 if tag in ("D","F") else 131072),
            "Profile mismatch")
    g=data(path/"gpu.csv")
    hw=data(path/"hwinfo.csv")
    if tag=="F":
        version=meta["guard_version"]
        require(version in (5,6),"Unexpected retrieval guard")
        expected=dict(gpu_c=83,hotspot_c=100,memory_junction_c=105 if version==6 else 102)
        require(meta["cutoffs_c"]==expected and hw and
                all(0<float(r[field])<limit for r in hw for field,limit in expected.items()),
                "Retrieval temperature cutoff or sensor mismatch")
    times=[float(e["seconds"])-.5 for e in g]
    power=[float(e["power_w"]) for e in g]
    require(all(x<y for x,y in zip(times,times[1:])),"GPU timestamps")
    for phase in ("load","idle"):
        start,end=meta["windows_s"][phase]
        duration=end-start
        require(duration>0,"Phase timing")
        energy=joules(times,power,start,end)
        phases.append(dict(key=key,profile=cond,stage=tag,phase=phase,start_s=start,end_s=end,
                           seconds=duration,gpu_j=energy,board_w=energy/duration if energy is not None else None))
    records=read(path/"requests.json")
    require(len({q["label"] for q in records})==len(records),"Duplicate request")
    if tag=="B":
        require([r["label"] for r in records]==list(plans["B"])[:len(records)],"B order")
    else:
        require(set(q["label"] for q in records)==set(plans[tag]),"Incomplete workload "+tag)
    out=[]
    for q in records:
        label=q["label"]
        payload=dict(model=model,**plans[tag][label])
        sha=hashlib.sha256(json.dumps(payload,separators=(",",":")).encode()).hexdigest()
        require(q["request_sha256"]==sha and q["done"] and q["http"]==200 and not q["error"],
                f"Payload or transport mismatch {key} {tag} {label}")
        if label in ("smoke","warmup","pilot"):
            continue
        u,t=q["usage"],q["timings"]
        a,b=q["start"],q["end"]
        n=u["completion_tokens"]
        require(u["prompt_tokens"]==t["prompt_n"] and t["cache_n"]==0 and t["predicted_n"]==n
                and 0<n<=payload["max_tokens"] and u["prompt_tokens"]+n<=meta["window"]
                and q["finish"] in ("length","stop") and abs((b-a)-q["total_s"])<=.05,
                f"Token or timing mismatch {key} {tag} {label}")
        j=joules(times,power,a,b)
        if tag in ("B","D"):
            require(n==512 and q["finish"]=="length" and q.get("first_visible_s") is None
                    and u["completion_tokens_details"]["reasoning_tokens"]==n,
                    "Unexpected output in throughput test")
        samples=[h for h in hw if a<=float(h["seconds"])<b]
        def peak(field):
            return max((float(h[field]) for h in samples if h.get(field)),default=None)
        out.append(dict(key=key,profile=cond,stage=tag,label=label,target=q.get("target",4096),
            rep=q.get("rep"),valid=True,start_s=a,input=u["prompt_tokens"],output=n,
            reasoning=u["completion_tokens_details"]["reasoning_tokens"],reused=t["cache_n"],
            finish=q["finish"],prefill=t["prompt_per_second"],decode=t["predicted_per_second"],
            first_s=q["ttft_s"],answer_s=q.get("first_visible_s"),latency_s=q["total_s"],
            gpu_j=j,counter_j=q["counter_j"],core_c=peak("gpu_c"),hotspot_c=peak("hotspot_c"),
            memory_c=peak("memory_junction_c"),expert_hit=q["expert_hit_pct"],request_sha256=sha))
    return out


def reduce_group(rows):
    energy=sum(r["gpu_j"] for r in rows)
    seconds=sum(r["latency_s"] for r in rows)
    vals=dict(n=len(rows),gpu_j=energy,total_s=seconds,active_w=energy/seconds,
              output_per_gpu_j=sum(r["output"] for r in rows)/energy,
              mean_first_s=sum(r["first_s"] for r in rows)/len(rows),
              counter_j=sum(r["counter_j"] for r in rows),output=sum(r["output"] for r in rows))
    for field in ("input","prefill","first_s","decode","latency_s"):
        numbers=[r[field] for r in rows]
        vals.update({field:median(numbers),field+"_min":min(numbers),field+"_max":max(numbers)})
    for field in ("core_c","hotspot_c","memory_c"):
        vals[field]=max(r[field] for r in rows if r[field] is not None)
    return vals


def pair(label,key,sets):
    s,u=sets["stock"],sets["uv"]
    require(len(s)==len(u) and all(
            x["label"]==y["label"] and x["input"]==y["input"] and x["request_sha256"]==y["request_sha256"]
            and x["reasoning"]==y["reasoning"]==x["output"]==y["output"]==512 for x,y in zip(s,u)),
            "Unmatched work "+label)
    a,b=reduce_group(s),reduce_group(u)
    return dict(key=key,group=label,pairs=len(s),
                **{"stock_"+k:v for k,v in a.items()},**{"uv_"+k:v for k,v in b.items()},
                **{"pct_"+k:100*(b[k]/a[k]-1) for k in ("gpu_j","counter_j","active_w","total_s","decode")},
                saving_pairs=sum(x["gpu_j"]>y["gpu_j"] for x,y in zip(s,u)))


def calculate():
    models=read(ROOT/"data/models.json")
    plans,f=inputs()
    blocks={}
    trials=[]
    visible=[]
    retrieval=[]
    answers=[]
    sanity=[]
    phases=[]
    for key in NAMES:
        for p in PROFILES:
            base=ROOT/"data"/key/p
            model=models[key]["profile"]["model_name"]
            fixtures=data(base/"A/fixtures.csv")
            require(len(fixtures)==22,"Missing fixtures")
            checks=[r for r in fixtures if r["phase"]=="sanity"]
            require(len(checks)==12 and sum(r["phase"]=="performance" for r in fixtures)==9,"Fixture coverage")
            sanity.append(dict(key=key,profile=p,passed=sum(r["passed"]=="True" for r in checks),total=len(checks)))
            for tag in ("B","D","CE"):
                rr=stream(base/tag,model,plans,phases)
                trials.extend(rr)
                blocks[key,p,tag]=rr
            for prefix in ("C","E_code","E_creative","E_reasoning","E_chat"):
                subset=[r for r in rr if r["label"].startswith(prefix)]
                require(len(subset)==3,"Task count")
                times=[r["answer_s"] for r in subset if r["answer_s"] is not None]
                visible.append(dict(key=key,profile=p,task=prefix,n=len(subset),visible=len(times),
                    finished=sum(r["finish"]=="stop" and r["answer_s"] is not None for r in subset),
                    visible_s=median(times) if times else None,visible_min=min(times) if times else None,
                    visible_max=max(times) if times else None,
                    first_s=median(r["first_s"] for r in subset),median_output=median(r["output"] for r in subset)))
            if p=="uv":
                raw=read(base/"F/requests.json")
                require([x["label"] for x in raw]==list(f),"F order")
                for r,q in zip(stream(base/"F",model,plans,phases),raw[2:],strict=True):
                    c=f[q["label"]]
                    require(c["expected_prompt"]==r["input"] and c["target"]==r["target"] and c["rep"]==r["rep"],"F length")
                    retrieval.append(dict(**r,**scored(c,q)))
                    answers.extend(dict(key=key,profile=p,**item) for item in items(c,q))
    n=min(len(blocks[k,p,"B"]) for k in NAMES for p in PROFILES)
    require(n==81,"Unexpected shared count")
    paired=[]
    for tag,size in [("B",None),("D",None)]+[("D",s) for s in SIZES]:
        label="B" if tag=="B" else "D "+str(size or "all")
        merged={p:[] for p in PROFILES}
        common=set()
        for key in NAMES:
            part={}
            for p in PROFILES:
                block=blocks[key,p,tag]
                rr=block[:n] if tag=="B" else [r for r in block if not size or r["target"]==size]
                require(len(rr)==(n if tag=="B" else 3 if size else 18),"Pair coverage")
                common.add(tuple((r["label"],r["input"]) for r in rr))
                merged[p].extend(rr)
                part[p]=rr
            paired.append(pair(label,key,part))
        require(len(common)==1,"Cross-model coverage")
        paired.append(pair(label,"all",merged))
    require((len(trials),len(retrieval),len(answers),len(phases))==(1183,75,375,70),"Coverage changed")
    return trials,paired,visible,sanity,retrieval,answers,phases


def retrieval_summary(records):
    # Each capture has its own denominator, including all incorrect replies.
    batches={}
    for r in records:
        batches.setdefault((r["key"],r["profile"]),[]).append(r)
    return [dict(key=key,profile=profile,group=size,**metrics)
            for (key,profile),batch in batches.items()
            for size,metrics in groups(batch).items()]


def sweep_conditions():
    """Report sampled board memory and loaded operating points for Test D."""
    rows=[]
    for p in PROFILES:
        combined_mem,combined_hw=[],[]
        def summary(key,memory,sensors):
            require(memory and sensors,"Missing context telemetry")
            return dict(key=key,profile=p,stage="D",gpu_samples=len(memory),
                        vram_min_mib=min(memory),vram_max_mib=max(memory),
                        hwinfo_min_load_pct=90,hwinfo_samples=len(sensors),
                        median_core_v=median(float(s["gpu_core_v"]) for s in sensors),
                        median_clock_mhz=median(float(s["gpu_clock_mhz"]) for s in sensors))
        for key in NAMES:
            path=ROOT/"data"/key/p/"D"
            intervals=[(q["start"],q["end"]) for q in read(path/"requests.json")
                       if q["label"].startswith("D_")]
            require(len(intervals)==18,"Expected all active D intervals")
            def active(name):
                for sample in data(path/name):
                    t=float(sample["seconds"])
                    if any(start<=t<end for start,end in intervals):
                        yield sample
            mem=[float(s["vram_mib"]) for s in active("gpu.csv") if s["vram_mib"]]
            hw=[s for s in active("hwinfo.csv") if s["gpu_load_pct"] and
                float(s["gpu_load_pct"])>=90 and s["gpu_core_v"] and s["gpu_clock_mhz"]]
            rows.append(summary(key,mem,hw))
            combined_mem.extend(mem)
            combined_hw.extend(hw)
        rows.append(summary("all",combined_mem,combined_hw))
    return rows


def main():
    from figure import draw
    from trends import sustained, charts
    trials,paired,visible,sanity,retrieval,answers,phases=calculate()
    DEST.mkdir(exist_ok=True)
    table("trials.csv",trials)
    table("paired.csv",paired)
    table("answers.csv",visible)
    table("fixtures.csv",sanity)
    table("retrieval-items.csv",answers)
    table("retrieval.csv",retrieval)
    table("retrieval-summary.csv",retrieval_summary(retrieval))
    table("phases.csv",phases)
    table("conditions.csv",sweep_conditions())
    bins=sustained(trials,NAMES,PROFILES)
    table("sustained.csv",bins)
    draw(DEST,paired,NAMES)
    charts(DEST,bins,paired,NAMES,SIZES,PROFILES)
    print(len(trials),"B to E requests and",len(retrieval),"F requests verified")


if __name__=="__main__":
    main()
