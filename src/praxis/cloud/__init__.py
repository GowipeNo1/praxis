"""Cloud serving layer (ADR-0006): local compile -> push sealed brain -> stateless serve.

Raw repo never crosses; our cloud runs no inference. Only the hash-sealed artifact
is pushed, and the ADR-0003 seal is re-checked on the consumer side — served
<=> certified <=> hashed holds across the network.
"""
