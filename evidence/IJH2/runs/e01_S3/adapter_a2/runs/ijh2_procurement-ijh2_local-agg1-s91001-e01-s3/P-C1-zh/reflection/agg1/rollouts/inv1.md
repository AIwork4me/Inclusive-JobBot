# trajectory case=P-C1 lang=zh
verdict=EMPTY turns=3 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "SKU-BOLT"}}
obs: {"obs": "sku", "sku": "SKU-BOLT", "class": "fastener", "unit": "piece", "on_hand": 350}

## turn 2
reply: {"action": "tool_get_cert_rule", "args": {"class": "fastener"}}
obs: {"obs": "no_rule_for_class", "sku_class": null}

## turn 3
reply: {"action": "clarify", "question": "SKU-BOLT 属于 fastener 类，但无对应认证规则。请确认是否需为 fastener 类指定特定认证（如 ISO9001），或是否允许使用其他认证替代？"}
obs: {"obs": "clarification_requested", "terminal": true}
