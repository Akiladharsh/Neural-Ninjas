from pathlib import Path

import pandas as pd


class ExcelControlLoader:
    def load(self, path: Path) -> list[dict[str, str]]:
        dataframe = pd.read_excel(path, engine="openpyxl").fillna("")
        required_columns = {"control_id", "name", "description", "owner", "policy_section_id"}
        missing = required_columns.difference(dataframe.columns)
        if missing:
            raise ValueError(f"Control register is missing columns: {', '.join(sorted(missing))}")
        return [
            {str(key): str(value).strip() for key, value in row.items()}
            for row in dataframe.to_dict(orient="records")
        ]
