"""A deterministic SVG chart with native text and no external dependencies."""
from html import escape


def timeline(dest,summary):
    """Duration of a mean 256K stock request, split at first token arrival."""
    total=summary["stock_total_s"]/summary["pairs"]
    wait=summary["stock_mean_first_s"]
    tail=total-wait
    width=1030*wait/total
    doc=f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 270" width="1120" height="270" role="img" aria-labelledby="title desc">
<title id="title">Where a 256K request spent its time</title>
<desc id="desc">At stock, the first token took {wait:.1f} seconds on average. The stream ended {tail:.1f} seconds later. The output contained only reasoning.</desc>
<rect width="1120" height="270" rx="12" fill="#f2f7f6"/>
<g font-family="Segoe UI, Arial, sans-serif" fill="#112f42">
<g font-size="18" letter-spacing="1.4" font-weight="600">
<text x="45" y="46" fill="#006860">256K INPUT   /   MEAN OF 15 STOCK REQUESTS</text>
<text x="1075" y="46" text-anchor="end">{total:.1f} s TOTAL</text>
</g>
<text x="44" y="119" font-size="48" font-weight="700">{wait:.1f} s<tspan dx="16" font-size="24" font-weight="400">to the first token</tspan></text>
<text x="1075" y="119" text-anchor="end" font-size="24">Then<tspan dx="12" font-size="40" font-weight="700" fill="#a74b20">{tail:.1f} s</tspan><tspan dx="12">to finish</tspan></text>
<rect x="45" y="149" width="{width:.3f}" height="32" fill="#007873"/>
<rect x="{45+width:.3f}" y="149" width="{1030-width:.3f}" height="32" fill="#c35c15"/>
<path d="M{45+width:.3f} 144v42" stroke="#f2f7f6" stroke-width="3"/>
<text x="45" y="230" font-size="22" font-weight="600" fill="#006860">{wait/total:.1%} of request time before the first token</text>
<text x="1075" y="230" font-size="21" fill="#435e70" text-anchor="end">512 reasoning tokens · No visible answer</text>
</g></svg>
"""
    (dest/"latency.svg").write_bytes(doc.encode("utf8"))


def draw(dest, paired, names):
    ink="#112f42"
    muted="#465f70"
    sea="#007873"
    pale="#e1e9e9"
    orange="#dc7926"
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="650" viewBox="0 0 1200 650" role="img" aria-labelledby="title desc">',
         '<title id="title">RTX 3090 latency by input length and generation rate by build</title>',
         '<desc id="desc">At 256K input, almost 95 percent of active time passed before the first generated token. Build medians span 76.8 to 87.8 tokens per second at stock and 72.0 to 79.7 at 825 mV.</desc>',
         '<rect width="1200" height="650" rx="14" fill="#f9fbfb"/>',
         '<g font-family="Segoe UI, Arial, sans-serif">']
    def text(x,y,label,size=17,color=ink,weight=400,anchor="start"):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(label))}</text>')
    def box(x,y,w,h,c):
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{c}"/>')
    def dot(x,y,color):
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{color}"/>')
    text(42,43,"RTX 3090    /    QWEN3.8-FLASH-NEXT    /    STRATA 0.1.73",16,sea,700)
    text(42,93,"At 256K, the first token took most of the time",35,ink,700)
    text(42,127,"One stream   ·   262,144-token window   ·   512 reasoning tokens per request   ·   No prompt reuse",19,muted)
    box(42,155,1116,2,pale)
    box(607,187,1,345,pale)
    text(42,202,"Mean time per request",23,ink,700)
    text(42,231,"Stock, 15 requests per input size",17,muted)
    text(639,202,"Median decode at 256K",23,ink,700)
    text(639,231,"Three prompts per build and profile",17,muted)
    box(43,254,14,14,sea)
    text(65,267,"To first token",16)
    box(205,254,14,14,orange)
    text(227,267,"Remaining time",16)
    dot(647,261,ink)
    text(662,267,"Stock",16)
    dot(753,261,orange)
    text(768,267,"825 mV",16)
    by_group={(r["key"],r["group"]):r for r in paired}
    sizes=(4096,16384,32768,65536,128000,256000)
    for i,n in enumerate(sizes):
        r=by_group["all","D "+str(n)]
        y=307+i*39
        total=r["stock_total_s"]/r["pairs"]
        wait=r["stock_mean_first_s"]
        text(96,y+6,("4K","16K","32K","64K","128K","256K")[i],17,ink,600,"end")
        box(111,y-9,378,18,pale)
        box(111,y-9,wait*3.15,18,sea)
        box(111+wait*3.15,y-9,(total-wait)*3.15,18,orange)
        text(568,y+6,f"{total:.1f} s",17,ink,600,"end")
    def px(val):
        return 887+11.5*(val-68)
    for tick in (70,75,80,85,90):
        x=px(tick)
        box(x,300,1,205,pale)
        text(x,532,tick,15,muted,400,"middle")
    for i,key in enumerate(names):
        r=by_group[key,"D 256000"]
        a,b=r["stock_decode"],r["uv_decode"]
        y=309+i*47
        text(639,y+6,names[key],16,ink,600)
        box(px(b),y-2,px(a)-px(b),4,"#9aaeb6")
        dot(px(a),y,ink)
        dot(px(b),y,orange)
        text(px(b)-11,y+6,f"{b:.1f}",16,"#9f490d",600,"end")
        text(px(a)+11,y+6,f"{a:.1f}",16,ink,600)
    text(111,539,"Seconds, from request to stream end",15,muted)
    text(639,532,"Generated tokens per second",15,muted)
    box(42,562,1116,1,pale)
    r=by_group["all","D 256000"]
    timeline(dest,r)
    frac=r["stock_mean_first_s"]*r["pairs"]/r["stock_total_s"]
    text(42,598,f"At stock, {frac:.1%} of 256K request time elapsed before the first token arrived.",20,ink,700)
    text(42,628,"The first generated token was reasoning. These requests ended at the output cap without visible answers.",17,muted)
    out.append("</g></svg>")
    (dest/"context.svg").write_bytes(("\n".join(out)+"\n").encode())
