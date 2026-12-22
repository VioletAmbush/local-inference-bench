"""Deterministic reductions for Test F. No local runtime dependencies."""
import re
from statistics import median
import json
from retrieval_workload import KINDS, SIZES
from retrieval_score import score


def scored(case, raw):
    ans = raw["visible_answer"]
    s = score(case, ans, raw["finish"])
    if (len(ans) != raw["answer_chars"] or bool(ans.strip()) != (raw["first_visible_s"] is not None)
            or raw["score"] != s):
        raise ValueError("Visible response mismatch for "+case["label"])
    return dict(**s["status"], **{k:v for k,v in s.items() if k != "status"})


def items(case, raw):
    """Trace a predicted receipt back to its unique source ticket when possible."""
    result = scored(case,raw)
    answer = raw["visible_answer"].strip()
    if answer.startswith("```"):
        answer = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer, flags=re.I)
    obj = json.loads(answer) if result["parsed"] else {}
    by_code = {code:ticket for ticket,code in
               re.findall(r"^Ticket (\d{6}) \| receipt (\d{6})$",case["content"],re.M)}
    for letter,kind in case["kinds"].items():
        requested = [str(x) for x in case["queries"][letter]]
        value = str(obj.get(letter,""))
        sources = [by_code.get(s,"") for s in value.split("/")]
        neighbor = (len(requested)==len(sources)==1 and len(sources[0])==6
                    and sum(a!=b for a,b in zip(sources[0],requested[0]))==1)
        yield dict(label=case["label"],input=case["expected_prompt"],question=letter,kind=kind,
                   requested="/".join(requested),expected=case["expected"][letter],observed=value,
                   source_tickets="/".join(sources),one_digit_neighbor=neighbor,
                   result=result[kind],finish=raw["finish"])


def aggregate(records):
    if not records:
        raise ValueError("Empty group")
    def values(k):
        return [r[k] for r in records if r[k] is not None]
    def mid(k):
        return median(values(k)) if values(k) else None
    def total(k):
        return sum(values(k)) if len(values(k))==len(records) else None
    def peak(k):
        return max(values(k)) if values(k) else None
    n = len(records)
    success = total("success")
    j = total("gpu_j")
    return dict(requests=n, exact=total("correct"), possible=n*len(KINDS),
                **{k:sum(r[k]=="correct" for r in records) for k in KINDS},
                false_positive=sum(r["absent"]=="false_positive" for r in records),
                unanswered=n-total("visible"), unparsed=total("visible")-total("parsed"),
                capped=total("capped"), natural=total("complete"), strict_success=success,
                first_s=mid("first_s"), visible_s=mid("answer_s"), latency_s=mid("latency_s"),
                decode=mid("decode"), prefill=mid("prefill"), output=total("output"),
                reasoning=total("reasoning"), gpu_j=j, counter_j=total("counter_j"),
                gpu_w=j/total("latency_s") if j else None, gpu_j_per_success=j/success if success and j else None,
                core_c=peak("core_c"),hotspot_c=peak("hotspot_c"),memory_c=peak("memory_c"))


def groups(rows):
    timed = [r for r in rows if r["rep"]]
    if (len(timed)!=15 or not all(r["valid"] for r in timed) or
        {(r["target"],r["rep"]) for r in timed}!={(n,i) for n in SIZES for i in range(1,6)}):
        raise ValueError("Need all 15 valid attempts including capped and malformed replies")
    return {**{str(n):aggregate([r for r in timed if r["target"]==n]) for n in SIZES},
            "all":aggregate(timed)}
