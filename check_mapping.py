# -*- coding: utf-8 -*-
"""检查 product_mapping.json 文件，找出缺失的商品"""

import json

def check_mapping():
    with open('product_mapping.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print("="*60)
    print("Query 商品统计分析")
    print("="*60)
    
    complete_queries = []
    incomplete_queries = []
    over_queries = []
    
    for query_info in data['queries']:
        query = query_info['query']
        category = query_info['category']
        
        mapping = data['mapping'].get(query, {'related': [], 'unrelated': []})
        related_count = len(mapping.get('related', []))
        unrelated_count = len(mapping.get('unrelated', []))
        total = related_count + unrelated_count
        
        if total < 17:
            status = "❌ 不完整"
            incomplete_queries.append({
                'query': query,
                'category': category,
                'related': related_count,
                'unrelated': unrelated_count,
                'total': total,
                'missing': 17 - total
            })
            print(f"{query:20s} | 相关: {related_count:2d}/10 | 不相关: {unrelated_count:2d}/7 | 总计: {total:2d}/17 | {status} (缺{17-total})")
        elif total > 17:
            status = "⚠️  超出"
            over_queries.append({
                'query': query,
                'category': category,
                'related': related_count,
                'unrelated': unrelated_count,
                'total': total
            })
            print(f"{query:20s} | 相关: {related_count:2d}/10 | 不相关: {unrelated_count:2d}/7 | 总计: {total:2d}/17 | {status} (多{total-17})")
        else:
            complete_queries.append(query)
    
    print("\n" + "="*60)
    print("统计摘要")
    print("="*60)
    print(f"完整的 Query：{len(complete_queries)} 个")
    print(f"不完整的 Query：{len(incomplete_queries)} 个")
    print(f"超出的 Query：{len(over_queries)} 个")
    print(f"总 Query 数：{len(data['queries'])} 个")
    
    total_products = sum(
        len(mapping.get('related', [])) + len(mapping.get('unrelated', []))
        for mapping in data['mapping'].values()
    )
    print(f"\n实际创建商品数：{total_products} 个")
    print(f"预期商品数：{len(data['queries']) * 17} 个")
    print(f"缺失商品数：{len(data['queries']) * 17 - total_products} 个")
    
    if incomplete_queries:
        print("\n" + "="*60)
        print("不完整的 Query 详情")
        print("="*60)
        for item in incomplete_queries:
            print(f"\nQuery: {item['query']}")
            print(f"  分类: {item['category']}")
            print(f"  相关商品: {item['related']}/10 (缺 {10 - item['related']})")
            print(f"  不相关商品: {item['unrelated']}/7 (缺 {7 - item['unrelated']})")
            print(f"  总计: {item['total']}/17 (缺 {item['missing']})")

if __name__ == '__main__':
    check_mapping()
