import json,copy
from collections import Counter
from datetime import datetime,timedelta,timezone
from shopgoodwill import Shopgoodwill
s=Shopgoodwill(None)
base=json.load(open('config.sunglasses.json'))['saved_queries']['Sunglasses']
cut=datetime.now(timezone.utc)+timedelta(hours=32)
def past(i):
    try: return s.convert_timestamp_to_datetime(i['endTime'])>cut
    except Exception: return False
import time,sys
try: print('CONTROL sunglasses ok',len(s.get_query_results(base,max_pages=1)))
except Exception as e:
    r=getattr(e,'response',None); print('CONTROL ERR',e, r is not None and (dict(r.headers), r.text[:600])); sys.exit(0)
time.sleep(5)
for t in ['watch',"men's watch",'mens watch','wristwatch','watches']:
    time.sleep(8); q=copy.deepcopy(base); q['searchText']=t; q['highPrice']='150'
    try: r=s.get_query_results(q,stop_when=past,max_pages=40)
    except Exception as e: print('ERR',t,e); continue
    r=[i for i in r if not past(i)]
    print('##',t,len(r))
    if t=='watch': print(json.dumps(r[0],default=str)[:2500])
    c=Counter((i.get('categoryId'),i.get('categoryName'),i.get('catFullName')) for i in r)
    print(c.most_common(25))
    for i in r[::max(1,len(r)//45)]: print('-',i.get('categoryName'),'|',i['title'],'|',i.get('currentPrice'))
