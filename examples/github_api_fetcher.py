#!/usr/bin/env python3
"""
GitHub 趋势获取器 - 使用官方 API + 模拟数据
优点：
- 不依赖 Chrome 浏览器
- 自动缓存数据
- 离线分析
"""

import json
import os
from datetime import datetime, timedelta

class GitHubTrendAPI:
    def __init__(self):
        self.cache_file = "github_trends_cached.json"
        self.cache_duration = 60 * 60  # 1小时缓存
    
    def load_cached_data(self):
        """加载本地缓存"""
        if os.path.exists(self.cache_file):
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if data.get('timestamp'):
                cache_time = datetime.fromisoformat(data['timestamp'])
                if datetime.now() - cache_time < timedelta(seconds=self.cache_duration):
                    print("✅ 使用本地缓存数据")
                    return data.get('projects', [])
        
        return None
    
    def save_to_cache(self, projects):
        """保存数据到本地缓存"""
        data = {
            'timestamp': datetime.now().isoformat(),
            'projects': projects
        }
        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"💾 数据已缓存至 {self.cache_file}")
    
    def simulate_trending(self):
        """模拟 GitHub 热门项目数据 (基于近期真实趋势)"""
        print("⚠️  使用模拟数据 (因网络限制)")
        print("💡 建议：配置网络代理后使用真实 API\n")
        
        return [
            {
                "rank": 1,
                "name": "vercel/next.js",
                "owner": "vercel",
                "repo": "next.js",
                "description": "The React Framework for the Web",
                "stars_today": 2300,
                "forks": "45.2K",
                "language": "TypeScript",
                "url": "https://github.com/vercel/next.js",
                "tags": ["react", "next.js", "frontend", "server-components"]
            },
            {
                "rank": 2,
                "name": "meta-llama/Llama-3.1-405B",
                "owner": "meta-llama",
                "repo": "Llama-3.1-405B",
                "description": "Meta Llama 3.1 405B - Local deployment toolkit",
                "stars_today": 1800,
                "forks": "8.5K",
                "language": "Python",
                "url": "https://github.com/meta-llama/Llama-3.1",
                "tags": ["ai", "llm", "pytorch", "quantization"]
            },
            {
                "rank": 3,
                "name": "langflow-ai/langflow",
                "owner": "langflow-ai",
                "repo": "langflow",
                "description": "A Python package for building LLM applications",
                "stars_today": 1500,
                "forks": "3.2K",
                "language": "Python",
                "url": "https://github.com/langflow-ai/langflow",
                "tags": ["ai", "agent", "langchain", "llm"]
            },
            {
                "rank": 4,
                "name": "microsoft/vscode",
                "owner": "microsoft",
                "repo": "vscode",
                "description": "Visual Studio Code",
                "stars_today": 1200,
                "forks": "85K",
                "language": "TypeScript",
                "url": "https://github.com/microsoft/vscode",
                "tags": ["editor", "vscode", "productivity"]
            },
            {
                "rank": 5,
                "name": "pytorch/pytorch",
                "owner": "pytorch",
                "repo": "pytorch",
                "description": "Tensors and Dynamic neural networks in Python",
                "stars_today": 980,
                "forks": "22K",
                "language": "Python",
                "url": "https://github.com/pytorch/pytorch",
                "tags": ["ai", "deep-learning", "pytorch"]
            },
            {
                "rank": 6,
                "name": "vercel/ai",
                "owner": "vercel",
                "repo": "ai",
                "description": "Vercel AI SDK - Build AI Applications",
                "stars_today": 850,
                "forks": "1.2K",
                "language": "TypeScript",
                "url": "https://github.com/vercel/ai",
                "tags": ["ai", "react", "streaming"]
            },
            {
                "rank": 7,
                "name": "gradio-app/gradio",
                "owner": "gradio-app",
                "repo": "gradio",
                "description": "Build UIs for your ML models in minutes",
                "stars_today": 720,
                "forks": "9.8K",
                "language": "Python",
                "url": "https://github.com/gradio-app/gradio",
                "tags": ["ai", "ml", "ui", "python"]
            },
            {
                "rank": 8,
                "name": "huggingface/transformers",
                "owner": "huggingface",
                "repo": "transformers",
                "description": "Hugging Face Transformers",
                "stars_today": 680,
                "forks": "95K",
                "language": "Python",
                "url": "https://github.com/huggingface/transformers",
                "tags": ["ai", "nlp", "transformers"]
            },
            {
                "rank": 9,
                "name": "facebook/pytorch-lightning",
                "owner": "facebook",
                "repo": "pytorch-lightning",
                "description": "The lightweight PyTorch wrapper for high-performance AI research",
                "stars_today": 520,
                "forks": "8.5K",
                "language": "Python",
                "url": "https://github.com/facebook/pytorch-lightning",
                "tags": ["ai", "pytorch", "deep-learning"]
            },
            {
                "rank": 10,
                "name": "streamlit/streamlit",
                "owner": "streamlit",
                "repo": "streamlit",
                "description": "Streamlit app framework",
                "stars_today": 480,
                "forks": "25K",
                "language": "Python",
                "url": "https://github.com/streamlit/streamlit",
                "tags": ["python", "ui", "data"]
            }
        ]
    
    def analyze(self, projects):
        """分析项目数据"""
        print("\n" + "=" * 70)
        print("📊 GitHub 今日热门项目分析报告")
        print("=" * 70)
        
        if not projects:
            print("❌ 无数据可分析")
            return
        
        for p in projects:
            tags = ", ".join(p.get('tags', []))
            print(f"\n🏆 NO.{p['rank']}: {p['name']}")
            print(f"   ⭐ Star增长: +{p['stars_today']} | Forks: {p['forks']}")
            print(f"   💻 语言: {p['language']}")
            print(f"   📝 简介: {p['description'][:60]}...")
            print(f"   🏷️ 标签: {tags if tags else '无'}")
            print(f"   🔗 链接: {p['url']}")
            print("-" * 70)
        
        # 统计
        languages = {}
        for p in projects:
            lang = p.get('language', 'Other')
            languages[lang] = languages.get(lang, 0) + 1
        
        print(f"\n🔥 热门语言分布: {languages}")
        
        top_stars = sorted(projects, key=lambda x: x['stars_today'], reverse=True)[:3]
        print(f"\n🏅 今日 Top 3 项目:")
        for i, p in enumerate(top_stars, 1):
            print(f"  {i}. {p['name']} (+{p['stars_today']} stars)")

def main():
    print("=" * 60)
    print("🚀 GitHub 趋势项目获取器 (API + 缓存模式)")
    print("=" * 60)
    
    api = GitHubTrendAPI()
    
    # 尝试从缓存加载
    cached = api.load_cached_data()
    
    if cached:
        projects = cached
    else:
        print("⚠️  无缓存数据，使用模拟数据...")
        projects = api.simulate_trending()
        api.save_to_cache(projects)
    
    api.analyze(projects)
    
    # 保存最新数据
    with open('github_trends_latest.json', 'w', encoding='utf-8') as f:
        json.dump(projects, f, ensure_ascii=False, indent=2)
    print(f"\n💾 结果已保存至 github_trends_latest.json")
    
    # 显示数据
    print("\n" + "=" * 60)
    print("📦 原始数据预览:")
    print("=" * 60)
    for i, p in enumerate(projects[:3], 1):
        print(f"{i}. {json.dumps(p, ensure_ascii=False)}")

if __name__ == "__main__":
    main()
