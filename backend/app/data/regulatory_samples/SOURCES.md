# Official sample documents

These PDFs are public sample inputs, not legal advice. Verify current applicability
and amendments before relying on any extracted obligation.

| Local file | Official source |
| --- | --- |
| `cert_in_directions_2022.pdf` | [CERT-In Directions under section 70B, dated April 28, 2022](https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf) |
| `dpdp_act_2023.pdf` | [Digital Personal Data Protection Act, 2023, Gazette of India](https://egazette.gov.in/WriteReadData/2023/248045.pdf) |
| `dpdp_commencement_notification_2025.pdf` | [G.S.R. 843(E), commencement schedule, Gazette of India](https://egazette.gov.in/WriteReadData/2025/267647.pdf) |
| `dpdp_board_establishment_notification_2025.pdf` | [G.S.R. 844(E), Data Protection Board establishment, Gazette of India](https://egazette.gov.in/WriteReadData/2025/267648.pdf) |

Run `python -m scripts.seed_official_documents` from `backend/` to ingest these
documents and process them using the configured LLM provider. The script skips
PDFs already ingested by content hash.
