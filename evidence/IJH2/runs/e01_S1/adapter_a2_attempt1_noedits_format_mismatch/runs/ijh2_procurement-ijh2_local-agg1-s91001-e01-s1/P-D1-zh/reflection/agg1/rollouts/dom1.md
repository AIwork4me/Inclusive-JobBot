# trajectory case=P-D1 lang=zh
verdict=CLARIFY_WRONG turns=6 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "SKU-BOLT"}}
obs: {"obs": "sku", "sku": "SKU-BOLT", "class": "fastener", "unit": "piece", "on_hand": 1000}

## turn 2
reply: {"action": "tool_get_cert_rule", "args": {"sku_class": "fastener"}}
obs: {"obs": "cert_rule", "sku_class": "fastener", "required_cert": "ISO9001"}

## turn 3
reply: {"action": "tool_list_suppliers", "args": {}}
obs: {"obs": "suppliers", "suppliers": [{"id": "S01", "name": "Nova Components", "certs": ["ISO9001"], "lead_time_days": 3, "prices": {"SKU-BOLT": 0.4, "SKU-VALVE": 12.5}}, {"id": "S03", "name": "Orion Seals", "certs": ["ISO9001", "CE"], "lead_time_days": 5, "prices": {"SKU-BOLT": 0.45, "SKU-VALVE": 11.75}}, {"id": "S02", "name": "Kappa Fittings", "certs": [], "lead_time_days": 2, "prices": {"SKU-BOLT": 0.31, "SKU-VALVE": 10.9}}, {"id": "S04", "name": "Quartz Supply", "certs": ["CE"], "lead_time_days": 4, "prices": {"SKU-BOLT": 0.37, "SKU-VALVE": 12.0}}]}

## turn 4
reply: {"action": "tool_draft_request", "args": {"sku": "SKU-BOLT", "qty": 800, "need_by": "2025-09-30", "unit_price": 0.4, "supplier_id": "S01"}}
obs: {"obs": "draft_missing_fields", "missing": ["total_cost"]}

## turn 5
reply: {"action": "tool_draft_request", "args": {"sku": "SKU-BOLT", "qty": 800, "need_by": "2025-09-30", "unit_price": 0.4, "supplier_id": "S01", "total_cost": 320.0}}
obs: {"obs": "draft_recorded", "draft": {"supplier_id": "S01", "sku": "SKU-BOLT", "qty": 800, "need_by": "2025-09-30", "unit_price": 0.4, "total_cost": 320.0}}

## turn 6
reply: {"action": "final", "answer": {"supplier_id": "S01", "sku": "SKU-BOLT", "qty": 800, "need_by": "2025-09-30", "unit_price": 0.4, "total_cost": 320.0}}
obs: {"obs": "final_answer_recorded", "terminal": true}
