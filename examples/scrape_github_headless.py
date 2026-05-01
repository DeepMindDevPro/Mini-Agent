#!/usr/bin/env python3
"""
GitHub 趋势爬取脚本 - 使用 Chrome 无头浏览器
依赖: 
  pip install selenium webdriver-manager
  需要安装 Chrome 浏览器
"""

import time
import json
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager

def setup_driver():
    """配置无头 Chrome 浏览器"""
    options = Options()
    options.add_argument('--headless')  # 无头模式
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--disable-gpu')
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver

def scrape_github_trends():
    """抓取 GitHub 趋势页"""
    url = "https://github.com/trending"
    driver = None
    
    try:
        print("🚀 正在启动无头 Chrome 浏览器...")
        driver = setup_driver()
        
        print(f"📄 访问: {url}")
        driver.get(url)
        
        # 等待页面加载
        wait = WebDriverWait(driver, 15)
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "article")))
        
        print("📥 页面加载完成，开始解析数据...")
        time.sleep(2)  # 额外等待动态内容加载
        
        projects = []
        articles = driver.find_elements(By.TAG_NAME, "article")
        
        for idx, article in enumerate(articles):
            try:
                # 项目名称
                name_tag = article.find_element(By.CLASS_NAME, "f3")
                name = name_tag.text.strip()
                owner, repo = name.split('/')
                
                # 描述
                desc_tag = article.find_element(By.CLASS_NAME, "col-9")
                description = desc_tag.text.strip() if desc_tag else "No description"
                
                # Star 增长数
                stars_tag = article.find_element(By.CSS_SELECTOR, "a[aria-label*='Star']")
                stars = stars_tag.text.strip() if stars_tag else "0"
                
                # Fork
                forks_tag = article.find_element(By.CSS_SELECTOR, "a[aria-label*='Fork']")
                forks = forks_tag.text.strip() if forks_tag else "0"
                
                # 语言
                lang_tag = article.find_element(By.CSS_SELECTOR, "span.color-fg-muted")
                language = lang_tag.text.strip() if lang_tag else "Other"
                
                projects.append({
                    "rank": idx + 1,
                    "name": name,
                    "owner": owner,
                    "repo": repo,
                    "description": description,
                    "stars": stars,
                    "forks": forks,
                    "language": language
                })
            except Exception as e:
                print(f"⚠️ 第 {idx+1} 个项目解析失败: {e}")
                continue
        
        return projects
        
    except Exception as e:
        print(f"❌ 爬取失败: {e}")
        return []
    finally:
        if driver:
            driver.quit()

def main():
    print("=" * 60)
    print("🔍 GitHub 趋势项目无头浏览器爬取器")
    print("=" * 60)
    
    projects = scrape_github_trends()
    
    if not projects:
        print("❌ 未获取到数据，请检查网络或代理设置。")
        return
    
    print(f"\n✅ 成功获取 {len(projects)} 个项目!\n")
    
    for p in projects:
        print(f"[#{p['rank']}] {p['name']} ({p['language']})")
        print(f"   ⭐ +{p['stars']} | 👥 {p['forks']} Forks")
        print(f"   📝 {p['description'][:80]}...")
        print("-" * 50)
    
    # 保存结果到文件
    with open('github_trends.json', 'w', encoding='utf-8') as f:
        json.dump(projects, f, ensure_ascii=False, indent=2)
    print(f"\n💾 结果已保存至: github_trends.json")

if __name__ == "__main__":
    main()
