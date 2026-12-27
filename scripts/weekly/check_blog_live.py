# python3 check_blog_live.py <slug> <final.html> <videoId>: every text block of the draft is on the live post, plus embed, meta, date, author, tags
import sys,re,html,subprocess,time
slug,f,vid=sys.argv[1:4]
q=str.maketrans({'\u2018':"'",'\u2019':"'",'\u201c':'"','\u201d':'"','\u00a0':' '})
norm=lambda x:re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',x)).translate(q)).strip()
b=open(f).read().split('-->',1)[1]
want=[norm(m) for m in re.findall(r'<(?:p|h2|h3|li|blockquote)[^>]*>(.*?)</(?:p|h2|h3|li|blockquote)>',b,flags=re.S) if norm(m)]
u='https://www.arroyochurch.com/arroyoblog/'+slug
for n in range(6):
    r=subprocess.run(['curl','-s','-w','\n%{http_code}',u+f'?cb={time.time()}'],capture_output=True,text=True).stdout
    code=r.rsplit('\n',1)[1]
    if code=='200': break
    time.sleep(6)
t=norm(re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',r,flags=re.S)); sq=lambda x:re.sub(r'\s','',x)
T=sq(t); miss=[w[:80] for w in want if sq(w) not in T]
print(code,u,'| blocks',len(want),'missing',miss)
print('video embed:',vid in r,'| title:',re.search(r'<title>(.*?)</title>',r).group(1))
print('meta:',re.search(r'<meta name="description" content="([^"]*)"',r).group(1) if '<meta name="description"' in r else None)
print('date/author:',re.findall(r'"datePublished":"([^"]+)"',r)[:1],re.findall(r'"author":"?([^",}]+)',r)[:1],'| noindex:','noindex' in r)
print('tags:',sorted(set(re.findall(r'/arroyoblog/tag/([^"?]+)',r))))
