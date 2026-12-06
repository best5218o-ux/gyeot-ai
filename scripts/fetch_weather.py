"""기상청 단기예보(공공데이터포털 VilageFcstInfoService_2.0/getVilageFcst)로 한전KPS 41개 사업소의
오늘 일 최고 체감온도·아침 최저기온을 받아 weather.json 으로 저장한다.
인증키는 환경변수 DATA_GO_KR_KEY(GitHub Secrets)에서만 읽고, 파일에는 쓰지 않는다."""
import os, json, math, datetime as dt, urllib.request, urllib.parse, sys
KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
if '%' in KEY: KEY = urllib.parse.unquote(KEY)  # 포털이 Encoding 키만 보여 줄 때: 한 번 풀어서 다시 인코딩(이중 인코딩 방지)
URL = 'https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst'
KST = dt.timezone(dt.timedelta(hours=9))
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
SITES = json.load(open(os.path.join(root, 'site_grid.json'), encoding='utf-8'))

def base_time(now):
    # 발표 02,05,08,11,14,17,20,23시 · 제공 10분 뒤 (기상청 활용가이드)
    for h in [23, 20, 17, 14, 11, 8, 5, 2]:
        t = now.replace(hour=h, minute=10, second=0, microsecond=0)
        if now >= t: return now.strftime('%Y%m%d'), f'{h:02d}00'
    y = now - dt.timedelta(days=1); return y.strftime('%Y%m%d'), '2300'

def feels_summer(ta, rh):
    # 기상청 여름철 체감온도 식(습구온도 Tw: Stull 식)
    tw = (ta * math.atan(0.151977 * (rh + 8.313659) ** 0.5) + math.atan(ta + rh) - math.atan(rh - 1.67633)
          + 0.00391838 * rh ** 1.5 * math.atan(0.023101 * rh) - 4.686035)
    return -0.2442 + 0.55399 * tw + 0.45535 * ta - 0.0022 * tw * tw + 0.00278 * tw * ta + 3.0

def fetch(nx, ny, bd, bt):
    q = urllib.parse.urlencode({'serviceKey': KEY, 'pageNo': 1, 'numOfRows': 1000, 'dataType': 'JSON',
                                'base_date': bd, 'base_time': bt, 'nx': nx, 'ny': ny})
    with urllib.request.urlopen(URL + '?' + q, timeout=30) as r:
        j = json.loads(r.read().decode('utf-8'))
    head = j['response']['header']
    if head['resultCode'] != '00': raise RuntimeError(head['resultMsg'])
    return j['response']['body']['items']['item']

def level(fmax, tmn, month):
    out = []
    if fmax is not None and 5 <= month <= 9:
        if fmax >= 38: out.append(('폭염', 3, '체감 38℃ 이상 — 긴급조치 외 옥외작업 중지'))
        elif fmax >= 35: out.append(('폭염', 2, '체감 35℃ 이상(경보 기준) — 14~17시 옥외작업 중지 권고, 매시간 휴식'))
        elif fmax >= 33: out.append(('폭염', 1, '체감 33℃ 이상(주의보 기준) — 2시간마다 20분 이상 휴식(안전보건규칙)'))
    if tmn is not None:
        if tmn <= -15: out.append(('한파', 2, '아침 최저 -15℃ 이하(경보 기준) — 새벽 옥외작업 시간 조정·중지'))
        elif tmn <= -12: out.append(('한파', 1, '아침 최저 -12℃ 이하(주의보 기준) — 새벽(03~09시) 옥외작업 시간 조정'))
    return out

def main():
    now = dt.datetime.now(KST); bd, bt = base_time(now); today = now.strftime('%Y%m%d')
    res = {'updated': now.strftime('%Y-%m-%d %H:%M'), 'base': f'{bd} {bt}', 'source': '기상청 단기예보 조회서비스(공공데이터포털 15084084)', 'window': '앞으로 24시간 최고·체감, 다음 아침 최저(TMN)', 'sites': {}}
    if not KEY:
        res['status'] = '인증키 미설정 — GitHub Secrets 의 DATA_GO_KR_KEY 를 넣으면 다음 실행부터 실예보로 바뀝니다'
    cache = {}; err = 0
    for name, g in SITES.items():
        k = (g['nx'], g['ny'])
        if KEY and k not in cache:
            for t in range(3):
                try: cache[k] = fetch(g['nx'], g['ny'], bd, bt); break
                except Exception as e:
                    cache[k] = None; print('retry', t + 1, name, e, file=sys.stderr); import time; time.sleep(3 * (t + 1))
            if cache[k] is None: err += 1
        items = cache.get(k) or []
        now_key = now.strftime('%Y%m%d%H00'); end_key = (now + dt.timedelta(hours=24)).strftime('%Y%m%d%H00')
        win = [i for i in items if now_key <= i['fcstDate'] + i['fcstTime'] <= end_key]
        def vals(c, src): return [float(i['fcstValue']) for i in src if i['category'] == c and i['fcstValue'] not in ('', '-999')]
        hours = {}
        for i in win:
            if i['category'] in ('TMP', 'REH'): hours.setdefault(i['fcstDate'] + i['fcstTime'], {})[i['category']] = float(i['fcstValue'])
        feels = [feels_summer(h['TMP'], h['REH']) for h in hours.values() if 'TMP' in h and 'REH' in h]
        fmax = round(max(feels), 1) if feels else None
        tmps = vals('TMP', win)
        # 아침 최저: 앞으로 가장 먼저 오는 날의 TMN(일 최저기온)
        tmn_items = sorted([i for i in items if i['category'] == 'TMN' and i['fcstDate'] + i['fcstTime'] >= now_key], key=lambda i: i['fcstDate'])
        tmin = float(tmn_items[0]['fcstValue']) if tmn_items else (min(tmps) if tmps else None)
        tmn_date = tmn_items[0]['fcstDate'] if tmn_items else None
        res['sites'][name] = {'area': g['area'], 'nx': g['nx'], 'ny': g['ny'],
                              'tmx': max(tmps) if tmps else None, 'tmn': tmin, 'tmn_date': tmn_date,
                              'feels_max': fmax, 'alerts': level(fmax, tmin, now.month)}
    if KEY: res['status'] = f'정상 — 격자 {len(cache)}곳 중 실패 {err}곳'
    json.dump(res, open(os.path.join(root, 'weather.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(res['status'])
main()
