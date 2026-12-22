"""Rebuild the full sustained runs and two standalone figures with no plotting packages."""
from html import escape
from statistics import median


def sustained(trials, names, profiles):
    rows = []
    periods = [(str(i+1),i,i+1) for i in range(15)] + [("first3",0,3),("last3",12,15)]
    for key in names:
        for p in profiles:
            run = [r for r in trials if (r["key"],r["profile"],r["stage"]) == (key,p,"B")]
            start = run[0]["start_s"]
            if not run[-1]["start_s"] < start+900 <= run[-1]["start_s"]+run[-1]["latency_s"]:
                raise ValueError("Unexpected sustained run duration")
            for period,a,b in periods:
                group = [r for r in run if start+60*a <= r["start_s"] < start+60*b]
                time = sum(r["latency_s"] for r in group)
                energy = sum(r["gpu_j"] for r in group)
                rates = [r["decode"] for r in group]
                rows.append(dict(key=key,profile=p,period=period,n=len(group),active_s=time,
                                 decode=median(rates),decode_min=min(rates),decode_max=max(rates),
                                 gpu_j=energy,board_w=energy/time,
                                 **{f:max(r[f] for r in group) for f in ("core_c","hotspot_c","memory_c")}))
    return rows


INK, MUTED, SEA, ORANGE, GRID = "#112f42", "#435e70", "#007873", "#c35c15", "#d5e1e4"
COLORS = {"stock":INK, "uv":ORANGE}


class Svg:
    def __init__(self, height, tag, title, subtitle, desc):
        self.lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>',
            '<rect width="100%" height="100%" rx="14" fill="#f9fbfb"/>',
            '<g font-family="Segoe UI, Arial, sans-serif">']
        self.text(42,43,"RTX 3090     /     QWEN3.8-FLASH-NEXT     /     "+tag,16,SEA,700)
        self.text(42,94,title,34,INK,700)
        self.text(42,129,subtitle,19,MUTED)
        for x,p,label in [(913,"stock","Stock"),(1030,"uv","825 mV")]:
            self.point(x,37,p,6)
            self.text(x+16,43,label,18,INK,600)
        self.line(42,156,1158,156,GRID,2)

    def text(self,x,y,label,size=17,color=INK,weight=400,anchor="start"):
        self.lines.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(str(label))}</text>')

    def line(self,x,y,u,v,color=GRID,width=1):
        self.lines.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{u:.2f}" y2="{v:.2f}" stroke="{color}" stroke-width="{width}"/>')

    def point(self,x,y,p,r):
        if p=="stock":
            self.lines.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{INK}"/>')
        else:
            self.lines.append(f'<rect x="{x-r:.2f}" y="{y-r:.2f}" width="{2*r}" height="{2*r}" fill="{ORANGE}"/>')

    def panel(self,left,top,height,title,ticks):
        self.text(left,top,title,22,INK,700)
        def y(value):
            if not ticks[0] <= value <= ticks[-1]:
                raise ValueError("Observation outside chart")
            return top+35+height*(ticks[-1]-value)/(ticks[-1]-ticks[0])
        for tick in ticks:
            self.text(left+38,y(tick)+6,tick,16,MUTED,400,"end")
            self.line(left+50,y(tick),left+527,y(tick))
        return y

    def save(self,path):
        path.write_bytes(("\n".join([*self.lines,"</g></svg>"])+"\n").encode())


def charts(dest,bins,paired,names,sizes,profiles):
    by = {(r["key"],r["group"]):r for r in paired}
    fig = Svg(650,"TEST D","How input length changed generation speed and energy",
              "262,144-token window   ·   512 reasoning tokens per request   ·   Three prompts per build at each size",
              "At 256K input the stock build medians ranged from 76.8 to 87.8 tokens per second. "
              "The mean GPU board energy per request was 10.20 Wh at stock and 9.25 Wh at 825 mV.")
    speed = fig.panel(42,202,264,"Decode speed  ·  tokens/s",(65,75,85,95,105))
    power = fig.panel(630,202,264,"Mean board energy  ·  Wh per request",(0,3,6,9,12))
    fig.line(601,184,601,535)
    for i,(size,label) in enumerate(zip(sizes,("4K","16K","32K","64K","128K","256K"),strict=True)):
        group = "D "+str(size)
        x = 130+80*i
        for offset in (0,588):
            fig.text(x+offset,532,label,17,MUTED,500,"middle")
        for p,dx in zip(profiles,(-12,12),strict=True):
            values = [by[key,group][p+"_decode"] for key in names]
            color = COLORS[p]
            u = x+dx
            low,high = speed(min(values)),speed(max(values))
            fig.line(u,low,u,high,color,2)
            for v in (low,high):
                fig.line(u-6,v,u+6,v,color,2)
            fig.point(u,speed(median(values)),p,5)
            all_rows = by["all",group]
            wh = all_rows[p+"_gpu_j"]/3600/all_rows["pairs"]
            fig.line(u+588,power(0),u+588,power(wh),color,19)
    fig.line(42,557,1158,557)
    fig.text(42,593,"Input tokens, rounded   ·   Each marker is the median of five build medians. Whiskers span those medians.",18,INK,600)
    fig.text(42,626,"Bars average 15 requests per profile and size. Energy includes prompt processing and generation on the GPU board.",17,MUTED)
    fig.save(dest/"sweep.svg")

    fig = Svg(852,"TEST B","Fifteen minutes of continuous single-stream inference",
              "About 4K input tokens   ·   512 reasoning tokens per request   ·   Each point summarizes five builds",
              "Stock and 825 mV generation speed, GPU board power, core and memory junction temperature by minute. "
              "Core temperatures separated more than the memory temperatures.")
    for x,y,title,field,ticks in (
            (42,202,"Decode speed  ·  tokens/s","decode",(78,81,84,87,90)),
            (630,202,"Active board power  ·  W","board_w",(165,170,175,180,185,190)),
            (42,492,"Peak GPU core  ·  °C","core_c",(58,62,66,70,74)),
            (630,492,"Peak memory junction  ·  °C","memory_c",(72,78,84,90,96))):
        scale = fig.panel(x,y,165,title,ticks)
        for i in (1,3,5,7,9,11,13,15):
            fig.text(x+58+33*(i-1),y+227,i,16,MUTED,400,"middle")
        for p in profiles:
            last = None
            for minute in range(1,16):
                vals = [r[field] for r in bins if r["profile"]==p and r["period"]==str(minute)]
                if len(vals)!=len(names):
                    raise ValueError("Missing minute")
                point = (x+58+33*(minute-1),scale(median(vals)))
                if last:
                    fig.line(*last,*point,COLORS[p],2.5)
                fig.point(*point,p,5 if p=="stock" else 3.5)
                last = point
    fig.line(42,746,1158,746)
    fig.text(42,783,"Minute of request start after warm-up   ·   Each line shows the median across five separate runs.",18,INK,600)
    fig.text(42,818,"Within each run and minute, points use median decode, time-weighted power and peak temperatures. Axes differ.",17,MUTED)
    fig.save(dest/"sustained.svg")
