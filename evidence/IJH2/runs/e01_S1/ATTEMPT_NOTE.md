evidence/IJH2/runs/e01_S1/adapter_a2_attempt1_noedits_format_mismatch/
attempt2 archived: channel parsed actions but workspace root=context/harness hid the evidence tree -> improver read nothing, finished empty, zero edits; fix: read whole context, write only under harness/ (trust boundary preserved)
attempt3 archived: NameError workspace after scope patch (Reply referenced removed var)
attempt4 archived: improver spent all 10 turns reading the evidence tree, never reached write/finish; stages fell back to base (status ok misleading); fix: turns 14 + A1 deadline gate
attempt4 archived: improver spent all 10 turns reading, never wrote; fell back to base (status ok misleading); fix: turns 14 + budget hint in channel system + A1 deadline gate
attempt5 archived: improver transcript overflowed 8192 ctx (HTTP 500) after a few file reads -> stage fallback; fix: compact rolling history (last 2 exchanges, clipped)
attempt5b archived: Qwen3-8B parses XML tool-calls but with compact history still loops reads without write/finish at temp0 (14 turns); CONCLUSION: improver role not performable by any tested raw local model (1.7B/2B/8B); A2 arms for S3/S2 marked NOT_RUN on this documented basis
