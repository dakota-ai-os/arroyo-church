# python3 check_youtube_live.py <videoId> <desc.txt>: public description == file, plus title, tags, chapters. "tags: 0" right after a save is lag; run again
import sys,re,json,subprocess,time
vid,f=sys.argv[1:3]; want=open(f).read().strip()
for n in range(6):
    h=subprocess.run(['curl','-s',f'https://www.youtube.com/watch?v={vid}&cb={n}','-H','Accept-Language: en'],capture_output=True,text=True).stdout
    m=re.search(r'"shortDescription":"((?:[^"\\]|\\.)*)"',h)
    d=json.loads('"'+m.group(1)+'"').strip() if m else ''
    ok=d==want; print(n,'desc matches file:',ok,len(d))
    if ok: break
    time.sleep(7)
print('title:',re.search(r'<meta name="title" content="([^"]*)"',h).group(1)); k=re.search(r'"keywords":\[(.*?)\]',h); print('tags:',len(json.loads('['+k.group(1)+']')) if k else 0)
c=re.findall(r'"chapterRenderer":\{"title":\{"simpleText":"((?:[^"\\]|\\.)*)"',h); print('chapters:',len(c),c[:3],c[-1:])
