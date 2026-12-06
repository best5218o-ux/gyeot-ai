import pandas as pd,re,json,numpy as np
df=pd.read_pickle('../raw/sif_mfg.pkl'); dc=pd.read_pickle('../raw/sif_con.pkl')
df['src']='제조업등'; dc['src']='건설업'
dc=dc.rename(columns={'공종':'중','작업명':'작업상황'}); dc['대']='건설업'
al=pd.concat([df,dc],ignore_index=True)
for c in ['개요','유발요인','작업상황','기인물']: al[c]=al[c].fillna('').astype(str)
STD={
 '설비를 정지시키지 않거나 전원을 차단하지 않은 상태에서':'비상정지·전원차단 확인',
 '작업자 외 다른 사람이 설비를 가동':'가동 통제(타인 가동 방지)',
 '설비를 오조작하여 갑자기 작동한 설비':'가동 통제(타인 가동 방지)',
 '설비에 안전장치가 설치되어 있지 않거나':'방호장치 확인',
 '들어올린 설비, 정비중인 설비 등의 고정상태 불량':'하강·낙하 방지 확인',
 '산소·유해가스 농도 미측정':'밀폐공간 감시·구조',
 '순간적으로 다량의 유해가스':'밀폐공간 감시·구조',
 '유해화학물질·유해가스·산소결핍':'밀폐공간 감시·구조',
 '노출된 충전부':'감전 구조',
 '말릴 위험이 있는 옷이나 장갑':'말림·협착 시 비상정지(혼자 정지 불가)',
 '별도의 수공구 없이 설비의 구동부에 근접':'말림·협착 시 비상정지(혼자 정지 불가)',
}
def role(t):
    m=re.search(r'『(.*?)』',t)
    if m:
        for k,v in STD.items():
            if k in m.group(1): return v
        return ''
    if re.search(r'충전전로|충전부',t): return '감전 구조'
    if re.search(r'산소결핍|유해가스|질식',t) and not re.search(r'산소 ?절단|산소 ?용단|산소\+',t): return '밀폐공간 감시·구조'
    return ''
al['역할']=al['유발요인'].apply(role)
al['개입가능']=al['역할']!=''
al['정비형']=al['작업상황'].str.contains('비정형|정비|수리|점검|청소|교체|조정|가공설비|시운전')|al['유발요인'].str.contains('정비|점검|청소|수리')
al['끼임']=al['개요'].str.contains('끼[여이임]|말려')
print('total',len(al),'제조업등',(al.src=='제조업등').sum(),'건설',(al.src=='건설업').sum())
m=al[al.src=='제조업등']
print('제조업등 개입가능',m['개입가능'].sum(), round(m['개입가능'].mean()*100,1))
print(m['역할'].value_counts().to_string())
mm=m[m['정비형']]; print('정비형',len(mm),'개입가능',mm['개입가능'].sum(),round(mm['개입가능'].mean()*100,1))
print('정비형 중 끼임',mm['끼임'].sum())
print('건설 개입가능',al[al.src=='건설업']['개입가능'].sum())
al.to_pickle('all.pkl')
