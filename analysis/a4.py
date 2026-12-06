import pandas as pd,json,re,numpy as np
al=pd.read_pickle('all2.pkl')
st=pd.read_csv('../raw/kps_15151624.csv'); pl=pd.read_csv('../raw/kps_15151697.csv')
pl['설계용량']=pd.to_numeric(pl['설계용량'],errors='coerce')
st['key']=st['사업소'].str.replace('사업처|사업소','',regex=True)
g=pl[pl['발전유형']!='영구정지'].groupby('사업소명').agg(호기=('호기','count'),용량=('설계용량','sum')).reset_index()
m=st.merge(g,left_on='key',right_on='사업소명',how='left')
m['호기per100']=(m['호기']/m['인원']*100).round(1)
print('KPS 인원 합',st['인원'].sum(),'사업소',len(st),'매칭',m['호기'].notna().sum())
sites=m[m['호기'].notna()][['구분','사업소','인원','호기','용량','호기per100']].sort_values('호기per100',ascending=False)
print(sites.head(10).to_string())
def short(t,n): t=re.sub(r'\s+',' ',str(t)).strip(); return t if len(t)<=n else t[:n]+'…'
cases=[]
for i,r in al.iterrows():
    cases.append([r['src'][0], short(r['작업상황'],40), short(r['기인물'],24), short(r['개요'],170), short(r['유발요인'].replace('『','').replace('』',''),110), short(r['대책'],220), r['역할'], int(r['개입가능']), short(r['중'] if isinstance(r['중'],str) else '',20)])
json.dump({'fields':['src','작업상황','기인물','개요','유발요인','대책','역할','개입','업종'],'cases':cases},open('../app/cases.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(sites.to_dict('records'),open('../app/sites.json','w'),ensure_ascii=False)
import os;print(os.path.getsize('../app/cases.json'))
# stats for charts
m2=al[al.src=='제조업등'].copy(); m2['정비형2']=m2['작업상황'].str.contains('비정형|가공설비|시운전|기계식주차설비 정비')
stats={'정비형':{'n':int(m2['정비형2'].sum()),'개입':int(m2[m2['정비형2']]['개입가능'].sum())},'그외':{'n':int((~m2['정비형2']).sum()),'개입':int(m2[~m2['정비형2']]['개입가능'].sum())},
'역할':m2[m2['정비형2']]['역할'].replace('', '해당없음').value_counts().to_dict()}
json.dump(stats,open('stats.json','w'),ensure_ascii=False); print(stats)
