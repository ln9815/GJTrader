# -*- coding: utf-8 -*-
import logging
import os
import time
import re
import json
import pyautogui as pa
from pywinauto.keyboard import send_keys

def input_text(txt):
    txt = txt if isinstance(txt,str) else str(txt)
    send_keys(f'^a{{DELETE}}{txt}')

def input_text_gui(txt):
    if not isinstance(txt,str):
        txt = str(txt)
    time.sleep(0.05)
    pa.hotkey('ctrl', 'a')  # Ctrl+A 全选
    time.sleep(0.5)
    pa.press('delete')      # 删除
    time.sleep(0.05)
    pa.write(txt, interval=0.05)
def parser_banlance_file(file_path):

    # 读取文件内容
    with open(file_path, 'r', encoding='GBK') as file:
        text = file.read()

    # 解析账户信息
    account_info = {}
    account_pattern = r'(\w+):\s*([\d.]+)'
    account_matches = re.findall(account_pattern, text.split('\n')[0])
    for key, value in account_matches:
        account_info[key] = float(value)

    # 解析持仓信息
    positions = []
    lines = text.split('\n')
    header_line = None
    data_lines = []

    for line in lines:
        if re.match(r'^[-]+$', line):
            continue
        if '证券代码' in line and '证券名称' in line:
            header_line = line
        elif re.match(r'^\d{6}', line):
            data_lines.append(line)

    if header_line and data_lines:
        # 使用正则表达式分割表头和数据，处理连续空格
        headers = re.split(r'\s{2,}', header_line.strip())

        for data_line in data_lines:
            data = re.split(r'\s{2,}', data_line.strip())
            
            # 创建持仓字典
            position = {}
            for i, header in enumerate(headers):
                if i < len(data):
                    value = data[i]
                    # 尝试转换为数值类型
                    try:
                        if header not in ('证券代码','股东代码'):
                            if '.' in value:
                                value = float(value)
                            else:
                                value = int(value)
                    except ValueError:
                        pass
                    position[header] = value
            positions.append(position)

        # 构建最终JSON结构
        result = {
            "account_info": translate_chinese_to_english(account_info),
            "positions": translate_chinese_to_english(positions)
        }
    else:
        result = {"error": "未能解析持仓信息"}

    # 转换为JSON格式
    json_output = json.dumps(result, ensure_ascii=False, indent=2)
    return result

def translate_chinese_to_english(data):
    # 定义中英文键映射
    key_mapping = {
        # 账户信息映射
        '余额': 'balance',
        '可用': 'available',
        '可取': 'withdrawable',
        '证券市值': 'market_value',
        '资产总值': 'total_assets',
        '持仓盈亏': 'position_profit_loss',
        
        # 持仓信息映射
        '证券代码': 'stock_code',
        '证券名称': 'stock_name',
        '长简称': 'short_name',
        '证券数量': 'quantity',
        '可卖数量': 'sellable_quantity',
        '今买数量': 'today_buy',
        '今卖数量': 'today_sell',
        '参考成本价': 'cost_price',
        '当前价': 'current_price',
        '最新市值': 'market_value',
        '参考浮动盈亏': 'floating_profit_loss',
        '参考盈亏比例%': 'profit_loss_percentage',
        '仓位(%)': 'position_percentage',
        '证券集中度': 'concentration',
        '股东代码': 'shareholder_code'
    }
    
    # 处理账户信息字典
    if isinstance(data, dict):
        translated = {}
        for key, value in data.items():
            if key in key_mapping:
                translated[key_mapping[key]] = value
        return translated
    
    # 处理持仓信息列表
    elif isinstance(data, list):
        translated_list = []
        for item in data:
            if isinstance(item, dict):
                translated_item = {}
                for key, value in item.items():
                    if key in key_mapping:
                        translated_item[key_mapping[key]] = value
                translated_list.append(translated_item)
        return translated_list
    
    return data

def setup_logging(log_file, level=logging.DEBUG):
    """配置日志记录，同时输出到控制台和文件"""
    log_dir = os.path.join(os.getcwd(), "logs")
    
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, log_file)
    print(f"日志文件路径: {log_file}")
    
    # 创建格式化器
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s [%(filename)s:%(lineno)d] - %(message)s'
    )
    
    # 创建并配置根日志记录器
    logger = logging.getLogger()
    logger.setLevel(level)
    
    # 添加控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 添加文件处理器
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)




if __name__ == '__main__':
    fn = 'C:\\Mac\\Home\\Documents\\20250824_资金股份查询.txt'
    print(parser_banlance_file(fn))