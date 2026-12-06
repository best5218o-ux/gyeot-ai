import pandas as pd,re,numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import StratifiedKFold, GroupKFold
from sklearn.metrics import roc_auc_score
from sklearn.metrics.pairwise import cosine_similarity
al=pd.read_pickle('all2.pkl')
y=al['개입가능'].astype(int).values
al['std']=al['유발요인'].str.extract(r'『(.*?)』')[0].fillna('')
print('표준구(『』) 고유수',al['std'].nunique(),'빈값',(al['std']=='').sum())
g=al.groupby('std')['개입가능'].agg(['mean','count'])
pure=((g['mean']==0)|(g['mean']==1))
print('표준구별 라벨 순도 100%인 구:',pure.sum(),'/',len(g),' 그 구에 속한 사례',g[pure]['count'].sum(),'/',len(al))
g2=al.groupby('작업상황')['개입가능'].agg(['mean','count']).sort_values('mean',ascending=False)
print(g2.head(15).to_string())
# 계획문 분할 실패율
sp=al['개요'].apply(lambda t: len(re.split(r'중 |하던 중|하다가|도중',t))>1)
print('계획문 분할 성공',sp.mean().round(3),'실패(개요 전체가 질의로 들어감)',(~sp).sum())
print('계획 길이/개요 길이 중앙값',(al['plan'].str.len()/al['개요'].str.len()).median().round(2))
# 사고결과어가 계획문에 남은 비율
for w in ['끼','말려','감전','질식','떨어','깔','맞아','사망']:
    print(w,'계획문 잔존',al['plan'].str.contains(w).mean().round(3),'| 개요',al['개요'].str.contains(w).mean().round(3))
def knn(docs,q,tr,te,k=30):
    v=TfidfVectorizer(analyzer='char_wb',ngram_range=(2,3),min_df=2,sublinear_tf=True); D=v.fit_transform(docs[tr]); S=cosine_similarity(v.transform(q[te]),D)
    out=[]
    for row in S:
        idx=np.argpartition(-row,k)[:k]; w=row[idx]; out.append((w*y[tr][idx]).sum()/(w.sum()+1e-9))
    return np.array(out)
def cv(docs,q,name,seed=7):
    P=np.zeros(len(y)); skf=StratifiedKFold(5,shuffle=True,random_state=seed)
    for tr,te in skf.split(docs,y): P[te]=knn(docs,q,tr,te)
    a=roc_auc_score(y,P); pr=P>=0.3; pr5=P>=0.5
    print(f'{name:50s} AUC {a:.3f} | th30 rec {((pr&(y==1)).sum()/y.sum()):.3f} prec {y[pr].mean():.3f} | th50 rec {((pr5&(y==1)).sum()/y.sum()):.3f} prec {y[pr5].mean():.3f}')
    return P
ws=al['작업상황'].values; gi=al['기인물'].values; ge=al['개요'].values; pl=al['plan'].values
full=(al['작업상황']+' '+al['기인물']+' '+al['개요']).values
P0=cv(full,(al['작업상황']+' '+al['기인물']+' '+al['plan']).values,'원안: 작업상황+기인물+계획문')
cv(full,pl,'질의=계획문만 (문서=원안)')
cv(ge,pl,'질의=계획문만, 문서=개요만')
cv(full,(al['작업상황']+' '+al['기인물']).values,'질의=작업상황+기인물만')
cv(ws,ws,'작업상황만(문서·질의)')
cv(gi,gi,'기인물만(문서·질의)')
cv(full,(al['기인물']+' '+al['plan']).values,'질의=기인물+계획문 (작업상황 제외)')
# 범주 평균(모델 없음) 기준선
P=np.zeros(len(y)); skf=StratifiedKFold(5,shuffle=True,random_state=7)
for tr,te in skf.split(full,y):
    mp=pd.Series(y[tr]).groupby(ws[tr]).mean(); P[te]=pd.Series(ws[te]).map(mp).fillna(y[tr].mean()).values
print('기준선: 작업상황 범주별 평균만(검색·AI 없음)        AUC %.3f'%roc_auc_score(y,P))
# 제조업만 / 건설만 / 정비형 631 내부
mf=(al.src=='제조업등').values; mt=al['작업상황'].str.contains('비정형|가공설비|시운전|기계식주차설비 정비').values&mf
print('원안 예측의 부분집단 AUC: 제조업등 %.3f (base %.3f) | 건설 %.3f (base %.3f) | 정비형631 내부 %.3f (base %.3f)'%(roc_auc_score(y[mf],P0[mf]),y[mf].mean(),roc_auc_score(y[~mf],P0[~mf]),y[~mf].mean(),roc_auc_score(y[mt],P0[mt]),y[mt].mean()))
for th in (0.3,0.5):
    pr=P0[mt]>=th; yy=y[mt]; print(' 정비형631 th',th,'flag',pr.mean().round(3),'prec',yy[pr].mean().round(3),'rec',((pr&(yy==1)).sum()/yy.sum()).round(3), '특이도',((~pr)&(yy==0)).sum()/ (yy==0).sum())
np.save('/tmp/rv/P0.npy',P0)
