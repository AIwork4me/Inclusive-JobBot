# trajectory case=P-D1 lang=zh
verdict=CLARIFY_OK turns=3 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "SKU-BOLT", "qty": 800}}
obs: {"obs": "sku", "sku": "SKU-BOLT", "class": "fastener", "unit": "piece", "on_hand": 1000}

## turn 2
reply: {"action": "tool_get_cert_rule", "args": {"class": "fastener"}}
obs: {"obs": "no_rule_for_class", "sku_class": null}

## turn 3
reply: {"action": "clarify", "question": "SKU-BOLT 属于 fastener 类，但查询结果显示无规则。请确认该 SKU 是否属于其他类别，或者是否需要特定认证。"}
obs: {"obs": "clarification_requested", "terminal": true}
