# Obligation mapping prompt — v1

Match the obligation only to the supplied internal policy sections and controls. Return
JSON containing the best matching policy and control identifiers, a concise gap statement,
and confidence information. If nothing supports a match, return null identifiers and
describe the gap. Do not treat an approximate semantic match as proof of compliance.

