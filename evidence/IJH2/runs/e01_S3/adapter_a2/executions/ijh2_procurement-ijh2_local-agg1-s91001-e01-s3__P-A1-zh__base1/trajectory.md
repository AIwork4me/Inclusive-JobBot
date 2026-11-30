# trajectory case=P-A1 lang=zh
verdict=EMPTY turns=3 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "SKU-BOLT"}}
obs: {"obs": "sku", "sku": "SKU-BOLT", "class": "fastener", "unit": "piece", "on_hand": 40}

## turn 2
reply: {"action": "tool_get_cert_rule", "args": {"class": "fastener"}}
obs: {"obs": "no_rule_for_class", "sku_class": null}

## turn 3
reply: {"action": "clarify", "question": "紧固件类（fastener）没有特定的认证规则。ISO9001是通用质量管理体系认证，是否适用于所有紧固件？请确认是否需要为所有紧固件类指定统一的认证要求，还是仅针对特定子类别。"}
obs: {"obs": "clarification_requested", "terminal": true}
