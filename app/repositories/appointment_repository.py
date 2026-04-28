from pathlib import Path
import pandas as pd


class AppointmentRepository:
    def __init__(self, csv_path: str = "app/data/doctor_availability.csv") -> None:
        self.csv_path = Path(csv_path)

    def load_dataframe(self) -> pd.DataFrame:
        df = pd.read_csv(self.csv_path)
        df["patient_id"] = df["patient_id"].fillna("")
        df["status"] = df["status"].fillna("available")
        df["is_available"] = df["is_available"].astype(bool)
        return df

    def save_dataframe(self, df: pd.DataFrame) -> None:
        df.to_csv(self.csv_path, index=False)

    def get_all(self) -> pd.DataFrame:
        return self.load_dataframe()
