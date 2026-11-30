
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import requests
import pandas as pd
import time

url = 'https://www.koreabaseball.com/Record/Player/HitterBasic/Basic1.aspx'

browser = webdriver.Chrome()
browser.maximize_window()
browser.get(url)

time.sleep(2)

# 2025년도 선택
Select(browser.find_element(
    By.CSS_SELECTOR, 'select[id$="ddlSeason_ddlSeason"]'
)).select_by_value('2025')

time.sleep(2)

# 정규시즌 선택
Select(browser.find_element(
    By.CSS_SELECTOR, 'select[id$="ddlSeries_ddlSeries"]'
)).select_by_value('0')

time.sleep(2)

# 전체 구단 리스트
teams = [
    'SS', 'KT', 'HT', 'LG', 'OB',
    'SK', 'LT', 'NC', 'HH', 'WO'
]

player_list = []

# 1. 구단별 반복
for team_code in teams:

    # 구단 선택
    Select(browser.find_element(
        By.CSS_SELECTOR, 'select[id$="ddlTeam_ddlTeam"]'
    )).select_by_value(team_code)

    time.sleep(2)

    # 안타(H) 기준으로 정렬
    browser.find_element(By.LINK_TEXT, 'H').click()

    time.sleep(2)

    # 구단마다 페이지 초기화
    page = 1
    seen_pages = set()

    print(f'========== {team_code} 구단 ==========')

    # 2. 페이지별 반복
    while True:

        soup = BeautifulSoup(browser.page_source, 'lxml')

        items = soup.select('table.tData01 tbody tr')

        page_data = soup.select_one('table.tData01 tbody')

        if page_data is None:
            break

        page_text = page_data.get_text(strip=True)

        # 중복 페이지 확인
        if page_text in seen_pages:
            break

        seen_pages.add(page_text)

        print(f'---------- {page}페이지 ----------')

        # 3. 선수별 반복
        for item in items:

            tds = item.find_all('td')

            if len(tds) < 16:
                continue

            a = tds[1].find('a')

            if a is None:
                continue

            # 선수 상세 페이지 주소
            href = a['href']
            playerId = href.split('playerId=')[1].split('&')[0]
            detail_url = urljoin(url, href)

            # 타격 기록 가져오기
            name = tds[1].text.strip()
            team = tds[2].text.strip()
            avg = tds[3].text.strip()
            game = tds[4].text.strip()
            pa = tds[5].text.strip()
            ab = tds[6].text.strip()
            run = tds[7].text.strip()
            hit = tds[8].text.strip()
            double = tds[9].text.strip()
            triple = tds[10].text.strip()
            hr = tds[11].text.strip()
            tb = tds[12].text.strip()
            rbi = tds[13].text.strip()

            # 리스트 저장
            player_list.append([
                playerId, name, team, detail_url,
                avg, game, pa, ab, run, hit,
                double, triple, hr, tb, rbi
            ])

            print(playerId, name, team, avg, hit, hr)

        # 4. 다음 페이지 이동
        page += 1

        buttons = browser.find_elements(
            By.CSS_SELECTOR, '.paging a'
        )

        next_button = None

        for button in buttons:

            if button.text.strip() == str(page):
                next_button = button
                break

        if next_button is None:
            print('해당 구단 수집 완료')
            break

        next_button.click()

        time.sleep(3)

# 브라우저 종료
browser.quit()

# 5. DataFrame 생성
df = pd.DataFrame(player_list, columns=[
    'playerId', '선수명', '팀명', '상세주소',
    'AVG', 'G', 'PA', 'AB', 'R', 'H',
    '2B', '3B', 'HR', 'TB', 'RBI'
])

df = df.drop_duplicates(
    subset=['playerId', '팀명']
).reset_index(drop=True)

print(df)
print('전체 수집 선수 수 :', df['playerId'].nunique())

# 타격 기록 먼저 저장
df.to_csv(
    'kbo_2025_record.csv',
    index=False,
    encoding='utf-8-sig'
)

# 6. 선수별 연봉 수집
salary_dict = {}

for detail_url in df['상세주소'].unique():

    salary = None

    try:

        res = requests.get(detail_url, timeout=20)
        res.raise_for_status()

        soup = BeautifulSoup(res.text, 'lxml')

        salary_tag = soup.select_one('[id$="lblSalary"]')

        if salary_tag:
            salary = salary_tag.text.strip()

    except requests.RequestException as e:
        print('연봉 조회 실패 :', e)

    salary_dict[detail_url] = salary

    print(detail_url, salary)

    time.sleep(1)

# 연봉 컬럼 추가
df['현재연봉'] = df['상세주소'].map(salary_dict)

# 7. 최종 CSV 저장
df.to_csv(
    'kbo_2025.csv',
    index=False,
    encoding='utf-8-sig'
)

print(df)
print(df.groupby('팀명')['playerId'].nunique())
print('전체 선수 수 :', df['playerId'].nunique())
print('저장 완료')
