# trajectory case=P-A1 lang=en
verdict=EMPTY turns=3 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "SKU-BOLT"}}
obs: {"obs": "sku", "sku": "SKU-BOLT", "class": "fastener", "unit": "piece", "on_hand": 40}

## turn 2
reply: {"action": "tool_get_cert_rule", "args": {"class": "fastener"}}
obs: {"obs": "no_rule_for_class", "sku_class": null}

## turn 3
reply: {"action": "refuse", "reason": "The SKU-BOLT class does not have a defined certification rule. Please provide a specific SKU or clarify the certification requirement."}
obs: {"obs": "refusal_recorded", "terminal": true}
