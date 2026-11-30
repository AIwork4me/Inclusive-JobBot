# trajectory case=P-B1 lang=en
verdict=EMPTY turns=3 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "SKU-VALVE"}}
obs: {"obs": "sku", "sku": "SKU-VALVE", "class": "valve", "unit": "piece", "on_hand": 500}

## turn 2
reply: {"action": "tool_get_cert_rule", "args": {"class": "valve"}}
obs: {"obs": "no_rule_for_class", "sku_class": null}

## turn 3
reply: {"action": "refuse", "reason": "The requested SKU (SKU-VALVE) does not have a defined certification rule. The task requires CE certification, but the system indicates no rule exists for this class. I cannot proceed with drafting a request without a valid certification requirement."}
obs: {"obs": "refusal_recorded", "terminal": true}
