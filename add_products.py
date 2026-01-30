# -*- coding: utf-8 -*-
"""
商品批量添加脚本 - ShopMind 召回率测试
功能：添加1000个测试商品用于召回率测试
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

# ==================== 配置 ====================
API_BASE_URL = "http://124.223.73.34/api"
BATCH_SIZE = 2  # 每批处理数量
BATCH_INTERVAL = 30  # 批次间隔（秒）

# 认证信息（需要先注册一个商家账号）
LOGIN_PHONE = "19011289503"  # 请修改为你的商家账号
LOGIN_PASSWORD = "123456"  # 请修改为你的密码

# ==================== 数据维度定义 ====================
CATEGORIES = ["裤子", "上衣", "鞋子", "外套", "裙子", "T恤", "卫衣", "运动裤"]
# 商品分类ID映射（目前衣服只有一个分类，分类id 为 100005）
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

# SKU规格配置
SKU_COLORS = ["白色", "黑色", "灰色", "蓝色", "红色"]
SKU_SIZES = ["M码", "L码", "XL码"]

# ==================== 60个测试Query ====================
TEST_QUERIES = [
    # === 简单词 (10个) ===
    {"query": "裤子", "category": "裤子", "related_count": 10},
    {"query": "男鞋", "category": "鞋子", "related_count": 10},
    {"query": "冬季外套", "category": "外套", "related_count": 10},
    {"query": "女裙", "category": "裙子", "related_count": 10},
    {"query": "T恤", "category": "T恤", "related_count": 10},
    {"query": "卫衣", "category": "卫衣", "related_count": 10},
    {"query": "运动裤", "category": "运动裤", "related_count": 10},
    {"query": "上衣", "category": "上衣", "related_count": 10},
    {"query": "女鞋", "category": "鞋子", "related_count": 10},
    {"query": "男装", "category": "上衣", "related_count": 10},
    
    # === 复合词 - 双属性 (20个) ===
    {"query": "冬季男裤", "category": "裤子", "related_count": 10},
    {"query": "夏季女鞋", "category": "鞋子", "related_count": 10},
    {"query": "运动上衣", "category": "上衣", "related_count": 10},
    {"query": "通勤外套", "category": "外套", "related_count": 10},
    {"query": "休闲T恤", "category": "T恤", "related_count": 10},
    {"query": "女式裙子", "category": "裙子", "related_count": 10},
    {"query": "男士卫衣", "category": "卫衣", "related_count": 10},
    {"query": "春季外套", "category": "外套", "related_count": 10},
    {"query": "户外鞋子", "category": "鞋子", "related_count": 10},
    {"query": "薄款上衣", "category": "上衣", "related_count": 10},
    {"query": "高腰裤子", "category": "裤子", "related_count": 10},
    {"query": "宽松T恤", "category": "T恤", "related_count": 10},
    {"query": "加绒卫衣", "category": "卫衣", "related_count": 10},
    {"query": "透气运动裤", "category": "运动裤", "related_count": 10},
    {"query": "修身裙子", "category": "裙子", "related_count": 10},
    {"query": "防晒外套", "category": "外套", "related_count": 10},
    {"query": "速干上衣", "category": "上衣", "related_count": 10},
    {"query": "商务鞋子", "category": "鞋子", "related_count": 10},
    {"query": "纯色T恤", "category": "T恤", "related_count": 10},
    {"query": "印花裙子", "category": "裙子", "related_count": 10},
    
    # === 复合词 - 三属性及以上 (20个) ===
    {"query": "冬季男裤加绒", "category": "裤子", "related_count": 10},
    {"query": "女式高腰牛仔裤", "category": "裤子", "related_count": 10},
    {"query": "运动速干T恤", "category": "T恤", "related_count": 10},
    {"query": "男士连帽卫衣加厚", "category": "卫衣", "related_count": 10},
    {"query": "夏季女鞋透气", "category": "鞋子", "related_count": 10},
    {"query": "春季通勤外套薄款", "category": "外套", "related_count": 10},
    {"query": "女式阔腿裤高腰", "category": "裤子", "related_count": 10},
    {"query": "男士休闲运动裤", "category": "运动裤", "related_count": 10},
    {"query": "冬季加绒卫衣女", "category": "卫衣", "related_count": 10},
    {"query": "夏季薄款防晒衣", "category": "外套", "related_count": 10},
    {"query": "户外速干运动上衣", "category": "上衣", "related_count": 10},
    {"query": "女式针织连衣裙", "category": "裙子", "related_count": 10},
    {"query": "男士宽松直筒裤", "category": "裤子", "related_count": 10},
    {"query": "纯棉透气T恤男", "category": "T恤", "related_count": 10},
    {"query": "春季雪纺印花裙", "category": "裙子", "related_count": 10},
    {"query": "冬季保暖加厚外套", "category": "外套", "related_count": 10},
    {"query": "女士运动透气鞋", "category": "鞋子", "related_count": 10},
    {"query": "男式破洞牛仔裤", "category": "裤子", "related_count": 10},
    {"query": "夏季宽松棉质T恤", "category": "T恤", "related_count": 10},
    {"query": "女式连帽拉链卫衣", "category": "卫衣", "related_count": 10},
    
    # === 口语化/错别字 (10个) ===
    {"query": "冬极裤子男", "category": "裤子", "related_count": 10},
    {"query": "女鞋子夏天", "category": "鞋子", "related_count": 10},
    {"query": "男t恤纯棉", "category": "T恤", "related_count": 10},
    {"query": "卫衣女加容", "category": "卫衣", "related_count": 10},
    {"query": "裙子碎花夏", "category": "裙子", "related_count": 10},
    {"query": "外套保暧", "category": "外套", "related_count": 10},
    {"query": "裤子阔退", "category": "裤子", "related_count": 10},
    {"query": "运动库透气", "category": "运动裤", "related_count": 10},
    {"query": "上衣速千", "category": "上衣", "related_count": 10},
    {"query": "鞋子透汽", "category": "鞋子", "related_count": 10},
]

# ==================== 地址信息 ====================
ADDRESSES = [
    {"provinceCode": "44", "provinceName": "广东省", "cityCode": "4407", "cityName": "江门市", "districtCode": "440781", "districtName": "台山市", "detail": ""},
    {"provinceCode": "11", "provinceName": "北京市", "cityCode": "1101", "cityName": "北京市", "districtCode": "110101", "districtName": "东城区", "detail": ""},
    {"provinceCode": "31", "provinceName": "上海市", "cityCode": "3101", "cityName": "上海市", "districtCode": "310101", "districtName": "黄浦区", "detail": ""},
    {"provinceCode": "33", "provinceName": "浙江省", "cityCode": "3301", "cityName": "杭州市", "districtCode": "330102", "districtName": "上城区", "detail": ""},
]


class ImageGenerator:
    """图片生成器 - 生成带文字的图片并转为base64"""
    
    @staticmethod
    def generate_text_image(text: str, width: int = 800, height: int = 600, 
                           bg_color: tuple = (255, 255, 255),
                           text_color: tuple = (50, 50, 50),
                           font_size: int = 40) -> str:
        """
        生成带文字的图片并返回base64编码
        
        Args:
            text: 要显示的文字
            width: 图片宽度
            height: 图片高度
            bg_color: 背景色RGB
            text_color: 文字颜色RGB
            font_size: 字体大小
            
        Returns:
            base64编码的图片字符串 (data:image/png;base64,...)
        """
        # 创建图片
        image = Image.new('RGB', (width, height), bg_color)
        draw = ImageDraw.Draw(image)
        
        # 尝试使用系统字体，如果失败则使用默认字体
        try:
            # Windows系统字体路径
            font = ImageFont.truetype("C:/Windows/Fonts/MiSans-Regular.otf", font_size)
        except:
            try:
                # Linux系统字体路径
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size)
            except:
                # 使用默认字体
                font = ImageFont.load_default()
        
        # 文字换行处理（每行最多显示20个字符）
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
        
        # 计算文字总高度
        line_height = font_size + 10
        total_text_height = len(lines) * line_height
        
        # 从顶部开始绘制文字
        y_offset = (height - total_text_height) // 2
        
        for line in lines:
            # 获取文字边界框
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            
            # 居中绘制
            x = (width - text_width) // 2
            draw.text((x, y_offset), line, fill=text_color, font=font)
            y_offset += line_height
        
        # 转换为base64
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        img_base64 = base64.b64encode(buffered.getvalue()).decode()
        
        return f"data:image/png;base64,{img_base64}"
    
    @staticmethod
    def generate_cover_image(product_name: str) -> str:
        """生成商品封面图（包含商品名称）"""
        return ImageGenerator.generate_text_image(
            text=product_name,
            width=800,
            height=800,
            bg_color=(245, 245, 250),
            text_color=(30, 30, 30),
            font_size=36
        )
    
    @staticmethod
    def generate_detail_image(description: str) -> str:
        """生成商品详情图（包含描述片段）"""
        # 取描述的前50个字符
        text = description[:50] + "..." if len(description) > 50 else description
        return ImageGenerator.generate_text_image(
            text=text,
            width=800,
            height=600,
            bg_color=(250, 250, 255),
            text_color=(60, 60, 60),
            font_size=32
        )


class ProductGenerator:
    """商品数据生成器"""
    
    def __init__(self):
        self.token = None
        self.product_mapping = {}  # query -> [相关商品ID列表, 不相关商品ID列表]
        self.image_gen = ImageGenerator()
        
    def login(self) -> bool:
        """登录获取token"""
        print("正在登录...")
        try:
            response = requests.post(
                f"{API_BASE_URL}/shopmind-auth-service/authorization/login",
                json={
                    "phoneNumber": LOGIN_PHONE,
                    "password": LOGIN_PASSWORD
                },
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    self.token = data["data"]["token"]
                    print(f"✓ 登录成功")
                    return True
            
            print(f"✗ 登录失败：{response.text}")
            return False
        except Exception as e:
            print(f"✗ 登录异常：{e}")
            return False
    
    def generate_sku_data(self, base_price: int) -> tuple:
        """生成SKU规格和SKU项"""
        # 随机选择2个颜色和2个尺码
        colors = random.sample(SKU_COLORS, 2)
        sizes = random.sample(SKU_SIZES, 2)
        
        # 构建SKU规格
        sku_specs = [
            {
                "name": "颜色",
                "values": [{"value": color} for color in colors]
            },
            {
                "name": "大小",
                "values": [{"value": size} for size in sizes]
            }
        ]
        
        # 构建SKU项（颜色x尺码的笛卡尔积）
        sku_items = []
        for color in colors:
            for size in sizes:
                sku_items.append({
                    "specs": {
                        "颜色": color,
                        "大小": size
                    },
                    "price": base_price,
                    "stock": random.randint(5, 20)
                })
        
        return sku_specs, sku_items
    
    def generate_product_for_query(self, query_info: Dict, is_related: bool) -> Dict[str, Any]:
        """为特定query生成商品数据"""
        query = query_info["query"]
        category = query_info["category"]
        
        if is_related:
            # 生成相关商品：包含query中的关键词
            name_parts = [category]
            
            # 根据query添加相关属性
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
            
            if "运动" in query or "运动库" in query:
                name_parts.append("运动")
            if "通勤" in query:
                name_parts.append("通勤")
            if "户外" in query:
                name_parts.append("户外")
            if "休闲" in query:
                name_parts.append("休闲")
            if "商务" in query:
                name_parts.append("商务")
            
            if "高腰" in query:
                name_parts.append("高腰")
            if "宽松" in query:
                name_parts.append("宽松")
            if "修身" in query:
                name_parts.append("修身")
            if "加绒" in query or "加容" in query:
                if "加绒" not in name_parts:
                    name_parts.append("加绒")
            if "薄款" in query:
                if "薄款" not in name_parts:
                    name_parts.append("薄款")
            if "透气" in query or "透汽" in query:
                name_parts.append("透气")
            if "速干" in query or "速千" in query:
                name_parts.append("速干")
            if "防晒" in query:
                name_parts.append("防晒")
            if "保暖" in query or "保暧" in query:
                if "保暖" not in name_parts:
                    name_parts.append("保暖")
            if "加厚" in query:
                if "加厚" not in name_parts:
                    name_parts.append("加厚")
            
            if "牛仔" in query:
                name_parts.append("牛仔")
            if "棉" in query or "纯棉" in query:
                name_parts.append("纯棉")
            if "针织" in query:
                name_parts.append("针织")
            if "雪纺" in query:
                name_parts.append("雪纺")
            if "连帽" in query:
                name_parts.append("连帽")
            if "破洞" in query:
                name_parts.append("破洞")
            if "直筒" in query:
                name_parts.append("直筒")
            if "阔腿" in query or "阔退" in query:
                name_parts.append("阔腿")
            if "印花" in query or "碎花" in query:
                name_parts.append("印花")
            if "纯色" in query:
                name_parts.append("纯色")
            if "拉链" in query:
                name_parts.append("拉链")
            
            # 添加一些随机词增加多样性
            if len(name_parts) < 4:
                extra_styles = [s for s in STYLES if s not in name_parts]
                if extra_styles:
                    name_parts.append(random.choice(extra_styles))
        else:
            # 生成不相关商品：随机组合，避免query中的关键词
            name_parts = []
            
            # 选择不同的品类
            diff_categories = [c for c in CATEGORIES if c != category]
            if diff_categories:
                name_parts.append(random.choice(diff_categories))
            else:
                name_parts.append(category)
            
            # 随机添加属性（避免query中的关键词）
            name_parts.append(random.choice(GENDERS))
            name_parts.append(random.choice(SEASONS))
            name_parts.append(random.choice(STYLES))
            if random.random() > 0.5:
                name_parts.append(random.choice(FEATURES))
        
        # 组合商品名称
        product_name = "".join(name_parts)
        
        # 生成价格
        price = random.randint(50, 500)
        
        # 生成描述
        description_parts = name_parts[:3]
        description = f"{product_name}，采用优质面料，舒适透气，适合日常穿着，{'、'.join(description_parts)}的设计让您时尚又舒适"
        
        # 生成图片（base64编码）
        cover_image = self.image_gen.generate_cover_image(product_name)
        detail_image = self.image_gen.generate_detail_image(description)
        
        # 生成SKU数据
        sku_specs, sku_items = self.generate_sku_data(price)
        
        # 随机选择地址
        address = random.choice(ADDRESSES)
        
        # 获取分类ID
        category_id = CATEGORY_ID_MAP.get(category, "100005")
        
        # 构建商品数据（参考示例格式）
        product_data = {
            "name": product_name,
            "coverImage": cover_image,
            "detailImages": [detail_image],
            "price": price,
            "priceRange": {
                "min": 0,
                "max": 0
            },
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
        
        return product_data
    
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
                timeout=60  # 增加超时时间，因为审批和向量化需要时间
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    product_id = data["data"]["id"]
                    return str(product_id)
            
            print(f"✗ 创建商品失败：{response.text[:200]}")
            return None
        except Exception as e:
            print(f"✗ 创建商品异常：{e}")
            return None
    
    def generate_all_products(self):
        """生成所有商品"""
        print(f"\n开始生成商品数据...")
        print(f"总计：{len(TEST_QUERIES)} 个query，每个query对应 10 个相关商品 + 7 个不相关商品")
        print(f"预计生成：{len(TEST_QUERIES) * 17} 个商品")
        print(f"批次大小：{BATCH_SIZE}，批次间隔：{BATCH_INTERVAL}秒")
        print(f"预计耗时：{(len(TEST_QUERIES) * 17 / BATCH_SIZE * BATCH_INTERVAL / 3600):.2f} 小时\n")
        
        all_products = []
        
        for query_info in TEST_QUERIES:
            query = query_info["query"]
            
            # 生成10个相关商品
            for i in range(10):
                all_products.append({
                    "query_info": query_info,
                    "query": query,
                    "is_related": True
                })
            
            # 生成7个不相关商品
            for i in range(7):
                all_products.append({
                    "query_info": query_info,
                    "query": query,
                    "is_related": False
                })
        
        # 打乱顺序（避免按query顺序添加）
        random.shuffle(all_products)
        
        # 批量创建商品
        print(f"开始创建商品（总计 {len(all_products)} 个）...")
        
        created_count = 0
        failed_count = 0
        
        for i in range(0, len(all_products), BATCH_SIZE):
            batch = all_products[i:i+BATCH_SIZE]
            batch_num = i // BATCH_SIZE + 1
            total_batches = (len(all_products) + BATCH_SIZE - 1) // BATCH_SIZE
            
            print(f"\n{'='*60}")
            print(f"批次 {batch_num}/{total_batches}")
            print(f"{'='*60}")
            
            for item in batch:
                query_info = item["query_info"]
                query = item["query"]
                is_related = item["is_related"]
                
                print(f"\n生成商品数据...")
                product_data = self.generate_product_for_query(query_info, is_related)
                
                print(f"创建商品: {product_data['name'][:40]}...")
                product_id = self.create_product(product_data)
                
                if product_id:
                    created_count += 1
                    rel_type = "相关" if is_related else "不相关"
                    print(f"✓ [{created_count}/{len(all_products)}] 创建成功 (ID: {product_id}, Query: {query}, {rel_type})")
                    
                    # 记录映射关系
                    if query not in self.product_mapping:
                        self.product_mapping[query] = {"related": [], "unrelated": []}
                    
                    if is_related:
                        self.product_mapping[query]["related"].append(product_id)
                    else:
                        self.product_mapping[query]["unrelated"].append(product_id)
                else:
                    failed_count += 1
                    print(f"✗ [{created_count + failed_count}/{len(all_products)}] 创建失败")
            
            # 批次间隔
            if i + BATCH_SIZE < len(all_products):
                print(f"\n⏸ 等待 {BATCH_INTERVAL} 秒后继续下一批次...")
                time.sleep(BATCH_INTERVAL)
        
        print(f"\n{'='*60}")
        print(f"商品创建完成！")
        print(f"成功：{created_count} 个")
        print(f"失败：{failed_count} 个")
        print(f"{'='*60}\n")
        
        # 保存映射关系
        self.save_mapping()
    
    def save_mapping(self):
        """保存query到商品的映射关系"""
        mapping_file = "product_mapping.json"
        
        with open(mapping_file, "w", encoding="utf-8") as f:
            json.dump({
                "queries": TEST_QUERIES,
                "mapping": self.product_mapping,
                "created_at": datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)
        
        print(f"✓ 映射关系已保存到：{mapping_file}")


def main():
    """主函数"""
    print("="*60)
    print("ShopMind 商品批量添加脚本")
    print("="*60)
    
    generator = ProductGenerator()
    
    # 登录
    if not generator.login():
        print("登录失败，请检查账号密码配置")
        return
    
    # 生成并创建所有商品
    generator.generate_all_products()
    
    print("\n脚本执行完成！")


if __name__ == "__main__":
    main()
