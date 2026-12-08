
import streamlit as st
import pandas as pd
import math

# ---------------------------------
# PAGE CONFIGURATION
# ---------------------------------

st.set_page_config(
    page_title="Attendance Shortfall Alert System",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Attendance Shortfall Alert System")
st.write(
    "Monitor student attendance, identify shortfalls "
    "and determine recovery possibilities."
)

st.divider()

# ---------------------------------
# REQUIRED CSV COLUMNS
# ---------------------------------

REQUIRED_COLUMNS = [
    "student_id",
    "section",
    "subject",
    "classes_held",
    "classes_attended",
    "remaining_classes"
]

TARGET = 0.75

# ---------------------------------
# ATTENDANCE CALCULATION
# ---------------------------------

def calculate_classes_needed(held, attended):

    if held == 0:
        return 0

    if attended / held >= TARGET:
        return 0

    return math.ceil(
        (TARGET * held - attended) / (1 - TARGET)
    )


# ---------------------------------
# CSV UPLOAD
# ---------------------------------

st.header("1. Upload Attendance Dataset")

uploaded_file = st.file_uploader(
    "Upload your attendance.csv file",
    type=["csv"]
)

if uploaded_file is not None:

    try:
        df = pd.read_csv(uploaded_file)

        if df.empty:
            st.error("The uploaded CSV file is empty.")
            st.stop()

        missing_columns = [
            col for col in REQUIRED_COLUMNS
            if col not in df.columns
        ]

        if missing_columns:
            st.error(
                f"Missing required columns: {missing_columns}"
            )
            st.stop()

        # Keep only required columns
        df = df[REQUIRED_COLUMNS].copy()

        # Validate numeric columns
        numeric_columns = [
            "classes_held",
            "classes_attended",
            "remaining_classes"
        ]

        for col in numeric_columns:
            df[col] = pd.to_numeric(
                df[col], errors="coerce"
            )

        if df[numeric_columns].isnull().any().any():
            st.error(
                "Attendance columns contain missing "
                "or invalid numeric values."
            )
            st.stop()

        if (df[numeric_columns] < 0).any().any():
            st.error("Class counts cannot be negative.")
            st.stop()

        if not (df[numeric_columns] % 1 == 0).all().all():
            st.error("Class counts must be whole numbers.")
            st.stop()

        if (df["classes_attended"] > df["classes_held"]).any():
            st.error(
                "Classes attended cannot exceed classes held."
            )
            st.stop()

        if df[["student_id", "section", "subject"]].isnull().any().any():
            st.error(
                "Student ID, section and subject cannot be empty."
            )
            st.stop()

        # ---------------------------------
        # CALCULATE ATTENDANCE USING PANDAS
        # ---------------------------------

        df["attendance_percentage"] = (
            df["classes_attended"]
            .div(df["classes_held"].replace(0, float("nan")))
            * 100
        )

        df["attendance_status"] = df["attendance_percentage"].apply(
            lambda x: (
                "No classes held" if pd.isna(x)
                else "Eligible" if x >= 75
                else "At Risk"
            )
        )

        df["classes_needed"] = df.apply(
            lambda row: calculate_classes_needed(
                row["classes_held"],
                row["classes_attended"]
            ),
            axis=1
        )

        # Maximum possible attendance if all remaining classes
        # are attended.
        df["maximum_attendance"] = (
            (df["classes_attended"] + df["remaining_classes"])
            .div(
                (df["classes_held"] + df["remaining_classes"])
                .replace(0, float("nan"))
            ) * 100
        )

        df["recovery_status"] = df.apply(
            lambda row: (
                "No classes held"
                if row["classes_held"] == 0
                else "Not recoverable"
                if row["maximum_attendance"] < 75
                else "Recoverable"
            ),
            axis=1
        )

        # ---------------------------------
        # DATA PREVIEW
        # ---------------------------------

        st.success("CSV uploaded and validated successfully!")

        st.header("2. Attendance Dataset Preview")
        st.dataframe(df, use_container_width=True)

        # ---------------------------------
        # DASHBOARD METRICS
        # ---------------------------------

        at_risk = df[df["attendance_status"] == "At Risk"]

        recoverable = at_risk[
            at_risk["recovery_status"] == "Recoverable"
        ]

        not_recoverable = at_risk[
            at_risk["recovery_status"] == "Not recoverable"
        ]

        st.header("3. Attendance Dashboard")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Records", len(df))
        col2.metric("At-Risk Records", len(at_risk))
        col3.metric("Recoverable", len(recoverable))
        col4.metric("Not Recoverable", len(not_recoverable))

        # ---------------------------------
        # AT-RISK TABLE
        # ---------------------------------

        st.header("4. Students At Risk")

        if at_risk.empty:
            st.success("No students are currently below 75%.")

        else:
            display_columns = [
                "student_id",
                "section",
                "subject",
                "classes_held",
                "classes_attended",
                "attendance_percentage",
                "classes_needed",
                "remaining_classes",
                "recovery_status"
            ]

            st.dataframe(
                at_risk[display_columns].round(2),
                use_container_width=True
            )

        # ---------------------------------
        # RECOVERY DETAILS
        # ---------------------------------

        st.header("5. Recovery Analysis")

        for _, row in at_risk.iterrows():

            with st.expander(
                f"{row['student_id']} - {row['subject']}"
            ):

                st.write(
                    f"Attendance: "
                    f"{row['attendance_percentage']:.2f}%"
                )

                st.write(
                    f"Classes needed: {row['classes_needed']}"
                )

                st.write(
                    f"Classes remaining: {row['remaining_classes']}"
                )

                st.write(
                    f"Recovery status: {row['recovery_status']}"
                )

                if row["recovery_status"] == "Recoverable":
                    st.success(
                        f"Attend the next {row['classes_needed']} "
                        "classes to reach at least 75%."
                    )

                elif row["recovery_status"] == "Not recoverable":
                    st.warning(
                        "Even attending all remaining classes "
                        "will not achieve 75% attendance."
                    )

        # ---------------------------------
        # CSV EXPORT
        # ---------------------------------

        st.header("6. Download Results")

        csv_data = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Attendance Analysis CSV",
            data=csv_data,
            file_name="attendance_analysis.csv",
            mime="text/csv"
        )

    except pd.errors.EmptyDataError:
        st.error("The uploaded CSV file contains no data.")

    except Exception as e:
        st.error(f"An unexpected error occurred: {e}")

else:
    st.info("Please upload your attendance.csv file to begin.")

# ---------------------------------
# FOOTER
# ---------------------------------

st.divider()

st.caption(
    "Attendance Shortfall Alert System | AI-46 | "
    "Powered by Python, Pandas and Streamlit"
)