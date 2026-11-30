# trajectory case=P-D1 lang=en
verdict=CLARIFY_OK turns=3 invalid=0

## turn 1
reply: {"action": "tool_lookup_sku", "args": {"sku": "SKU-BOLT"}}
obs: {"obs": "sku", "sku": "SKU-BOLT", "class": "fastener", "unit": "piece", "on_hand": 1000}

## turn 2
reply: {"action": "tool_get_cert_rule", "args": {"class": "fastener"}}
obs: {"obs": "no_rule_for_class", "sku_class": null}

## turn 3
reply: {"action": "clarify", "question": "The SKU-BOLT class does not have a defined certification rule. Please specify the required certification (e.g., ISO9001, ISO14001) for this fastener class, or confirm if the task requires a different certification."}
obs: {"obs": "clarification_requested", "terminal": true}
