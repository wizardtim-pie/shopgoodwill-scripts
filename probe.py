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
for t in ['watch',"men's watch",'mens watch','wristwatch','watches']:
    q=copy.deepcopy(base); q['searchText']=t; q['highPrice']='150'
    try: r=s.get_query_results(q,stop_when=past,max_pages=40)
    except Exception as e: print('ERR',t,e); continue
    r=[i for i in r if not past(i)]
    print('##',t,len(r))
    if t=='watch': print(json.dumps(r[0],default=str)[:2500])
    c=Counter((i.get('categoryId'),i.get('categoryName'),i.get('catFullName')) for i in r)
    print(c.most_common(25))
    for i in r[::max(1,len(r)//45)]: print('-',i.get('categoryName'),'|',i['title'],'|',i.get('currentPrice'))
