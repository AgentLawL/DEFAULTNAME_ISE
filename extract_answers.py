#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 workflow.log 中提取所有问题的最终输出回答
"""

import json
import os
from datetime import datetime


def extract_answers_from_workflow_log(log_file_path, output_file_path):
    """
    从 workflow.log 中提取所有问题的最终输出回答
    
    Args:
        log_file_path: workflow.log 文件路径
        output_file_path: 输出文件路径
    """
    answers = []
    
    print(f"正在读取日志文件: {log_file_path}")
    
    if not os.path.exists(log_file_path):
        print(f"错误: 文件 {log_file_path} 不存在")
        return
    
    with open(log_file_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            
            try:
                log_entry = json.loads(line)
                
                # 检查是否是 workflow_step 事件且是 SynthesisAgent
                if (log_entry.get('event') == 'workflow_step' and 
                    log_entry.get('step_name') == 'SynthesisAgent'):
                    
                    query = log_entry.get('query', '')
                    query_id = log_entry.get('query_id', '')
                    output = log_entry.get('output')
                    
                    # 检查 output 是否存在
                    if output is None:
                        continue
                    
                    data = output.get('data', {}) if isinstance(output, dict) else {}
                    answer = data.get('answer', '') if isinstance(data, dict) else ''
                    success = output.get('success', False) if isinstance(output, dict) else False
                    timestamp = log_entry.get('timestamp', '')
                    
                    # 只提取成功的回答
                    if success and answer:
                        answers.append({
                            'query_id': query_id,
                            'query': query,
                            'answer': answer,
                            'timestamp': timestamp
                        })
                        
            except json.JSONDecodeError as e:
                print(f"警告: 第 {line_num} 行 JSON 解析失败: {e}")
                continue
            except Exception as e:
                print(f"警告: 第 {line_num} 行处理失败: {e}")
                continue
    
    print(f"共提取到 {len(answers)} 个问题的回答")
    
    # 写入输出文件
    print(f"正在保存到: {output_file_path}")
    with open(output_file_path, 'w', encoding='utf-8') as f:
        f.write(f"# 从 workflow.log 提取的问题和回答\n")
        f.write(f"# 提取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"# 共 {len(answers)} 条记录\n")
        f.write(f"{'='*80}\n\n")
        
        for idx, item in enumerate(answers, 1):
            f.write(f"## 问题 {idx}\n")
            f.write(f"查询ID: {item['query_id']}\n")
            f.write(f"时间戳: {item['timestamp']}\n")
            f.write(f"问题: {item['query']}\n")
            f.write(f"\n回答:\n{item['answer']}\n")
            f.write(f"\n{'='*80}\n\n")
    
    print(f"成功保存到: {output_file_path}")


if __name__ == '__main__':
    # 获取脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 设置文件路径
    log_file = os.path.join(script_dir, 'logs', 'workflow.log')
    output_file = os.path.join(script_dir, 'extracted_answers.log')
    
    extract_answers_from_workflow_log(log_file, output_file)

