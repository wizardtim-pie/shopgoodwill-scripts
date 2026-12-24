import json,copy,time
from collections import Counter
from datetime import datetime,timedelta,timezone
from shopgoodwill import Shopgoodwill
s=Shopgoodwill(None)
c=json.load(open('config.watches.json'))['saved_queries']
cut=datetime.now(timezone.utc)+timedelta(hours=32)
def past(i): return s.convert_timestamp_to_datetime(i['endTime'])>cut
men,gen=c.values()
V={'catId men':men,'catId gen':gen,'selected men':{**men,'categoryId':0,'categoryLevel':1,'categoryLevelNo':'1','catIds':'','selectedCategoryIds':'340'}}
for n,q in V.items():
    time.sleep(5)
    try: r=s.get_query_results(q,max_pages=2)
    except Exception as e: print('ERR',n,repr(e)[:200]); continue
    print('##',n,len(r),'total',r and r[0].get('itemCount'),Counter(i['catFullName'] for i in r).most_common(5))
