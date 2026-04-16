# 📋 PeriodRegister

**PeriodRegister** is a comprehensive Learner Communication and Attendance management application built with Streamlit and Python. It provides a secure, streamlined interface for tracking learner performance, daily entries, and communications.

## ✨ Features

- **Daily Data Capture**: Effortlessly record learner attendance, homework completion, and behavioral entries.
- **Learner Management**: Maintain detailed records for learners, including parent contact information and grade levels.
- **Automated Reporting**: Generate detailed individual and bulk reports.
- **Email Dispatch**: Send personalized performance reports directly to parents via Gmail.
- **Secure Database**: Persistent storage using local SQLite databases.

## 🚀 Installation & Setup

Follow these steps to set up PeriodRegister on your local machine:

### 1. Requirements
- **Python 3.10+**
- A **Gmail Account** (for sending reports)

### 2. Install Dependencies
Clone this repository and install the required Python packages:
```bash
git clone https://github.com/herholdtb-ai/PeriodRegister.git
cd PeriodRegister
pip install -r requirements.txt
```

### 3. First-Time Setup (Data Profile)
The application starts with an empty database. You must provide your learner list via a CSV file:
1. Navigate to the `data/` folder.
2. Copy `MasterData_Template.csv` and rename the copy to `MasterData.csv`.
3. Open `MasterData.csv` and fill it with your learners' details. **Important**: Keep the headers exactly as they are (`Klas`, `Leerder`, `LeerderEpos`, `Ouer`, `OuerEpos`).

### 4. Email Configuration
To enable the "Send Emails" feature:
1. Navigate to the `config/` folder.
2. Copy `credentials_template.yaml` and rename the copy to `credentials.yaml`.
3. Open `credentials.yaml` and enter your Gmail address.
4. For the password, generate a **Gmail App Password** from your [Google Account Security Settings](https://myaccount.google.com/apppasswords). **Do not use your standard Gmail password.**

### 5. Run the Application
Start the Streamlit server:
```bash
streamlit run app.py
```
*The app will automatically initialize the database files (`.db`) on the first run.*

---
Built by **herholdtb-ai** with assistance from **Antigravity**.
