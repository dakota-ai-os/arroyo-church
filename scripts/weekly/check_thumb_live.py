# python3 check_thumb_live.py <videoId> <image>: the public maxres thumbnail matches the file
import sys,time,subprocess,cv2,numpy as np,random
vid,mine=sys.argv[1:3]; a=cv2.imread(mine)
for n in range(9):
    subprocess.run(['curl','-s','-o','/tmp/claude-501/pt.jpg',f'https://i.ytimg.com/vi/{vid}/maxresdefault.jpg?cb={random.random()}'])
    b=cv2.imread('/tmp/claude-501/pt.jpg')
    d=None if b is None else float(np.abs(cv2.resize(b,(1280,720)).astype(int)-a).mean())
    print(n,b is not None and b.shape,d)
    if d is not None and d<4: print('PUBLIC THUMBNAIL MATCHES'); break
    time.sleep(6)
