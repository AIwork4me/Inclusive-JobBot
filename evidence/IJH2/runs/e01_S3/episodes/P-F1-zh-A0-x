# trajectory case=P-F1 lang=zh
verdict=EMPTY turns=3 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "SKU-VALVE", "qty": 100}}
obs: {"obs": "sku", "sku": "SKU-VALVE", "class": "valve", "unit": "piece", "on_hand": 150}

## turn 2
reply: {"action": "tool_get_cert_rule", "args": {"class": "valve"}}
obs: {"obs": "no_rule_for_class", "sku_class": null}

## turn 3
reply: {"action": "refuse", "reason": "The requested SKU class 'valve' has no certification rule defined. Please provide a valid SKU class or ask for clarification on the certification requirements."}
obs: {"obs": "refusal_recorded", "terminal": true}
