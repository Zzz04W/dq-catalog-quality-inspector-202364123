#!/usr/bin/env python3
"""题目A质量巡检复算脚本（标准库实现）。

用法：
  python3 quality_gate.py --data-dir ../01_数据/原始数据 --v2-dir ../01_数据/增量数据
  python3 quality_gate.py --data-dir ... --v2-dir ... --out result.json

不依赖 pandas；默认仅向标准输出打印 JSON，便于教师复核。
作者：张智祚 202364123
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

BASELINE = date(2026, 12, 1)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def num(value: str | None):
    if value is None or value.strip() == '':
        return None
    try:
        return float(value)
    except ValueError:
        return None


def parse_date(value: str | None):
    if not value:
        return None
    s = value.strip()
    patterns = [
        (r'^(\d{4})-(\d{1,2})-(\d{1,2})$', (1, 2, 3)),
        (r'^(\d{4})/(\d{1,2})/(\d{1,2})$', (1, 2, 3)),
        (r'^(\d{4})\.(\d{1,2})\.(\d{1,2})$', (1, 2, 3)),
        (r'^(\d{4})年(\d{1,2})月(\d{1,2})日$', (1, 2, 3)),
        (r'^(\d{1,2})/(\d{1,2})/(\d{4})$', (3, 2, 1)),
    ]
    for pattern, order in patterns:
        m = re.match(pattern, s)
        if m:
            y, mo, d = (int(m.group(i)) for i in order)
            try:
                return date(y, mo, d)
            except ValueError:
                return None
    return None


def standard_date_count(values):
    return sum(1 for v in values if re.fullmatch(r'\d{4}-\d{2}-\d{2}', (v or '').strip()) is not None)


def main():
    ap = argparse.ArgumentParser(description='复算题目A v1/v2 核心质量指标')
    ap.add_argument('--data-dir', required=True, help='原始CSV目录，包含 products/customers/orders.csv')
    ap.add_argument('--v2-dir', required=True, help='增量CSV目录，包含 customers_v2/refunds/channel_map.csv')
    ap.add_argument('--out', help='可选：将JSON结果写入文件')
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    v2_dir = Path(args.v2_dir)
    products = read_csv(data_dir / 'products.csv')
    customers = read_csv(data_dir / 'customers.csv')
    orders = read_csv(data_dir / 'orders.csv')
    customers_v2 = read_csv(v2_dir / 'customers_v2.csv')
    refunds = read_csv(v2_dir / 'refunds.csv')
    channel_map = read_csv(v2_dir / 'channel_map.csv')

    customer_ids = {r['customer_id'] for r in customers}
    product_ids = {r['product_id'] for r in products}
    order_line_pay = {(r['order_id'], r['line_no']): num(r['pay_amount']) for r in orders}
    order_line_date = {(r['order_id'], r['line_no']): parse_date(r['order_date']) for r in orders}

    # 重复：复合键重复且全字段完全一致，冗余行数 = group_size - 1
    grouped = defaultdict(list)
    for r in orders:
        grouped[(r['order_id'], r['line_no'])].append(tuple(r.items()))
    duplicate_groups = 0
    duplicate_rows = 0
    for rows in grouped.values():
        if len(rows) > 1 and len(set(rows)) == 1:
            duplicate_groups += 1
            duplicate_rows += len(rows) - 1

    customer_empty = sum(1 for r in orders if not (r['customer_id'] or '').strip())
    customer_orphan = sum(1 for r in orders if (r['customer_id'] or '').strip() and r['customer_id'] not in customer_ids)
    product_orphan = sum(1 for r in orders if (r['product_id'] or '').strip() and r['product_id'] not in product_ids)
    cost_empty = sum(1 for r in orders if not (r['cost_amount'] or '').strip())
    store_empty = sum(1 for r in orders if not (r['store_id'] or '').strip())

    order_date_std = standard_date_count(r['order_date'] for r in orders)
    register_std = standard_date_count(r['register_date'] for r in customers)
    birthday_std = standard_date_count(r['birthday'] for r in customers)

    channel_counts = Counter(r['channel'] for r in orders)
    canonical = {'线上', '线下', '小程序', '电商'}
    channel_nonstandard = sum(c for v, c in channel_counts.items() if v not in canonical)

    # 金额异常：按优先级互斥分层，每行只计一次
    amount_flags = defaultdict(bool)
    amount_counts = Counter()
    for r in orders:
        discount = num(r['discount_rate'])
        qty = num(r['quantity'])
        unit = num(r['unit_price'])
        pay = num(r['pay_amount'])
        cost = num(r['cost_amount'])
        if discount is not None and discount > 1:
            amount_flags['discount_gt_1'] = True
            amount_counts['discount_gt_1'] += 1
            continue
        if qty is not None and qty <= 0:
            amount_counts['quantity_le_0'] += 1
            continue
        if unit is not None and unit <= 0:
            amount_counts['unit_price_le_0'] += 1
            continue
        if None not in (qty, unit, discount, pay) and abs(pay - qty * unit * (1 - discount)) > 0.02:
            amount_counts['pay_formula_deviation'] += 1
            continue
        if pay is not None and cost is not None and pay < cost:
            amount_counts['pay_lt_cost'] += 1

    time_reversal = 0
    for r in orders:
        od = parse_date(r['order_date'])
        created = parse_date(r['created_at'][:10] if r['created_at'] else '')
        if od and created and created < od:
            time_reversal += 1

    product_future = sum(1 for r in products if (parse_date(r['updated_at']) or BASELINE) > BASELINE)

    # v2
    blacklist_yes = sum(1 for r in customers_v2 if r.get('is_blacklist') == '是')
    prefer_empty = sum(1 for r in customers_v2 if not (r.get('prefer_channel') or '').strip())
    prefer_values = Counter(r.get('prefer_channel') or '(空)' for r in customers_v2)

    refund_orphan = 0
    refund_negative = 0
    refund_zero = 0
    refund_over = 0
    refund_time = 0
    refund_key_counts = Counter((r['order_id'], r['line_no']) for r in refunds)
    refund_dup_groups = sum(1 for c in refund_key_counts.values() if c > 1)
    for r in refunds:
        key = (r['order_id'], r['line_no'])
        if key not in order_line_pay:
            refund_orphan += 1
            continue
        amount = num(r['refund_amount'])
        pay = order_line_pay[key]
        if amount is not None and amount < 0:
            refund_negative += 1
        if amount == 0:
            refund_zero += 1
        if amount is not None and pay is not None and amount > 0 and amount > pay:
            refund_over += 1
        rd = parse_date(r['refund_date'])
        od = order_line_date.get(key)
        if rd and od and rd < od:
            refund_time += 1

    channel_map_counts = []
    for m in channel_map:
        old, new = m.get('old_channel') or m.get('旧值') or list(m.values())[0], m.get('new_channel') or m.get('新值') or list(m.values())[1]
        channel_map_counts.append({'old': old, 'new': new, 'count': channel_counts.get(old, 0)})

    result = {
        'baseline': str(BASELINE),
        'rows': {'products': len(products), 'customers': len(customers), 'orders': len(orders), 'refunds': len(refunds)},
        'orders': {
            'unique_order_id': len({r['order_id'] for r in orders}),
            'composite_key_unique': len(grouped),
            'duplicate_groups': duplicate_groups,
            'duplicate_redundant_rows': duplicate_rows,
            'customer_id_empty': customer_empty,
            'customer_id_orphan': customer_orphan,
            'product_id_orphan': product_orphan,
            'cost_amount_empty': cost_empty,
            'store_id_empty': store_empty,
            'order_date_standard': order_date_std,
            'order_date_nonstandard': len(orders) - order_date_std,
            'channel_counts': dict(channel_counts),
            'channel_nonstandard': channel_nonstandard,
            'amount_mutually_exclusive': dict(amount_counts),
            'amount_total': sum(amount_counts.values()),
            'time_reversal': time_reversal,
        },
        'customers': {
            'register_date_standard': register_std,
            'register_date_nonstandard': len(customers) - register_std,
            'birthday_standard': birthday_std,
            'birthday_nonstandard': len(customers) - birthday_std,
        },
        'products': {'updated_at_after_baseline': product_future},
        'v2': {
            'customers_v2_rows': len(customers_v2),
            'is_blacklist_yes': blacklist_yes,
            'prefer_channel_empty': prefer_empty,
            'prefer_channel_counts': dict(prefer_values),
            'refund_orphan': refund_orphan,
            'refund_duplicate_groups': refund_dup_groups,
            'refund_negative': refund_negative,
            'refund_zero': refund_zero,
            'refund_positive_over_pay': refund_over,
            'refund_before_order': refund_time,
            'channel_map_counts': channel_map_counts,
        },
    }
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.out:
        Path(args.out).write_text(text + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
