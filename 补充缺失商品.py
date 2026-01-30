# -*- coding: utf-8 -*-
"""
补充缺失商品脚本
功能：根据 product_mapping.json，只添加缺失的商品
"""

import requests
import json
import time
from typing import List, Dict, Any
from datetime import datetime
import random
import base64
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import sys

# 从 add_products.py 导入配置
API_BASE_URL = "http://124.223.73.34/api"
LOGIN_PHONE = "19011289503"
LOGIN_PASSWORD = "123456"  # 请修改为你的密码

BATCH_INTERVAL = 30  # 批次间隔（秒）

# 商品分类ID映射
CATEGORY_ID_MAP = {
    "裤子": "100005",
    "上衣": "100005",
    "鞋子": "100005",
    "外套": "100005",
    "裙子": "100005",
    "T恤": "100005",
    "卫衣": "100005",
    "运动裤": "100005"
}

GENDERS = ["男", "女", "中性"]
SEASONS = ["冬季", "夏季", "春秋季", "四季"]
SCENES = ["运动", "通勤", "户外", "休闲", "商务"]
FEATURES = ["加绒", "薄款", "高腰", "宽松", "修身", "速干", "透气", "加厚", "防晒"]
STYLES = ["牛仔", "棉质", "雪纺", "针织", "连帽", "破洞", "直筒", "阔腿", "印花", "纯色"]

SKU_COLORS = ["白色", "黑色", "灰色", "蓝色", "红色"]
SKU_SIZES = ["M码", "L码", "XL码"]

ADDRESSES = [
    {"provinceCode": "44", "provinceName": "广东省", "cityCode": "4407", "cityName": "江门市", "districtCode": "440781", "districtName": "台山市", "detail": ""},
    {"provinceCode": "11", "provinceName": "北京市", "cityCode": "1101", "cityName": "北京市", "districtCode": "110101", "districtName": "东城区", "detail": ""},
    {"provinceCode": "31", "provinceName": "上海市", "cityCode": "3101", "cityName": "上海市", "districtCode": "310101", "districtName": "黄浦区", "detail": ""},
    {"provinceCode": "33", "provinceName": "浙江省", "cityCode": "3301", "cityName": "杭州市", "districtCode": "330102", "districtName": "上城区", "detail": ""},
]


class ImageGenerator:
    """图片生成器"""
    
    @staticmethod
    def generate_text_image(text: str, width: int = 800, height: int = 600, 
                           bg_color: tuple = (255, 255, 255),
                           text_color: tuple = (50, 50, 50),
                           font_size: int = 40) -> str:
        image = Image.new('RGB', (width, height), bg_color)
        draw = ImageDraw.Draw(image)
        
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/MiSans-Regular.otf", font_size)
        except:
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size)
            except:
                font = ImageFont.load_default()
        
        max_chars_per_line = 20
        lines = []
        current_line = ""
        for char in text:
            current_line += char
            if len(current_line) >= max_chars_per_line:
                lines.append(current_line)
                current_line = ""
        if current_line:
            lines.append(current_line)
        
        line_height = font_size + 10
        total_text_height = len(lines) * line_height
        y_offset = (height - total_text_height) // 2
        
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            x = (width - text_width) // 2
            draw.text((x, y_offset), line, fill=text_color, font=font)
            y_offset += line_height
        
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        img_base64 = base64.b64encode(buffered.getvalue()).decode()
        
        return f"data:image/png;base64,{img_base64}"
    
    @staticmethod
    def generate_cover_image(product_name: str) -> str:
        return ImageGenerator.generate_text_image(
            text=product_name,
            width=800, height=800,
            bg_color=(245, 245, 250),
            text_color=(30, 30, 30),
            font_size=36
        )
    
    @staticmethod
    def generate_detail_image(description: str) -> str:
        text = description[:50] + "..." if len(description) > 50 else description
        return ImageGenerator.generate_text_image(
            text=text,
            width=800, height=600,
            bg_color=(250, 250, 255),
            text_color=(60, 60, 60),
            font_size=32
        )


class ProductFiller:
    """商品补充器"""
    
    def __init__(self):
        self.token = None
        self.image_gen = ImageGenerator()
        self.mapping_data = None
        
    def load_mapping(self):
        """加载映射文件"""
        try:
            with open("product_mapping.json", "r", encoding="utf-8") as f:
                self.mapping_data = json.load(f)
            print("✓ 已加载 product_mapping.json")
        except FileNotFoundError:
            print("✗ 未找到 product_mapping.json 文件")
            sys.exit(1)
    
    def login(self) -> bool:
        """登录"""
        print("正在登录...", flush=True)
        try:
            response = requests.post(
                f"{API_BASE_URL}/shopmind-auth-service/authorization/login",
                json={"phoneNumber": LOGIN_PHONE, "password": LOGIN_PASSWORD},
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    self.token = data["data"]["token"]
                    print(f"✓ 登录成功", flush=True)
                    return True
            
            print(f"✗ 登录失败：{response.text}", flush=True)
            return False
        except Exception as e:
            print(f"✗ 登录异常：{e}", flush=True)
            return False
    
    def generate_sku_data(self, base_price: int) -> tuple:
        """生成SKU"""
        colors = random.sample(SKU_COLORS, 2)
        sizes = random.sample(SKU_SIZES, 2)
        
        sku_specs = [
            {"name": "颜色", "values": [{"value": color} for color in colors]},
            {"name": "大小", "values": [{"value": size} for size in sizes]}
        ]
        
        sku_items = []
        for color in colors:
            for size in sizes:
                sku_items.append({
                    "specs": {"颜色": color, "大小": size},
                    "price": base_price,
                    "stock": random.randint(5, 20)
                })
        
        return sku_specs, sku_items
    
    def generate_product_for_query(self, query: str, category: str, is_related: bool) -> Dict[str, Any]:
        """生成商品数据（简化版，复用 add_products.py 的逻辑）"""
        if is_related:
            name_parts = [category]
            
            if "男" in query or "男士" in query or "男式" in query:
                name_parts.append(random.choice(["男", "男士", "男式"]))
            elif "女" in query or "女式" in query or "女士" in query:
                name_parts.append(random.choice(["女", "女式", "女士"]))
            
            if "冬" in query or "冬季" in query or "冬极" in query:
                name_parts.append("冬季")
                name_parts.append(random.choice(["加绒", "加厚", "保暖"]))
            elif "夏" in query or "夏季" in query or "夏天" in query:
                name_parts.append("夏季")
                name_parts.append(random.choice(["薄款", "透气", "速干"]))
            elif "春" in query or "秋" in query:
                name_parts.append("春秋季")
            
            for keyword in ["运动", "通勤", "户外", "休闲", "商务", "高腰", "宽松", "修身", 
                           "加绒", "薄款", "透气", "速干", "防晒", "保暖", "加厚",
                           "牛仔", "棉", "针织", "雪纺", "连帽", "破洞", "直筒", "阔腿", "印花", "纯色", "拉链"]:
                if keyword in query and keyword not in name_parts:
                    name_parts.append(keyword)
            
            if len(name_parts) < 4:
                extra_styles = [s for s in STYLES if s not in name_parts]
                if extra_styles:
                    name_parts.append(random.choice(extra_styles))
        else:
            # 不相关商品
            diff_categories = [c for c in CATEGORY_ID_MAP.keys() if c != category]
            name_parts = [random.choice(diff_categories) if diff_categories else category]
            name_parts.append(random.choice(GENDERS))
            name_parts.append(random.choice(SEASONS))
            name_parts.append(random.choice(STYLES))
            if random.random() > 0.5:
                name_parts.append(random.choice(FEATURES))
        
        product_name = "".join(name_parts)
        price = random.randint(50, 500)
        description = f"{product_name}，采用优质面料，舒适透气，适合日常穿着"
        
        print(f"  生成图片...", flush=True)
        cover_image = self.image_gen.generate_cover_image(product_name)
        detail_image = self.image_gen.generate_detail_image(description)
        
        sku_specs, sku_items = self.generate_sku_data(price)
        address = random.choice(ADDRESSES)
        category_id = CATEGORY_ID_MAP.get(category, "100005")
        
        return {
            "name": product_name,
            "coverImage": cover_image,
            "detailImages": [detail_image],
            "price": price,
            "priceRange": {"min": 0, "max": 0},
            "skuSpecs": sku_specs,
            "skuItems": sku_items,
            "description": description,
            "category": category_id,
            "provinceCode": address["provinceCode"],
            "provinceName": address["provinceName"],
            "cityCode": address["cityCode"],
            "cityName": address["cityName"],
            "districtCode": address["districtCode"],
            "districtName": address["districtName"],
            "detailAddress": address["detail"]
        }
    
    def create_product(self, product_data: Dict[str, Any]) -> str:
        """创建商品"""
        try:
            response = requests.post(
                f"{API_BASE_URL}/shopmind-product-service/merchant/products",
                json=product_data,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.token}"
                },
                timeout=60
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    return str(data["data"]["id"])
            
            print(f"✗ 创建失败（状态码 {response.status_code}）：{response.text[:300]}", flush=True)
            return None
        except Exception as e:
            print(f"✗ 创建异常：{e}", flush=True)
            return None
    
    def fill_missing_products(self):
        """补充缺失的商品"""
        print("\n" + "="*60)
        print("开始补充缺失商品")
        print("="*60)
        
        missing_products = []
        
        # 分析缺失的商品
        for query_info in self.mapping_data['queries']:
            query = query_info['query']
            category = query_info['category']
            
            mapping = self.mapping_data['mapping'].get(query, {'related': [], 'unrelated': []})
            related_count = len(mapping.get('related', []))
            unrelated_count = len(mapping.get('unrelated', []))
            
            # 补充相关商品
            for i in range(related_count, 10):
                missing_products.append({
                    'query': query,
                    'category': category,
                    'is_related': True,
                    'type': f'相关商品 {i+1}/10'
                })
            
            # 补充不相关商品
            for i in range(unrelated_count, 7):
                missing_products.append({
                    'query': query,
                    'category': category,
                    'is_related': False,
                    'type': f'不相关商品 {i+1}/7'
                })
        
        print(f"\n需要补充的商品数：{len(missing_products)} 个")
        print(f"预计耗时：{len(missing_products) * BATCH_INTERVAL / 60:.1f} 分钟\n")
        
        created_count = 0
        failed_count = 0
        
        for i, item in enumerate(missing_products, 1):
            print(f"\n{'='*60}")
            print(f"[{i}/{len(missing_products)}] Query: {item['query']} | {item['type']}")
            print(f"{'='*60}")
            
            product_data = self.generate_product_for_query(
                item['query'], 
                item['category'], 
                item['is_related']
            )
            
            print(f"创建商品: {product_data['name'][:40]}...", flush=True)
            product_id = self.create_product(product_data)
            
            if product_id:
                created_count += 1
                print(f"✓ 创建成功 (ID: {product_id})", flush=True)
                
                # 更新映射
                if item['query'] not in self.mapping_data['mapping']:
                    self.mapping_data['mapping'][item['query']] = {'related': [], 'unrelated': []}
                
                if item['is_related']:
                    self.mapping_data['mapping'][item['query']]['related'].append(product_id)
                else:
                    self.mapping_data['mapping'][item['query']]['unrelated'].append(product_id)
            else:
                failed_count += 1
                print(f"✗ 创建失败", flush=True)
            
            # 间隔
            if i < len(missing_products):
                print(f"\n⏸ 等待 {BATCH_INTERVAL} 秒...", flush=True)
                time.sleep(BATCH_INTERVAL)
        
        print(f"\n{'='*60}")
        print(f"补充完成！")
        print(f"成功：{created_count} 个")
        print(f"失败：{failed_count} 个")
        print(f"{'='*60}\n")
        
        # 保存更新后的映射
        self.save_mapping()
    
    def save_mapping(self):
        """保存映射文件"""
        with open("product_mapping.json", "w", encoding="utf-8") as f:
            json.dump(self.mapping_data, f, ensure_ascii=False, indent=2)
        print(f"✓ 映射关系已更新", flush=True)


def main():
    print("="*60)
    print("ShopMind 补充缺失商品脚本")
    print("="*60)
    
    filler = ProductFiller()
    filler.load_mapping()
    
    if not filler.login():
        print("登录失败，请检查账号密码")
        return
    
    filler.fill_missing_products()
    
    print("\n脚本执行完成！")


if __name__ == "__main__":
    main()
