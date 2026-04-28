from app.repositories.appointment_repository import AppointmentRepository


class AppointmentService:
    def __init__(self, repository: AppointmentRepository | None = None) -> None:
        self.repository = repository or AppointmentRepository()

    def list_all_doctors(self) -> list[dict]:
        df = self.repository.get_all()
        doctors = (
            df[["doctor_id", "doctor_name", "specialization"]]
            .drop_duplicates()
            .sort_values(by=["specialization", "doctor_name"])
        )
        return doctors.to_dict(orient="records")

    def list_doctors_by_specialization(self, specialization: str) -> list[dict]:
        df = self.repository.get_all()
        filtered = df[
            df["specialization"].str.lower() == specialization.strip().lower()
        ][["doctor_id", "doctor_name", "specialization"]].drop_duplicates()

        return filtered.sort_values(by=["doctor_name"]).to_dict(orient="records")

    def view_patient_appointments(self, patient_id: str) -> list[dict]:
        df = self.repository.get_all()
        patient_rows = df[
            (df["patient_id"] == patient_id) & (df["status"] == "booked")
        ].sort_values(by=["date", "time"])

        return patient_rows.to_dict(orient="records")

    def check_slot_availability(self, doctor_id: str, date: str, time: str) -> dict:
        df = self.repository.get_all()
        match = df[
            (df["doctor_id"] == doctor_id) & (df["date"] == date) & (df["time"] == time)
        ]

        if match.empty:
            return {
                "available": False,
                "message": "No such slot exists for this doctor.",
            }

        row = match.iloc[0]
        return {
            "available": bool(row["is_available"]),
            "message": (
                "Slot is available."
                if bool(row["is_available"])
                else "Slot is not available."
            ),
            "slot": row.to_dict(),
        }

    def book_appointment(
        self, patient_id: str, doctor_id: str, date: str, time: str
    ) -> dict:
        df = self.repository.get_all()

        mask = (
            (df["doctor_id"] == doctor_id)
            & (df["date"] == date)
            & (df["time"] == time)
            & (df["is_available"] == True)
        )

        if not mask.any():
            return {"success": False, "message": "Selected slot is not available."}

        df.loc[mask, "patient_id"] = patient_id
        df.loc[mask, "status"] = "booked"
        df.loc[mask, "is_available"] = False

        booked_row = df.loc[mask].iloc[0].to_dict()
        self.repository.save_dataframe(df)

        return {
            "success": True,
            "message": "Appointment booked successfully.",
            "appointment": booked_row,
        }

    def cancel_appointment(self, patient_id: str, appointment_id: str) -> dict:
        df = self.repository.get_all()

        mask = (
            (df["appointment_id"] == appointment_id)
            & (df["patient_id"] == patient_id)
            & (df["status"] == "booked")
        )

        if not mask.any():
            return {
                "success": False,
                "message": "No booked appointment found for this patient and appointment ID.",
            }

        df.loc[mask, "patient_id"] = ""
        df.loc[mask, "status"] = "available"
        df.loc[mask, "is_available"] = True

        cancelled_row = df.loc[mask].iloc[0].to_dict()
        self.repository.save_dataframe(df)

        return {
            "success": True,
            "message": "Appointment cancelled successfully.",
            "appointment": cancelled_row,
        }

    def reschedule_appointment(
        self,
        patient_id: str,
        appointment_id: str,
        new_date: str,
        new_time: str,
    ) -> dict:
        df = self.repository.get_all()

        current_mask = (
            (df["appointment_id"] == appointment_id)
            & (df["patient_id"] == patient_id)
            & (df["status"] == "booked")
        )

        if not current_mask.any():
            return {"success": False, "message": "Original appointment not found."}

        current_row = df.loc[current_mask].iloc[0]
        doctor_id = current_row["doctor_id"]

        new_slot_mask = (
            (df["doctor_id"] == doctor_id)
            & (df["date"] == new_date)
            & (df["time"] == new_time)
            & (df["is_available"] == True)
        )

        if not new_slot_mask.any():
            return {"success": False, "message": "Requested new slot is not available."}

        df.loc[current_mask, "patient_id"] = ""
        df.loc[current_mask, "status"] = "available"
        df.loc[current_mask, "is_available"] = True

        df.loc[new_slot_mask, "patient_id"] = patient_id
        df.loc[new_slot_mask, "status"] = "booked"
        df.loc[new_slot_mask, "is_available"] = False

        old_appointment = current_row.to_dict()
        new_appointment = df.loc[new_slot_mask].iloc[0].to_dict()

        self.repository.save_dataframe(df)

        return {
            "success": True,
            "message": "Appointment rescheduled successfully.",
            "old_appointment": old_appointment,
            "new_appointment": new_appointment,
        }
