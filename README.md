# 📋 PeriodRegister

**PeriodRegister** is a comprehensive Learner Communication and Attendance management application built with Streamlit and Python. It provides a secure, streamlined interface for tracking learner performance, daily entries, and communications.

## ✨ Features

- **Daily Data Capture**: Effortlessly record learner attendance, homework completion, and behavioral entries.
- **Learner Management**: Maintain detailed records for learners, including parent contact information and grade levels.
- **Automated Reporting**: Generate detailed individual and bulk reports.
- **Email Dispatch**: (Configurable) Send personalized performance reports directly to parents.
- **Secure Database**: Persistent storage using SQLite.

## 🚀 Getting Started

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure the App**:
   Ensure your database and secrets are configured in the `config/` directory (ignored by Git for security).

3. **Run the Application**:
   Double-click the `Run Learner Application.bat` file or run:
   ```bash
   streamlit run app.py
   ```

## 📂 Project Structure

- `src/`: Core application source code.
- `data/`: Local database storage (ignored by Git).
- `config/`: Configuration files and environment variables (ignored by Git).
- `scripts/`: Helper scripts for data management.

---
Built by **herholdtb-ai** with assistance from **Antigravity**.
