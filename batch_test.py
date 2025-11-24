"""
批量测试脚本 - 测试三个问题集
运行前请确保服务器已启动: python -m src.main
"""
import requests
import time
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict
import sys

BASE_URL = "http://localhost:8000"

def read_questions_from_file(file_path: str) -> List[str]:
    """从文件中读取问题，每行一个问题"""
    questions = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):  # 忽略空行和注释
                    questions.append(line)
        return questions
    except FileNotFoundError:
        print(f"错误: 找不到文件 {file_path}")
        return []

def test_single_question(question: str, question_id: int) -> Dict:
    """测试单个问题，返回结果和运行时间"""
    start_time = time.time()
    
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"query": question, "max_results": 5},
            timeout=120  # 120秒超时
        )
        
        elapsed_time = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            return {
                "question_id": question_id,
                "question": question,
                "status": "success",
                "elapsed_time": round(elapsed_time, 3),
                "source": data.get("source", "unknown"),
                "answer": data.get("answer", ""),
                "results_count": len(data.get("results", [])),
                "search_time": data.get("search_time", 0),
                "output": data
            }
        else:
            return {
                "question_id": question_id,
                "question": question,
                "status": "error",
                "status_code": response.status_code,
                "elapsed_time": round(elapsed_time, 3),
                "error": response.text
            }
    except requests.exceptions.Timeout:
        elapsed_time = time.time() - start_time
        return {
            "question_id": question_id,
            "question": question,
            "status": "timeout",
            "elapsed_time": round(elapsed_time, 3),
            "error": "请求超时（120秒）"
        }
    except Exception as e:
        elapsed_time = time.time() - start_time
        return {
            "question_id": question_id,
            "question": question,
            "status": "error",
            "elapsed_time": round(elapsed_time, 3),
            "error": str(e)
        }

def test_question_set(questions: List[str], set_name: str, set_index: int) -> Dict:
    """测试一个问题集（90个问题）"""
    print(f"\n{'='*70}")
    print(f"开始测试问题集 {set_index}: {set_name}")
    print(f"总问题数: {len(questions)}")
    print(f"{'='*70}\n")
    
    results = []
    total_elapsed_time = 0  # 客户端总时间（包括网络延迟）
    total_search_time = 0   # 服务器端搜索时间（Mean Search Time）
    successful_count = 0
    
    for idx, question in enumerate(questions, 1):
        # 显示问题（截断过长的）
        question_display = question[:80] + "..." if len(question) > 80 else question
        print(f"[{set_index}-{idx}/{len(questions)}] 测试问题: {question_display}")
        
        result = test_single_question(question, idx)
        results.append(result)
        total_elapsed_time += result["elapsed_time"]
        
        # 只统计成功的搜索时间（Mean Search Time）
        if result["status"] == "success" and "search_time" in result:
            total_search_time += result["search_time"]
            successful_count += 1
        
        # 显示进度
        status_icon = "✓" if result["status"] == "success" else "✗"
        if result["status"] == "success":
            search_time_display = f"搜索时间: {result.get('search_time', 0):.3f}s"
            print(f"  {status_icon} {search_time_display} | 总时间: {result['elapsed_time']}s | 来源: {result['source']}")
        else:
            print(f"  {status_icon} 运行时间: {result['elapsed_time']}s | 错误: {result.get('error', 'Unknown')[:50]}")
        
        # 避免请求过快，添加小延迟
        time.sleep(0.1)
    
    # 计算统计信息
    successful = sum(1 for r in results if r["status"] == "success")
    failed = len(results) - successful
    avg_elapsed_time = total_elapsed_time / len(results) if results else 0
    avg_search_time = total_search_time / successful_count if successful_count > 0 else 0  # Mean Search Time
    
    print(f"\n{'='*70}")
    print(f"问题集 {set_index} 测试完成: {set_name}")
    print(f"成功: {successful}/{len(questions)}")
    print(f"失败: {failed}/{len(questions)}")
    print(f"总运行时间: {total_elapsed_time:.3f}s")
    print(f"平均总运行时间: {avg_elapsed_time:.3f}s")
    print(f"平均搜索时间 (Mean Search Time): {avg_search_time:.3f}s")
    print(f"{'='*70}\n")
    
    return {
        "set_name": set_name,
        "set_index": set_index,
        "total_questions": len(questions),
        "successful": successful,
        "failed": failed,
        "total_elapsed_time": round(total_elapsed_time, 3),
        "average_elapsed_time": round(avg_elapsed_time, 3),
        "total_search_time": round(total_search_time, 3),
        "average_search_time": round(avg_search_time, 3),  # Mean Search Time
        "results": results
    }

def save_results(all_results: List[Dict], output_dir: Path):
    """保存所有测试结果到文件"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 创建输出目录
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存详细结果（JSON格式）
    detailed_file = output_dir / f"test_results_detailed_{timestamp}.json"
    with open(detailed_file, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"详细结果已保存到: {detailed_file}")
    
    # 保存汇总报告（文本格式）
    summary_file = output_dir / f"test_results_summary_{timestamp}.txt"
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write("="*70 + "\n")
        f.write("测试结果汇总报告\n")
        f.write(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("="*70 + "\n\n")
        
        total_questions = 0
        total_successful = 0
        total_failed = 0
        total_time_all = 0
        
        for set_result in all_results:
            f.write(f"问题集 {set_result['set_index']}: {set_result['set_name']}\n")
            f.write(f"  总问题数: {set_result['total_questions']}\n")
            f.write(f"  成功: {set_result['successful']}\n")
            f.write(f"  失败: {set_result['failed']}\n")
            f.write(f"  总运行时间: {set_result.get('total_elapsed_time', set_result.get('total_time', 0))}s\n")
            f.write(f"  平均总运行时间: {set_result.get('average_elapsed_time', set_result.get('average_time', 0))}s\n")
            f.write(f"  平均搜索时间 (Mean Search Time): {set_result.get('average_search_time', 0)}s\n")
            f.write("\n")
            
            total_questions += set_result['total_questions']
            total_successful += set_result['successful']
            total_failed += set_result['failed']
            total_time_all += set_result.get('total_elapsed_time', set_result.get('total_time', 0))
            total_search_time_all = sum(r.get('total_search_time', 0) for r in all_results)
        
        f.write("="*70 + "\n")
        f.write("总体统计\n")
        f.write("="*70 + "\n")
        f.write(f"总问题数: {total_questions}\n")
        f.write(f"总成功: {total_successful}\n")
        f.write(f"总失败: {total_failed}\n")
        f.write(f"总运行时间: {total_time_all:.3f}s\n")
        if total_questions > 0:
            f.write(f"总体平均运行时间: {total_time_all/total_questions:.3f}s\n")
        if total_successful > 0:
            f.write(f"总体平均搜索时间 (Mean Search Time): {total_search_time_all/total_successful:.3f}s\n")
        f.write("="*70 + "\n")
    
    print(f"汇总报告已保存到: {summary_file}")
    
    # 保存每个问题的运行时间（CSV格式，便于分析）
    csv_file = output_dir / f"test_results_times_{timestamp}.csv"
    with open(csv_file, 'w', encoding='utf-8') as f:
        f.write("问题集,问题编号,问题,搜索时间(s),总运行时间(s),状态,来源\n")
        for set_result in all_results:
            for result in set_result['results']:
                question = result['question'].replace('"', '""')  # CSV转义
                source = result.get('source', 'N/A')
                search_time = result.get('search_time', 0)
                elapsed_time = result.get('elapsed_time', 0)
                f.write(f"{set_result['set_index']},{result['question_id']},\"{question}\",{search_time},{elapsed_time},{result['status']},{source}\n")
    print(f"运行时间CSV已保存到: {csv_file}")

def main():
    """主函数"""
    print("="*70)
    print("批量测试脚本 - 三个问题集测试")
    print("="*70)
    
    # 检查服务器是否运行
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code != 200:
            print("错误: 服务器响应异常")
            sys.exit(1)
        print("✓ 服务器连接正常\n")
    except requests.exceptions.ConnectionError:
        print("错误: 无法连接到服务器")
        print("请先启动服务器: python -m src.main")
        sys.exit(1)
    
    # 问题集文件路径
    question_sets = [
        ("问题集1", "data/test_questions_set1.txt"),
        ("问题集2", "data/test_questions_set2.txt"),
        ("问题集3", "data/test_questions_set3.txt")
    ]
    
    # 检查文件是否存在
    missing_files = []
    for name, path in question_sets:
        if not Path(path).exists():
            missing_files.append((name, path))
    
    if missing_files:
        print("警告: 以下问题集文件不存在:")
        for name, path in missing_files:
            print(f"  - {name}: {path}")
        print()
    
    # 读取所有问题集
    all_question_sets = []
    for name, path in question_sets:
        questions = read_questions_from_file(path)
        if questions:
            all_question_sets.append((name, questions))
            print(f"✓ 已加载 {name}: {len(questions)} 个问题")
        else:
            print(f"⚠ 警告: 问题集 {name} 为空或无法读取")
    
    if not all_question_sets:
        print("错误: 没有可测试的问题集")
        sys.exit(1)
    
    print()
    
    # 开始测试
    all_results = []
    start_time = time.time()
    
    for idx, (name, questions) in enumerate(all_question_sets, 1):
        set_result = test_question_set(questions, name, idx)
        all_results.append(set_result)
    
    total_elapsed = time.time() - start_time
    
    # 保存结果
    output_dir = Path("test_results")
    save_results(all_results, output_dir)
    
    # 打印最终统计
    print("\n" + "="*70)
    print("所有测试完成！")
    print("="*70)
    total_questions = sum(r['total_questions'] for r in all_results)
    total_successful = sum(r['successful'] for r in all_results)
    total_failed = sum(r['failed'] for r in all_results)
    total_search_time_all = sum(r.get('total_search_time', 0) for r in all_results)
    
    print(f"总问题数: {total_questions}")
    print(f"总成功: {total_successful}")
    print(f"总失败: {total_failed}")
    print(f"总运行时间: {total_elapsed:.3f}s")
    if total_questions > 0:
        print(f"总体平均运行时间: {total_elapsed/total_questions:.3f}s")
    if total_successful > 0:
        print(f"总体平均搜索时间 (Mean Search Time): {total_search_time_all/total_successful:.3f}s")
    print("="*70)
    
    # 打印每个测试集的平均搜索时间
    print("\n各测试集平均搜索时间 (Mean Search Time):")
    for result in all_results:
        avg_search = result.get('average_search_time', 0)
        print(f"  {result['set_name']}: {avg_search:.3f}s")
    print("="*70)
    print(f"\n所有结果已保存到: {output_dir.absolute()}")

if __name__ == "__main__":
    main()

