# -*- coding: utf-8 -*-
"""
召回率测试脚本 - ShopMind 召回率测试
功能：测试搜索引擎的召回率和其他指标
"""

import requests
import json
import time
from typing import List, Dict, Any
from datetime import datetime
import statistics
import math


# ==================== 配置 ====================
API_BASE_URL = "http://124.223.73.34/api"
SEARCH_PAGE_SIZE = 20  # 每次搜索返回的商品数

# ==================== 评估指标 ====================

class RecallEvaluator:
    """召回率评估器"""
    
    def __init__(self):
        self.results = []
        self.mapping_data = None
        self.load_mapping()
    
    def load_mapping(self):
        """加载商品映射关系"""
        try:
            with open("product_mapping.json", "r", encoding="utf-8") as f:
                self.mapping_data = json.load(f)
            print("✓ 已加载商品映射关系")
            print(f"  Query数量：{len(self.mapping_data['queries'])}")
            print(f"  创建时间：{self.mapping_data['created_at']}")
        except FileNotFoundError:
            print("✗ 未找到 product_mapping.json 文件，请先运行 add_products.py")
            exit(1)
    
    def search_products(self, keyword: str, page_size: int = SEARCH_PAGE_SIZE) -> List[str]:
        """搜索商品，返回商品ID列表"""
        try:
            response = requests.get(
                f"{API_BASE_URL}/shopmind-product-service/products/search",
                params={
                    "keyword": keyword,
                    "pageNumber": 1,
                    "pageSize": page_size
                },
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    products = data["data"]["data"]
                    return [str(p["id"]) for p in products]
            
            print(f"✗ 搜索失败：{response.text[:200]}")
            return []
        except Exception as e:
            print(f"✗ 搜索异常：{e}")
            return []
    
    def calculate_recall(self, query: str, returned_ids: List[str], relevant_ids: List[str]) -> float:
        """计算召回率 = (召回的相关商品数) / (总相关商品数)"""
        if not relevant_ids:
            return 0.0
        
        recalled_count = sum(1 for pid in returned_ids if pid in relevant_ids)
        recall = recalled_count / len(relevant_ids)
        return recall
    
    def calculate_precision(self, returned_ids: List[str], relevant_ids: List[str]) -> float:
        """计算精确率 = (召回的相关商品数) / (返回的商品总数)"""
        if not returned_ids:
            return 0.0
        
        recalled_count = sum(1 for pid in returned_ids if pid in relevant_ids)
        precision = recalled_count / len(returned_ids)
        return precision
    
    def calculate_f1_score(self, precision: float, recall: float) -> float:
        """计算F1分数 = 2 * (精确率 * 召回率) / (精确率 + 召回率)"""
        if precision + recall == 0:
            return 0.0
        return 2 * (precision * recall) / (precision + recall)
    
    def calculate_ndcg(self, returned_ids: List[str], relevant_ids: List[str], k: int = 10) -> float:
        """计算NDCG@k (归一化折损累积增益)"""
        if not returned_ids or not relevant_ids:
            return 0.0
        
        # DCG: 相关商品在前k个位置的累积增益
        dcg = 0.0
        for i, pid in enumerate(returned_ids[:k]):
            if pid in relevant_ids:
                dcg += 1.0 / math.log2(i + 2)
        
        # IDCG: 理想情况下的DCG（前k个都是相关商品）
        idcg = sum(1.0 / math.log2(i + 2) for i in range(min(k, len(relevant_ids))))
        
        if idcg == 0:
            return 0.0
        
        return dcg / idcg
    
    def calculate_mrr(self, returned_ids: List[str], relevant_ids: List[str]) -> float:
        """计算MRR (Mean Reciprocal Rank) - 第一个相关商品的倒数排名"""
        for i, pid in enumerate(returned_ids):
            if pid in relevant_ids:
                return 1.0 / (i + 1)
        return 0.0
    
    def calculate_map(self, returned_ids: List[str], relevant_ids: List[str]) -> float:
        """计算MAP (Mean Average Precision) - 平均精度均值"""
        if not relevant_ids:
            return 0.0
        
        relevant_count = 0
        precision_sum = 0.0
        
        for i, pid in enumerate(returned_ids):
            if pid in relevant_ids:
                relevant_count += 1
                precision_at_i = relevant_count / (i + 1)
                precision_sum += precision_at_i
        
        if relevant_count == 0:
            return 0.0
        
        return precision_sum / len(relevant_ids)
    
    def evaluate_query(self, query_info: Dict) -> Dict[str, Any]:
        """评估单个query"""
        query = query_info["query"]
        
        print(f"\n测试 Query: '{query}'")
        
        # 获取相关商品ID列表
        if query not in self.mapping_data["mapping"]:
            print(f"✗ 未找到query '{query}' 的映射数据")
            return None
        
        relevant_ids = [str(pid) for pid in self.mapping_data["mapping"][query]["related"]]
        print(f"  相关商品数：{len(relevant_ids)}")
        
        # 搜索商品
        start_time = time.time()
        returned_ids = self.search_products(query, SEARCH_PAGE_SIZE)
        response_time = (time.time() - start_time) * 1000  # 转换为毫秒
        
        print(f"  返回商品数：{len(returned_ids)}")
        print(f"  响应时间：{response_time:.2f}ms")
        
        # 计算各项指标
        recall = self.calculate_recall(query, returned_ids, relevant_ids)
        precision = self.calculate_precision(returned_ids, relevant_ids)
        f1_score = self.calculate_f1_score(precision, recall)
        ndcg_10 = self.calculate_ndcg(returned_ids, relevant_ids, k=10)
        mrr = self.calculate_mrr(returned_ids, relevant_ids)
        map_score = self.calculate_map(returned_ids, relevant_ids)
        
        result = {
            "query": query,
            "category": query_info.get("category", ""),
            "total_relevant": len(relevant_ids),
            "total_returned": len(returned_ids),
            "recalled_count": sum(1 for pid in returned_ids if pid in relevant_ids),
            "recall": recall,
            "precision": precision,
            "f1_score": f1_score,
            "ndcg@10": ndcg_10,
            "mrr": mrr,
            "map": map_score,
            "response_time_ms": response_time
        }
        
        print(f"  召回数量：{result['recalled_count']}/{len(relevant_ids)}")
        print(f"  召回率：{recall*100:.2f}%")
        print(f"  精确率：{precision*100:.2f}%")
        print(f"  F1分数：{f1_score:.4f}")
        print(f"  NDCG@10：{ndcg_10:.4f}")
        print(f"  MRR：{mrr:.4f}")
        print(f"  MAP：{map_score:.4f}")
        
        return result
    
    def evaluate_all(self):
        """评估所有query"""
        print("\n" + "="*60)
        print("开始召回率测试")
        print("="*60)
        print(f"测试Query数量：{len(self.mapping_data['queries'])}")
        print(f"搜索页大小：{SEARCH_PAGE_SIZE}")
        print(f"执行方式：串行")
        print()
        
        for i, query_info in enumerate(self.mapping_data["queries"], 1):
            print(f"\n{'='*60}")
            print(f"[{i}/{len(self.mapping_data['queries'])}]")
            
            result = self.evaluate_query(query_info)
            if result:
                self.results.append(result)
            
            # 间隔2秒，避免请求过快
            if i < len(self.mapping_data["queries"]):
                time.sleep(2)
        
        # 生成报告
        self.generate_report()
    
    def generate_report(self):
        """生成测试报告"""
        print("\n" + "="*60)
        print("生成测试报告")
        print("="*60)
        
        if not self.results:
            print("没有测试结果")
            return
        
        # 计算平均指标
        avg_recall = statistics.mean(r["recall"] for r in self.results)
        avg_precision = statistics.mean(r["precision"] for r in self.results)
        avg_f1 = statistics.mean(r["f1_score"] for r in self.results)
        avg_ndcg = statistics.mean(r["ndcg@10"] for r in self.results)
        avg_mrr = statistics.mean(r["mrr"] for r in self.results)
        avg_map = statistics.mean(r["map"] for r in self.results)
        avg_response_time = statistics.mean(r["response_time_ms"] for r in self.results)
        
        # 计算标准差
        std_recall = statistics.stdev(r["recall"] for r in self.results) if len(self.results) > 1 else 0
        std_precision = statistics.stdev(r["precision"] for r in self.results) if len(self.results) > 1 else 0
        std_f1 = statistics.stdev(r["f1_score"] for r in self.results) if len(self.results) > 1 else 0
        
        # 计算中位数
        median_recall = statistics.median(r["recall"] for r in self.results)
        median_precision = statistics.median(r["precision"] for r in self.results)
        
        # 找出最好和最差的query
        best_recall_result = max(self.results, key=lambda x: x["recall"])
        worst_recall_result = min(self.results, key=lambda x: x["recall"])
        best_f1_result = max(self.results, key=lambda x: x["f1_score"])
        
        # 按query类型分组统计
        query_type_stats = {
            "简单词": [],
            "复合词-双属性": [],
            "复合词-多属性": [],
            "口语化/错别字": []
        }
        
        for result in self.results:
            query = result["query"]
            # 简单分类逻辑
            if any(char in query for char in ["极", "汽", "容", "库", "千", "暧", "退"]):
                query_type_stats["口语化/错别字"].append(result)
            elif len(query.replace(" ", "")) > 8:
                query_type_stats["复合词-多属性"].append(result)
            elif len(query.replace(" ", "")) > 4:
                query_type_stats["复合词-双属性"].append(result)
            else:
                query_type_stats["简单词"].append(result)
        
        # 构建报告
        report = {
            "测试信息": {
                "测试时间": datetime.now().isoformat(),
                "测试Query数量": len(self.results),
                "搜索页大小": SEARCH_PAGE_SIZE,
                "商品映射创建时间": self.mapping_data.get("created_at", "未知")
            },
            "整体指标": {
                "平均召回率": f"{avg_recall*100:.2f}%",
                "平均精确率": f"{avg_precision*100:.2f}%",
                "平均F1分数": f"{avg_f1:.4f}",
                "平均NDCG@10": f"{avg_ndcg:.4f}",
                "平均MRR": f"{avg_mrr:.4f}",
                "平均MAP": f"{avg_map:.4f}",
                "平均响应时间": f"{avg_response_time:.2f}ms",
                "召回率标准差": f"{std_recall:.4f}",
                "精确率标准差": f"{std_precision:.4f}",
                "F1标准差": f"{std_f1:.4f}",
                "召回率中位数": f"{median_recall*100:.2f}%",
                "精确率中位数": f"{median_precision*100:.2f}%"
            },
            "最佳召回表现": {
                "Query": best_recall_result["query"],
                "召回率": f"{best_recall_result['recall']*100:.2f}%",
                "精确率": f"{best_recall_result['precision']*100:.2f}%",
                "F1分数": f"{best_recall_result['f1_score']:.4f}",
                "召回数量": f"{best_recall_result['recalled_count']}/{best_recall_result['total_relevant']}"
            },
            "最差召回表现": {
                "Query": worst_recall_result["query"],
                "召回率": f"{worst_recall_result['recall']*100:.2f}%",
                "精确率": f"{worst_recall_result['precision']*100:.2f}%",
                "F1分数": f"{worst_recall_result['f1_score']:.4f}",
                "召回数量": f"{worst_recall_result['recalled_count']}/{worst_recall_result['total_relevant']}"
            },
            "最佳F1表现": {
                "Query": best_f1_result["query"],
                "召回率": f"{best_f1_result['recall']*100:.2f}%",
                "精确率": f"{best_f1_result['precision']*100:.2f}%",
                "F1分数": f"{best_f1_result['f1_score']:.4f}"
            },
            "按Query类型统计": {},
            "详细结果": self.results
        }
        
        # 计算各类型平均指标
        for qtype, results in query_type_stats.items():
            if results:
                report["按Query类型统计"][qtype] = {
                    "数量": len(results),
                    "平均召回率": f"{statistics.mean(r['recall'] for r in results)*100:.2f}%",
                    "平均精确率": f"{statistics.mean(r['precision'] for r in results)*100:.2f}%",
                    "平均F1分数": f"{statistics.mean(r['f1_score'] for r in results):.4f}",
                    "平均NDCG@10": f"{statistics.mean(r['ndcg@10'] for r in results):.4f}",
                    "平均响应时间": f"{statistics.mean(r['response_time_ms'] for r in results):.2f}ms"
                }
        
        # 保存报告
        report_file = f"recall_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"\n✓ 测试报告已保存到：{report_file}")
        
        # 打印摘要
        print("\n" + "="*60)
        print("测试摘要")
        print("="*60)
        print(f"测试Query数量：{len(self.results)}")
        print(f"\n核心指标：")
        print(f"  平均召回率：{avg_recall*100:.2f}% (标准差: {std_recall:.4f})")
        print(f"  平均精确率：{avg_precision*100:.2f}% (标准差: {std_precision:.4f})")
        print(f"  平均F1分数：{avg_f1:.4f} (标准差: {std_f1:.4f})")
        print(f"\n排序质量指标：")
        print(f"  平均NDCG@10：{avg_ndcg:.4f}")
        print(f"  平均MRR：{avg_mrr:.4f}")
        print(f"  平均MAP：{avg_map:.4f}")
        print(f"\n性能指标：")
        print(f"  平均响应时间：{avg_response_time:.2f}ms")
        print(f"\n极值分析：")
        print(f"  最佳Query：{best_recall_result['query']} (召回率 {best_recall_result['recall']*100:.2f}%)")
        print(f"  最差Query：{worst_recall_result['query']} (召回率 {worst_recall_result['recall']*100:.2f}%)")
        print(f"\n按Query类型统计：")
        for qtype, stats in report["按Query类型统计"].items():
            print(f"  {qtype}：{stats['数量']}个，平均召回率 {stats['平均召回率']}，F1 {stats['平均F1分数']}")
        print("="*60)


def main():
    """主函数"""
    print("="*60)
    print("ShopMind 召回率测试脚本")
    print("="*60)
    
    evaluator = RecallEvaluator()
    evaluator.evaluate_all()
    
    print("\n脚本执行完成！")


if __name__ == "__main__":
    main()
