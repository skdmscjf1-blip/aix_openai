from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
import requests
from bs4 import BeautifulSoup
import time
import os
from dotenv import load_dotenv


# # 2. selenium : 자동화 도구 - 스크롤없이 가져옴
# url = "https://www.koreabaseball.com/Record/Player/HitterBasic/Basic1.aspx"
# options = Options()
# options.add_experimental_option("excludeSwitches", ["enable-automation"])
# options.add_experimental_option("useAutomationExtension", False)
# options.add_argument("--disable-blink-features=AutomationControlled")
# browser = webdriver.Chrome(options=options)
# browser.maximize_window() # 화면 최대창 확대
# browser.get(url)
# time.sleep(2)
# # 파일저장
# soup = BeautifulSoup(browser.page_source,'lxml')
# with open('kbo/file/kbo.html','w',encoding='utf-8') as f:
#     f.write(soup.prettify())

    # 3. 파일 BeautifulSoup변환
with open('kbo/file/kbo.html','r',encoding='utf-8') as f:
    soup = BeautifulSoup(f,'lxml')  

items = soup.select('a[href*="playerId="]')
for item in items:
    print(item.text.strip(),item['href'])