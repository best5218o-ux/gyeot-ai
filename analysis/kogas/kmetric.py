import json,sys
R=json.load(open(sys.argv[1]))
def m(R,name):
    P=[r for r in R if r['label']=='2인'];N=[r for r in R if r['label']=='단독']
    t=lambda r:r['tag'][:2]
    pb=sum(t(r)=='단독' for r in P);pc=sum(t(r)=='조건' for r in P);pm=len(P)-pb-pc
    nb=sum(t(r)=='단독' for r in N);nc=sum(t(r)=='조건' for r in N)
    print(f"{name}: 처방 {len(P)} → 불가 {pb} 조건부 {pc} 놓침 {pm}({pm/len(P):.0%}) | 처방없음 {len(N)} → 불가 {nb}({nb/len(N):.0%}) 조건부 {nc}({nc/len(N):.0%}) | 불가 적중률 {pb/max(1,pb+nb):.0%}")
m(R,'전체')
if len(sys.argv)<3:
    m([r for r in R if r['group'] in('건설','공급')],'개발');m([r for r in R if r['group'] not in('건설','공급')],'보류')
