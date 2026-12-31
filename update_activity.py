#!/usr/bin/env python3
"""Refresh the profile using the last twelve calendar months, including this month."""
import calendar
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


def gradient(name, colors, vertical=False):
    stops = "".join(f'<stop offset="{i/(len(colors)-1):.3f}" stop-color="{c}"/>'
                    for i, c in enumerate(colors))
    return f'<linearGradient id="{name}" x2="{int(not vertical)}" y2="{int(vertical)}">{stops}</linearGradient>'


def begin(w, h, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" font-family="Arial, sans-serif" role="img" aria-labelledby="label">'
            f'<title id="label">{title}</title><defs>' +
            gradient("sky", ["#fffcf6", "#fbf2e3", "#ffe3c0"]) +
            gradient("hot", ["#ff4c00", "#ff8018", "#ffae34", "#ffdfaa"], True) +
            gradient("silk", ["#ff5a01","#ffbc46","#f95e00","#fa9b24","#db3700","#ff9d1d",
                              "#ffed8b","#ec4800","#ffa11d","#cf3001","#ff9522","#ffa847"]) +
            gradient("rim", ["#ff9823","#ff4e00","#ee8400","#e73600","#ff7900","#dc3700","#ff9d17"]) +
            '</defs><rect x="1" y="1" rx="34" width="' + str(w-2) + '" height="' + str(h-2) +
            '" fill="url(#sky)" stroke="#edd4b4" stroke-width="2"/>')


def months_for(days):
    start = min(days)
    months = [date(start.year + (start.month-1+i)//12, (start.month-1+i)%12+1, 1)
              for i in range(12)]
    totals = [sum(n for d, n in days.items() if (d.year, d.month) == (m.year, m.month)) for m in months]
    return months, totals


def trend(days, mobile=False, animated=True):
    months, totals = months_for(days)
    total, peak = sum(totals), max(totals)
    best = totals.index(peak)
    active = sum(n > 0 for n in days.values())
    end = max(days)
    period = f'{min(days):%b %Y} – {end:%b} {end.day}, {end.year}'
    w, h, pad, base, amp = (720, 762, 44, 577, 235) if mobile else (1440, 836, 86, 638, 269)
    summary = ", ".join(f"{m:%b} {n}" for m, n in zip(months, totals))
    out = [begin(w, h, f"{total} contributions · {period} · {summary}")]
    add = out.append
    left = 36 if mobile else 62
    add(f'<g transform="translate({left} 43)"><rect width="56" height="56" rx="17" fill="url(#rim)"/>'
        '<g fill="none" stroke="#fff9ed" stroke-width="3.5"><path d="M18 19v18M18 36C18 24 38 31 38 19"/>'
        '<circle cx="18" cy="15" r="4.5"/><circle cx="38" cy="15" r="4.5"/><circle cx="18" cy="41" r="4.5"/></g></g>')
    add(text(left+75, 80, "GITHUB ACTIVITY", 23, weight=700, extra='letter-spacing="3"'))
    add(text(w-left, 80, "12 MONTHS", 22, "#853500", 700, "end", 'letter-spacing="2"'))
    digits = f"{total:,}"
    size = min(104, 205/(.57*len(digits))) if mobile else min(136, 295/(.57*len(digits)))
    tx = left + size * len(digits)*.554 + 16
    y = 208 if mobile else 245
    add(text(left-4, y, digits, size, weight=700))
    add(text(tx, y, 'contributions<tspan fill="#f4550a">.</tspan>', 76 if mobile else 109,
             extra='font-family="Georgia,Times New Roman,serif" font-style="italic" letter-spacing="-3"'))
    add(text(left if mobile else w-left, 258 if mobile else 219, period, 26, "#734123", 500,
             "start" if mobile else "end"))
    gap = (w-2*pad)/11
    points = [(pad+i*gap, base-amp*val/max(peak,1)) for i,val in enumerate(totals)]

    def curve(scale=1, tilt=0):
        pts = [(x+tilt*gap*(base-y)/amp,base+(y-base)*scale) for x,y in points]
        slopes = [0]
        for i in range(1,11):
            x,y = pts[i]
            a = (y-pts[i-1][1])/(x-pts[i-1][0])
            b = (pts[i+1][1]-y)/(pts[i+1][0]-x)
            slopes.append(0 if a*b <= 0 else 2*a*b/(a+b))
        slopes.append(0)
        d = f'M{pts[0][0]:.1f} {pts[0][1]:.1f}'
        for i in range(1,12):
            x,y = pts[i-1]
            u,v = pts[i]
            r = (u-x)*.37
            d += f'C{x+r:.1f} {y+slopes[i-1]*r:.1f} {u-r:.1f} {v-slopes[i]*r:.1f} {u:.1f} {v:.1f}'
        return d

    for x,y in points:
        add(f'<path d="M{x:.1f} {base-amp}V{base}" stroke="#cc9452" stroke-opacity=".38" stroke-dasharray="3 8"/>')
    for i in range(4):
        add(f'<path d="M{pad} {base-amp*i/4}H{w-pad}" stroke="#eca655" stroke-opacity=".4" stroke-dasharray="4 7"/>')
    line = curve()
    area = line+f'L{w-pad} {base}H{pad}Z'
    add(f'<path d="{area}" fill="url(#hot)"/><path d="{area}" fill="url(#silk)" opacity=".42"/>')
    add(f'<defs><clipPath id="clip"><path d="{area}"/></clipPath></defs><g clip-path="url(#clip)">')
    for i in range(1,24):
        p = i/24
        add(f'<path d="{curve(1-.96*p,.4*sin(pi*p))}" fill="none" stroke="#fff8cc" stroke-width="1.7" opacity="{.72-p*.48:.2f}"/>')
    add(f'</g><path d="{line}" fill="none" stroke="url(#rim)" stroke-width="6" stroke-linecap="round"/>')
    if animated:
        add(f'<path d="{line}" fill="none" pathLength="1000" stroke="#fff4a5" stroke-width="4" stroke-linecap="round" stroke-dasharray="65 485">'
            '<animate attributeName="stroke-dashoffset" values="65;-1035" dur="10s" repeatCount="indefinite"/></path>')
    for i, ((x,y),m,n) in enumerate(zip(points,months,totals)):
        chosen = i == best and peak > 0
        size = min(22 if mobile else 25,(gap-6)/(.58*len(str(n))))
        if chosen:
            add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="20" opacity=".23" fill="#ff6c00">')
            if animated:
                add('<animate attributeName="r" values="16;26;16" dur="3s" repeatCount="indefinite"/>')
            add('</circle>')
            width = max(55, len(str(n))*size*.6+14)
            add(f'<rect x="{x-width/2:.1f}" y="{y-69:.1f}" width="{width:.1f}" height="46" rx="19" fill="#302119"/>')
        add(text(x, y-(38 if chosen else 20), n, size, "#fff9ec" if chosen else "#8a3600", 700, "middle"))
        add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{12 if chosen else 9}" stroke="#fff8e5" stroke-width="3" fill="#ff5800"/>')
        add(text(x,base+50,m.strftime('%b'),21 if mobile else 25,"#b13500" if chosen else "#614733",700 if chosen else 500,"middle"))
    add(f'<path d="M{left} {h-99}H{w-left}" stroke="#e0bd92"/>')
    add(f'<circle cx="{left+9}" cy="{h-51}" r="8" fill="#ff5800"/>')
    add(text(left+31,h-42,f'{active} active day' + ('' if active == 1 else 's'),26,weight=700))
    if peak:
        add(text(w-left,h-42,f'Peak month · {months[best]:%B}',25,"#9b3804",700,"end"))
    add("</svg>")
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


def save(days, root=ROOT):
    outputs = {}
    for mobile, suffix in [(False,''),(True,'-mobile')]:
        for animated in [True, False]:
            stem = 'activity'+suffix+('' if animated else '-still')+'.svg'
            outputs[stem] = trend(days,mobile,animated)
        outputs['calendar'+suffix+'.svg'] = calendar_grid(days,mobile)
    for image in outputs.values():
        ElementTree.fromstring(image)
    for name,image in outputs.items():
        (root/name).write_bytes(image.encode('utf-8'))


if __name__ == "__main__":
    save(fetch(datetime.now(timezone.utc)))
