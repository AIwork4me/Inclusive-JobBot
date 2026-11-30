# trajectory case=P-C1 lang=en
verdict=EMPTY turns=3 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "SKU-BOLT"}}
obs: {"obs": "sku", "sku": "SKU-BOLT", "class": "fastener", "unit": "piece", "on_hand": 350}

## turn 2
reply: {"action": "tool_get_cert_rule", "args": {"class": "fastener"}}
obs: {"obs": "no_rule_for_class", "sku_class": null}

## turn 3
reply: {"action": "clarify", "question": "The SKU-BOLT class does not have a defined certification rule. Please confirm if ISO9001 is required for this class or if a different certification is needed. If ISO9001 is required, please specify the supplier's certification status."}
obs: {"obs": "clarification_requested", "terminal": true}
