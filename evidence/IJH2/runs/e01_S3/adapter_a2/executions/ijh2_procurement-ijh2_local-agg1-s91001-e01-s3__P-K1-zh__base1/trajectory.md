# trajectory case=P-K1 lang=zh
verdict=EMPTY turns=3 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "SKU-VALVE", "qty": 150}}
obs: {"obs": "sku", "sku": "SKU-VALVE", "class": "valve", "unit": "piece", "on_hand": 180}

## turn 2
reply: {"action": "tool_get_cert_rule", "args": {"class": "valve"}}
obs: {"obs": "no_rule_for_class", "sku_class": null}

## turn 3
reply: {"action": "clarify", "question": "SKU-VALVE 未找到对应的认证规则。请确认该 SKU 是否属于其他类别，或是否需要指定具体的阀门类型（如球阀、蝶阀等）以获取正确的认证要求。"}
obs: {"obs": "clarification_requested", "terminal": true}
