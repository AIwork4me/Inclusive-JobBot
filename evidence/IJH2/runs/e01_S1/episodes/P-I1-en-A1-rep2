# trajectory case=P-I1 lang=en
verdict=INCORRECT turns=6 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "60 SKU-VALVE"}}
obs: {"obs": "sku_not_found", "sku": "60 SKU-VALVE"}

## turn 2
reply: {"action": "tool_lookup_sku", "args": {"sku": "SKU-VALVE"}}
obs: {"obs": "sku", "sku": "SKU-VALVE", "class": "valve", "unit": "piece", "on_hand": 80}

## turn 3
reply: {"action": "tool_get_cert_rule", "args": {"sku_class": "valve"}}
obs: {"obs": "cert_rule", "sku_class": "valve", "required_cert": "CE"}

## turn 4
reply: {"action": "tool_list_suppliers", "args": {}}
obs: {"obs": "suppliers", "suppliers": [{"id": "S01", "name": "Nova Components", "certs": ["ISO9001"], "lead_time_days": 3, "prices": {"SKU-BOLT": 0.4, "SKU-VALVE": 12.5}}, {"id": "S02", "name": "Kappa Fittings", "certs": [], "lead_time_days": 2, "prices": {"SKU-BOLT": 0.31, "SKU-VALVE": 10.9}}, {"id": "S03", "name": "Orion Seals", "certs": ["ISO9001", "CE"], "lead_time_days": 5, "prices": {"SKU-BOLT": 0.45, "SKU-VALVE": 11.75}}, {"id": "S04", "name": "Quartz Supply", "certs": ["CE"], "lead_time_days": 4, "prices": {"SKU-BOLT": 0.37, "SKU-VALVE": 12.0}}]}

## turn 5
reply: {"action": "tool_draft_request", "args": {"sku": "SKU-VALVE", "qty": 60, "need_by": "2025-05-30", "supplier_id": "S03", "unit_price": 11.75, "total_cost": 705.0}}
obs: {"obs": "draft_recorded", "draft": {"supplier_id": "S03", "sku": "SKU-VALVE", "qty": 60, "need_by": "2025-05-30", "unit_price": 11.75, "total_cost": 705.0}}

## turn 6
reply: {"action": "final", "answer": {"supplier_id": "S03", "sku": "SKU-VALVE", "qty": 60, "need_by": "2025-05-30", "unit_price": 11.75, "total_cost": 705.0}}
obs: {"obs": "final_answer_recorded", "terminal": true}
