#!/usr/bin/env python3
"""Refresh the profile using the last twelve calendar months, including this month."""
import calendar
import hashlib
import json
import os
from datetime import date, datetime, timedelta, timezone
from math import pi, sin
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent
QUERY = """query($login:String!, $from:DateTime!, $to:DateTime!){
  user(login:$login){contributionsCollection(from:$from, to:$to){
    contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
  }}
}"""


def first_month(today):
    return date(today.year - (today.month < 12), today.month % 12 + 1, 1)


def fetch(now):
    start = first_month(now.date())
    variables = {
        "login": os.environ.get("GH_USER", "sanwal7887535-bot"),
        "from": start.isoformat() + "T00:00:00Z",
        "to": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    req = Request("https://api.github.com/graphql",
                  data=json.dumps(dict(query=QUERY, variables=variables)).encode(),
                  headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                           "Content-Type": "application/json", "User-Agent": "profile-activity"})
    with urlopen(req, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise ValueError("GitHub did not return a complete calendar")
    result = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return validate(result, start, now.date())


def validate(result, start, end):
    days = {}
    for week in result["weeks"]:
        for day in week["contributionDays"]:
            d = date.fromisoformat(day["date"])
            n = day["contributionCount"]
            if d in days or type(n) is not int or n < 0:
                raise ValueError("Invalid contribution record")
            if start <= d <= end:
                days[d] = n
    if len(days) != (end - start).days + 1 or sum(days.values()) != result["totalContributions"]:
        raise ValueError("Missing dates or inconsistent total. Keeping the last good chart.")
    return days


def text(x, y, value, size, color="#231d18", weight=500, anchor="start", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}" {extra}>{value}</text>')


LOGO = '''<g fill="none">
        <defs>
          <linearGradient id="branchGlass" x1=".12" x2=".85" y1="0" y2="1">
            <stop stop-color="#ffcc71"/><stop offset=".34" stop-color="#ff932c"/><stop offset=".74" stop-color="#ff5600"/><stop offset="1" stop-color="#b93203"/>
          </linearGradient>
        </defs>
        <rect x="1" y="1" width="40" height="40" rx="13" fill="url(#branchGlass)" stroke="#e8620d"/>
        <rect x="2.4" y="2.4" width="37.2" height="37.2" rx="11.5" stroke="#ffdb97"/>
        <path d="M2 18Q24 26 40 10Q39 1 28 2H14Q2 2 2 14Z" fill="#fff1b9" opacity=".27"/>
        <g stroke="#fffbed" stroke-linejoin="round" stroke-width="2.5"><path d="M14 15v12m0 0c0-9 14-2 14-11"/>
          <circle cx="14" cy="12" r="3"/><circle cx="14" cy="30" r="3"/><circle cx="28" cy="13" r="3"/>
        </g>
      </g>'''


def gradient(key, stops, vertical=False):
    axis = 'x2="0" y2="1"' if vertical else 'x2="1" y2="0"'
    colors = ''.join(f'<stop offset="{s}%" stop-color="{c}" stop-opacity="{a}"/>'
                     for s,c,a in stops)
    return f'<linearGradient id="{key}" {axis}>{colors}</linearGradient>'


def begin(w, h, title):
    sky = gradient('sky',[(0,'#fffcf6',1),(60,'#faf5eb',1),(100,'#fbe3c3',1)],True)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" font-family="Segoe UI,Arial,sans-serif" role="img" aria-labelledby="label">'
            f'<title id="label">{title}</title><defs>{sky}'
            '<linearGradient id="cream"><stop stop-color="#fffcf6" stop-opacity=".73"/>'
            '<stop offset="1" stop-color="#ffe0bb" stop-opacity=".12"/></linearGradient>'
            '<pattern id="dots" width="9" height="9" patternUnits="userSpaceOnUse">'
            '<circle r=".7" cx="1" cy="1" fill="#a86121" opacity=".1"/></pattern></defs>' +
            ''.join(f'<rect x=".5" y=".5" rx="22" width="{w-1}" height="{h-1}" '
                    f'fill="url(#{p})" stroke="#eed8c0"/>' for p in ('sky','cream')))


def months_for(days):
    start = min(days)
    months = [date(start.year + (start.month-1+i)//12, (start.month-1+i)%12+1, 1)
              for i in range(12)]
    totals = [sum(n for d, n in days.items() if (d.year, d.month) == (m.year, m.month)) for m in months]
    return months, totals


def period_label(days):
    start,end=min(days),max(days)
    year = f', {start.year}' if start.year != end.year else ''
    return f'{start:%b} 1{year} – {end:%b} {end.day}, {end.year}'


def trend(days, mobile=False, animated=True):
    months, totals = months_for(days)
    total, peak = sum(totals), max(totals)
    best = totals.index(peak) if peak else 11
    active = sum(n > 0 for n in days.values())
    period = period_label(days)
    w, h, pad, base, amp = (360,424,22,325,111) if mobile else (900,542,61,417,179)
    left=16 if mobile else 39
    summary = ", ".join(f"{m:%b} {n}" for m, n in zip(months, totals))
    out = [begin(w, h, f"{total} contributions · {period} · {summary}")]
    add = out.append
    add('<defs>'+gradient('heat',[(0,'#ff5103',1),(28,'#ff6508',1),(54,'#ff810d',1),
                                 (80,'#ffac33',1),(99,'#ffbd5e',.04)],True)
        +gradient('edge',[(0,'#eb8732',1),(18,'#e34900',1),(29,'#fc9b1c',1),(45,'#d23c00',1),
                         (53,'#f64802',1),(68,'#ff9626',1),(79,'#d43804',1),(92,'#f75402',1),(100,'#efae40',1)])
        +gradient('floor',[(0,'#ffb52a',.12),(25,'#fc5305',.85),(47,'#ffc14d',1),
                           (58,'#d94200',1),(72,'#ffa218',1),(95,'#ffb663',.32)])
        +gradient('glass',[(0,'#c43203',.05),(15,'#ff740e',.35),(31,'#ffb335',.42),
                           (42,'#ff5a00',.26),(48,'#c33400',.69),(53,'#ff9100',.22),
                           (56,'#fff8c1',.6),(59,'#dc3800',.53),(67,'#ff7f00',.09),
                           (75,'#b73200',.61),(80,'#ff8305',.42),(83,'#fff980',.42),(100,'#ff740e',.19)])
        +gradient('ray',[(0,'#fff6a9',0),(34,'#fff7bc',.08),(48,'#fffeba',.53),(60,'#ffffec',.07),(100,'#ffdc68',0)])
        +'<radialGradient id="pearl" cx=".33" cy=".24" r=".8"><stop stop-color="#fff6c5"/>'
         '<stop offset=".22" stop-color="#ffad1b"/><stop offset=".7" stop-color="#ff5400"/>'
         '<stop offset="1" stop-color="#b52c04"/></radialGradient></defs>')
    add(f'<rect x="1" y="{base-amp-46}" width="{w-2}" height="{amp+75}" fill="url(#dots)"/>')
    add(f'<g transform="translate({left} {21 if mobile else 37}) scale({.72 if mobile else .86})">')
    add(LOGO+'</g>')
    add(text(left+(38 if mobile else 47),41 if mobile else 60,'GITHUB ACTIVITY',11 if mobile else 14,
             weight=700,extra='font-family="Consolas,monospace" letter-spacing=".6"'))
    sy=19 if mobile else 35
    sw=130 if mobile else 190
    add(f'<g transform="translate({w-left-sw} {sy})">'
        f'<rect width="{sw}" height="39" rx="19.5" stroke="#e8d7c2" fill="#f1e7d9"/>'
        f'<rect x="3" y="3" width="{sw*.43}" height="33" rx="16.5" fill="#251f1a"/>')
    if not mobile:
        add('<path d="M14 24l5-6 4 3 7-8m-6 0h6v6" stroke="#fffaf2" fill="none" stroke-width="1.6"/>'
            '<g stroke="#59473a" stroke-width="1.5" fill="none"><rect x="94" y="13" rx="2" width="14" height="14"/>'
            '<path d="M94 17h14m-11-6v4m8-4v4"/></g>')
    add(text(31 if mobile else 54,24,'Trend',12 if mobile else 13,'#fffaf2',650,'middle'))
    add(text(91 if mobile else 148,24,'Calendar',12 if mobile else 13,'#59473a',600,'middle'))
    add('</g>')
    digits=f'{total:,}'
    size=min(51 if mobile else 82,(99 if mobile else 178)/(.51*len(digits)))
    tx=left+size*len(digits)*.496+(7 if mobile else 11)
    ty=118 if mobile else 166
    add(text(left-2,ty,digits,size,weight=700,extra=f'font-family="Arial,sans-serif" letter-spacing="{-size*.064:.1f}"'))
    add(text(tx,ty,('contribution' if total==1 else 'contributions')+'<tspan fill="#f45b13">.</tspan>',
             39 if mobile else 64,extra='font-family="Georgia,Times New Roman,serif" font-style="italic" letter-spacing="-1.6"'))
    add(text(left if mobile else w-left,149 if mobile else 145,period,13 if mobile else 15,'#693b24',500,
             'start' if mobile else 'end'))
    gap=(w-2*pad)/11
    points=[(pad+i*gap,base-amp*val/max(peak,1)) for i,val in enumerate(totals)]
    def curve(scale=1, tilt=0):
        pts=[(x+tilt*gap*(base-y)/amp,base+(y-base)*scale) for x,y in points]
        slopes=[0]
        for i in range(1,11):
            x,y=pts[i]
            a=(y-pts[i-1][1])/(x-pts[i-1][0])
            b=(pts[i+1][1]-y)/(pts[i+1][0]-x)
            slopes.append(0 if a*b<=0 else 2*a*b/(a+b))
        slopes.append(0)
        d=f'M{pts[0][0]:.2f} {pts[0][1]:.2f}'
        for i in range(1,12):
            x,y=pts[i-1]
            u,v=pts[i]
            r=(u-x)*.375
            d+=f'C{x+r:.2f} {y+slopes[i-1]*r:.2f} {u-r:.2f} {v-slopes[i]*r:.2f} {u:.2f} {v:.2f}'
        return d

    for x,y in points:
        add(f'<path d="M{x:.1f} {base-amp-6}V{base}" stroke="#ca9b70" opacity=".36" stroke-dasharray="2 5"/>')
    for i in range(1,4):
        add(f'<path d="M{pad} {base-amp*i/4}H{w-pad}" stroke="#d7a563" opacity=".25" stroke-dasharray="3 5"/>')
    line=curve()
    area=line+f'L{w-pad} {base}H{pad}Z'
    add(f'<path d="M{pad} {base}H{w-pad}" stroke="url(#floor)" stroke-width="1.4"/>')
    add(f'<path d="{area}" fill="url(#heat)"/><path d="{area}" fill="url(#glass)"/>')
    add(f'<defs><clipPath id="clip"><path d="{area}"/></clipPath></defs><g clip-path="url(#clip)">')
    for i in range(3):
        add(f'<path d="{curve(.9-i*.17,.16+i*.21)}L{w-pad} {base}H{pad}Z" fill="url(#floor)" opacity=".2"/>')
    add('<g opacity=".8">')
    if animated:
        add('<animate attributeName="opacity" values=".64;.98;.64" dur="10.8s" repeatCount="indefinite"/>')
    for i in range(1,24):
        p=i/24
        add(f'<path d="{curve(1-.97*p,.43*sin(pi*p))}" fill="none" stroke="#fff5ca" '
            f'stroke-width="{.72 if mobile else 1.1}" opacity="{.63-p*.46:.2f}"/>')
    add('</g>')
    if animated:
        add(f'<rect x="{-w}" width="{w*.33}" height="{h}" fill="url(#ray)" transform="skewX(-16)">'
            f'<animate attributeName="x" values="{-w*.36};{w*1.39}" dur="11s" repeatCount="indefinite"/></rect>')
    add(f'</g><path d="{line}" fill="none" stroke="url(#edge)" stroke-width="{2.6 if mobile else 3.6}" stroke-linecap="round"/>')
    add(f'<path d="{line}" fill="none" stroke="#fff9b8" stroke-width="1.4" opacity=".82" transform="translate(0 2.4)"/>')
    if animated:
        add(f'<path d="{line}" fill="none" pathLength="1000" stroke="#fff6ae" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="55 495">'
            '<animate attributeName="stroke-dashoffset" values="80;-1020" dur="9.5s" repeatCount="indefinite"/></path>')

    # Native images cannot receive pointer events. Spotlight each month in turn.
    def spotlight(i,invert=False):
        if not animated:
            return ''
        values='1;0;0;1;1' if invert else '0;1;1;0;0'
        offset=(best-i)%12*2.25+1
        return (f'<animate attributeName="opacity" begin="-{offset}s" dur="27s" repeatCount="indefinite" '
                f'keyTimes="0;.006;.077;.083333;1" values="{values}"/>')

    bubbles=[]
    for i,((x,y),m,n) in enumerate(zip(points,months,totals)):
        selected=i==best
        size=min(11.5 if mobile else 14,(gap-3)/(.57*len(str(n))))
        add(f'<g opacity="{int(not selected)}">'+spotlight(i,True))
        add(text(x,y-10,n,size,'#753411',600,'middle')+'</g>')
        add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{4 if mobile else 5}" stroke="#f66009" stroke-width="1" fill="#fff9ed"/>')
        add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{2.7 if mobile else 3.5}" fill="#ff761b"/>')
        add(text(x,base+(26 if mobile else 31),m.strftime('%b'),11.5 if mobile else 14,'#624839',500,'middle'))
        if not animated and not selected:
            continue
        bw=max(56 if mobile else 64,37+len(str(n))*8)
        bx=min(max(x,bw/2+4),w-bw/2-4)
        tip=y-(42 if mobile else 48)
        # Avoid covering neighbouring values in narrow graphs.
        for j,(xx,yy) in enumerate(points):
            if i!=j and abs(bx-xx)<bw/2+8 and tip-3<=yy-10 and yy-25<=tip+32:
                tip=min(tip,yy-57)
        tip=max(159 if mobile else 179,tip)
        bubbles.append(f'<g opacity="{int(selected)}">'+spotlight(i))
        bubbles.append(f'<path d="M{x:.1f} {tip+26:.1f}V{base}" stroke="#fb8b29" stroke-dasharray="3 3" opacity=".85"/>'
                       f'<path d="M{x:.1f} {y:.1f}V{base}" stroke="#fff7ca" stroke-dasharray="4 4"/>')
        bubbles.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="10" fill="#ff7815" fill-opacity=".22">')
        if animated:
            bubbles.append('<animate attributeName="r" values="8;15;8" dur="2.25s" repeatCount="indefinite"/>')
        bubbles.append(f'</circle><circle cx="{x:.2f}" cy="{y:.2f}" r="{6.2 if mobile else 7.5}" stroke="#fff8e8" stroke-width="1.5" fill="url(#pearl)"/>')
        bubbles.append(f'<rect x="{bx-bw/2}" y="{tip}" width="{bw}" height="27" rx="14" fill="#2d2119"/>' +
                       f'<path d="M{x-5} {tip+26}l5 5 5-5" fill="#2d2119"/>')
        bubbles.append(text(bx,tip+18,f'{m:%b} <tspan fill="#ffb45d">{n}</tspan>',12 if mobile else 14,'#fffaed',650,'middle'))
        bubbles.append(text(x,base+(26 if mobile else 31),m.strftime('%b'),11.5 if mobile else 14,'#a03001',700,'middle')+'</g>')
    add("".join(bubbles))
    fy=h-(23 if mobile else 30)
    add(f'<path d="M{left} {h-(55 if mobile else 70)}H{w-left}" stroke="#edd9bf"/>')
    add(f'<circle cx="{left+8}" cy="{fy-5}" r="8" fill="#ff7300" opacity=".15"/>'
        f'<circle cx="{left+8}" cy="{fy-5}" r="4" fill="#ff5800"/>')
    add(text(left+21,fy,f'<tspan font-weight="700">{active}</tspan> active day'+('' if active==1 else 's'),13 if mobile else 14))
    if peak and not mobile:
        add(text(left+145,fy,f'Peak month  <tspan font-weight="700">{months[best]:%B}</tspan>',14,'#643821'))
    add(text(w-left,fy,'Explore activity ↗',13 if mobile else 14,'#a33600',650,'end'))
    add('</svg>')
    return "".join(out)



def calendar_grid(days, mobile):
    months, totals = months_for(days)
    cols = 1 if mobile else 4
    w, h = cols*340+32, (12//cols)*292+35
    out = [begin(w,h,'Daily contributions. Darker orange means more contributions.')]
    for i,(month,total) in enumerate(zip(months,totals)):
        x, y = 34+340*(i%cols), 52+292*(i//cols)
        out.append(text(x,y,month.strftime("%b %Y"),25,weight=700))
        out.append(text(x+304,y,total,23,"#a63500",700,"end"))
        for j,c in enumerate('SMTWTFS'):
            out.append(text(x+19+44*j,y+32,c,17,"#775541",600,"middle"))
        for k in range(calendar.monthrange(month.year,month.month)[1]):
            current = month+timedelta(days=k)
            if current not in days:
                continue
            n = days[current]
            row,col = divmod(k+(month.weekday()+1)%7,7)
            cx,cy = x+44*col,y+42+row*32
            color = "#b13300" if n>=10 else "#ff922f" if n>=3 else "#ffcd6f" if n else "#f4e6d1"
            out.append(f'<rect x="{cx}" y="{cy}" rx="7" width="39" height="29" fill="{color}"/>')
            out.append(text(cx+19.5,cy+21,k+1,17,'#fff' if n>=10 else '#432a18',700 if n else 400,'middle'))
    return "".join(out)+"</svg>"


def month_cards(days,month,total):
    first=(month.weekday()+1)%7
    entries=[(d.day,n) for d,n in sorted(days.items()) if d.replace(day=1)==month]
    active=[(d,n) for d,n in entries if n]
    title=f"{month:%B %Y} · {total} contributions"
    height=96+36*((first+len(entries)+6)//7)
    grid=[begin(356,height,title)]
    grid.append(text(20,34,month.strftime('%B %Y'),19,weight=700))
    grid.append(text(335,34,total,18,'#a83902',700,'end'))
    for i,day in enumerate(['Sun','Mon','Tue','Wed','Thu','Fri','Sat']):
        grid.append(text(40+i*46,64,day,12,'#785842',600,'middle'))
    for d,n in entries:
        row,col=divmod(first+d-1,7)
        x,y=19+col*46,76+row*36
        color='#b33703' if n>=10 else '#ff9528' if n>=3 else '#ffd592' if n else '#f3e9db'
        grid.append(f'<rect x="{x}" y="{y}" width="42" height="32" rx="8" fill="{color}"/>')
        grid.append(text(x+21,y+21,d,14,'white' if n>=10 else '#432a18',700 if n else 400,'middle'))
    grid.append('</svg>')
    bars=[begin(356,max(135,94+len(active)*28),title)]
    bars.append(text(21,38,'Daily totals',19,weight=700))
    bars.append(text(334,38,f'{len(active)} active day'+('' if len(active)==1 else 's'),13,'#8b330a',600,'end'))
    if not active:
        bars.append(text(21,88,'No contributions recorded this month.',15,'#66462f'))
    for i,(day,count) in enumerate(active):
        y=79+28*i
        bars.append(text(21,y,f'{month:%b} {day}',14,'#614733'))
        bars.append(f'<rect x="89" y="{y-11}" width="198" height="9" rx="4.5" fill="#eedfcb"/>'
                    f'<rect x="89" y="{y-11}" width="{max(3,198*count/total):.1f}" height="9" rx="4.5" fill="#fb6a14"/>')
        bars.append(text(334,y,count,15,'#752d09',700,'end'))
    return ''.join(grid),''.join(bars)+'</svg>'


def save(days, root=ROOT):
    outputs = {}
    for mobile, suffix in [(False,''),(True,'-mobile')]:
        for animated in [True, False]:
            stem = 'activity'+suffix+('' if animated else '-still')+'.svg'
            outputs[stem] = trend(days,mobile,animated)
        outputs['calendar'+suffix+'.svg'] = calendar_grid(days,mobile)
    months, totals=months_for(days)
    # Each URL changes only when its own image changes. A mobile or desktop
    # visitor will never get yesterday's chart from a reused image URL.
    def link(name):
        digest=hashlib.sha256(outputs[name].encode()).hexdigest()[:12]
        return f'./{name}?v={digest}'

    if (root/'README.md').is_file():
        readme=(root/'README.md').read_text(encoding='utf-8')
        before,sep1,body=readme.partition('<!-- activity:start -->')
        _,sep2,after=body.partition('<!-- activity:end -->')
        if not sep1 or not sep2 or sep1 in body or sep2 in after:
            raise ValueError('Expected a single activity section. Keeping the previous data.')
        rows=['<p>', '<a href="https://sanwal7887535-bot.github.io/sanwal7887535-bot/#activity"><picture>'
              f'<source media="(prefers-reduced-motion: reduce) and (max-width: 640px)" srcset="{link("activity-mobile-still.svg")}">'
              f'<source media="(prefers-reduced-motion: reduce)" srcset="{link("activity-still.svg")}">'
              f'<source media="(max-width: 640px)" srcset="{link("activity-mobile.svg")}">'
              f'<img width="100%" src="{link("activity.svg")}" alt="{sum(totals)} GitHub contributions · {period_label(days)}. Explore the interactive graph and calendar.">'
              '</picture></a>', '</p>', '', '<details>', '<summary><b>Daily contribution calendar</b></summary>', '',
              'Choose a month for daily counts, or [open the interactive calendar ↗](https://sanwal7887535-bot.github.io/sanwal7887535-bot/#calendar).', '']
        for month,total in reversed(list(zip(months,totals))):
            grid,bars=month_cards(days,month,total)
            key=f'assets/activity/{month:%m}'
            outputs[key+'.svg']=grid
            outputs[key+'-days.svg']=bars
            alt=', '.join(f'{d:%b} {d.day} · {n}' for d,n in sorted(days.items()) if n and d.replace(day=1)==month)
            rows.extend(['<details>',f'<summary><b>{month:%B %Y}</b> · {total} contribution'+('' if total==1 else 's')+'</summary>',
                         '',f'<p align="center"><img width="356" align="top" src="{link(key+".svg")}" alt="{month:%B %Y} calendar"> '
                         f'<img width="356" align="top" src="{link(key+"-days.svg")}" alt="{alt or "No contributions recorded"}"></p>',
                         '', '</details>', ''])
        rows.extend(['<details>','<summary>View all 12 months together</summary>', '',
                     '<picture>', f'<source media="(max-width: 640px)" srcset="{link("calendar-mobile.svg")}">',
                     f'<img src="{link("calendar.svg")}" width="100%" alt="Daily contributions over 12 months. Darker orange indicates more contributions.">',
                     '</picture>','','</details>','','</details>'])
        updated=before+sep1+'\n\n'+'\n'.join(rows)+'\n\n'+sep2+after
    else:
        raise ValueError('Profile README is missing')
    for image in outputs.values():
        ElementTree.fromstring(image)
    (root/'assets'/'activity').mkdir(parents=True,exist_ok=True)
    for name,image in outputs.items():
        (root/name).write_bytes(image.encode('utf-8'))
    report={'start':min(days).isoformat(), 'end':max(days).isoformat(),
            'label':period_label(days), 'total':sum(totals),
            'months':[{'year':m.year, 'month':m.month,
                       'counts':[days[d] for d in sorted(days) if d.replace(day=1)==m]}
                      for m in months]}
    (root/'site'/'data.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    (root/'README.md').write_bytes(updated.encode('utf-8'))


if __name__ == '__main__':
    save(fetch(datetime.now(timezone.utc)))
