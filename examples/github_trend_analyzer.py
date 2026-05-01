import requests
from bs4 import BeautifulSoup
import json
import re
from datetime import datetime

class GitHubTrendAnalyzer:
    def __init__(self, url="https://github.com/trending"):
        self.url = url
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }

    def fetch_trending(self):
        print("🚀 正在抓取 GitHub 热门项目...")
        try:
            response = requests.get(self.url, headers=self.headers, timeout=10)
            response.raise_for_status()
        except Exception as e:
            print(f"❌ 网络请求失败：{e}")
            print("💡 提示：请检查网络代理，或确认 GitHub 可访问。")
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        projects = []
        articles = soup.find_all('article', class_='Box')
        
        for idx, article in enumerate(articles):
            try:
                name_tag = article.find('h2', class_='f3 lh-condensed mb-0')
                name = name_tag.text.strip() if name_tag else "Unknown"
                owner, repo = name.split('/') if '/' in name else ("Unknown", "Unknown")
                
                desc_tag = article.find('p', class_='col-9 color-fg-muted my-1 pr-4')
                description = desc_tag.text.strip() if desc_tag else "No description"
                
                stars_tag = article.find('a', {'aria-label': 'Star'})
                stars = stars_tag.text.strip() if stars_tag else "0"
                
                forks_tag = article.find('a', {'aria-label': 'Fork'})
                forks = forks_tag.text.strip() if forks_tag else "0"
                
                lang_tag = article.find('span', class_='color-fg-muted text-small mr-3')
                language = lang_tag.text.strip() if lang_tag else "Other"
                
                tags = self._extract_tags(description)
                
                projects.append({
                    "rank": idx + 1,
                    "name": f"{owner}/{repo}",
                    "description": description,
                    "stars": stars,
                    "forks": forks,
                    "language": language,
                    "tags": tags
                })
            except Exception as e:
                print(f"⚠️ 解析第 {idx+1} 个项目时出错：{e}")
                continue
        
        return projects

    def _extract_tags(self, text):
        keywords = ['ai', 'llm', 'rust', 'go', 'react', 'next.js', 'agent', 'langchain', 'v0', 'sora', 'web3', 'devops', 'docker', 'kubernetes']
        found = []
        text_lower = text.lower()
        for kw in keywords:
            if kw in text_lower:
                found.append(kw)
        return list(set(found))

    def analyze(self, data):
        print(f"\n📊 共获取 {len(data)} 个项目\n")
        for item in data:
            tags_str = ", ".join(item['tags']) if item['tags'] else "无特定标签"
            print(f"[#{item['rank']}] {item['name']} ({item['language']})")
            print(f"   ⭐ Star增长: {item['stars']} | 👥 Fork: {item['forks']}")
            print(f"   🏷️ 标签: {tags_str}")
            print(f"   📝 简介: {item['description'][:80]}...")
            print("-" * 50)

        languages = {}
        top_tags = {}
        for item in data:
            lang = item['language']
            languages[lang] = languages.get(lang, 0) + 1
            for tag in item['tags']:
                top_tags[tag] = top_tags.get(tag, 0) + 1
        
        print(f"\n🔥 热门语言排名: {languages}")
        print(f"🚀 热门技术标签排名: {top_tags}")

        # 打印今天最热的三个
        if len(data) >= 3:
            print("\n🏆 今天最热的三个项目：")
            for i in range(3):
                print(f"{i+1}. {data[i]['name']} - {data[i]['stars']} stars")

if __name__ == "__main__":
    analyzer = GitHubTrendAnalyzer()
    data = analyzer.fetch_trending()
    if data:
        analyzer.analyze(data)
    else:
        print("\n无法获取数据，请检查网络连接。")
